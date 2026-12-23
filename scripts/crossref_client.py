#!/usr/bin/env python3
"""Minimal Crossref API client wrapper.

Implements the lookup contract documented at
`deep-research/references/crossref_api_protocol.md`. DOI-first with
title cross-check (DOI_MISMATCH pattern), title-similarity fallback,
429 -> 2s backoff x 3 retries, 404/5xx -> miss vs. skip. Mirrors
`semantic_scholar_client.py` / `openalex_client.py` structure.

Crossref-specific: DOI endpoint is /works/{doi} (no doi: prefix);
title search is /works?query.title=...&rows=5; polite-pool email
goes in User-Agent header (not query param); response shape is
nested under `message`; title is a list (multi-language variants).
"""
from __future__ import annotations

import http.client
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Mapping

# Dual-path import: see openalex_client.py comment.
try:
    from _text_similarity import (
        _BACKOFF_SECONDS,
        _MAX_RETRIES,
        _TITLE_SIMILARITY_THRESHOLD,
        _normalize_title,
        _similarity,
        exact_normalized_title,
        generic_title,
    )
except ImportError:
    from scripts._text_similarity import (
        _BACKOFF_SECONDS,
        _MAX_RETRIES,
        _TITLE_SIMILARITY_THRESHOLD,
        _normalize_title,
        _similarity,
        exact_normalized_title,
        generic_title,
    )


_API_BASE = "https://api.crossref.org"
_API_HOST = "api.crossref.org"
_POLITE_EMAIL_ENV = "CROSSREF_POLITE_EMAIL"

# Crossref polite pool: 10 req/s with mailto, ~5 req/s anonymous (per
# Crossref live response headers: x-rate-limit-limit=10, interval=1s).
_POLITE_MIN_INTERVAL = 0.1
_ANONYMOUS_MIN_INTERVAL = 0.2


def _require_api_url(url: str) -> None:
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https" or parsed.netloc != _API_HOST:
        # Strip the query from the message: it can carry the polite-pool
        # mailto (an email address), which must never land in logs /
        # raised-exception text. Mirrors openalex_client.py (#495).
        redacted = urllib.parse.urlunsplit(
            (parsed.scheme, parsed.netloc, parsed.path, "", "")
        )
        raise CrossrefUnavailable(f"Refusing non-Crossref URL: {redacted}")


def _extract_title(message_or_item: Mapping[str, Any]) -> str:
    """Extract the work title from a Crossref `message` or search item.

    Crossref normally returns `title` as a list of language variants; take the
    first element or empty. A plain string `title` (as in synthetic or CSL-like
    responses) is retained whole instead of slicing its first character.

    A missing/null `title`, empty list, or null first variant is a missing
    title. A later variant is not used in its place (#1171). Any other
    malformed `title` shape raises `CrossrefUnavailable` per the #1184
    degradation contract.
    """
    titles = message_or_item.get("title")
    if titles is None:
        return ""
    if isinstance(titles, str):
        return titles
    if isinstance(titles, list):
        if not titles or titles[0] is None:
            return ""
        if isinstance(titles[0], str):
            return titles[0]
        raise CrossrefUnavailable(
            f"Crossref work title entry is a JSON {type(titles[0]).__name__}, not a string"
        )
    raise CrossrefUnavailable(
        f"Crossref work title is a JSON {type(titles).__name__}, not a list or string"
    )


def _extract_year(item: Mapping[str, Any]) -> int | None:
    """Crossref year lives in `issued.date-parts[0][0]` (or `published-print` / `published-online`).
    Prefer `issued` as canonical; fall through to alternatives when a field is
    absent or its `date-parts` structure is malformed."""
    for key in ("issued", "published-print", "published-online"):
        val = item.get(key)
        if not isinstance(val, dict):
            continue
        date_parts = val.get("date-parts")
        if not isinstance(date_parts, list) or not date_parts:
            continue
        first_part = date_parts[0]
        if not isinstance(first_part, list) or not first_part:
            continue
        year = first_part[0]
        # bool is a subclass of int; JSON true/false must not count as a year.
        if isinstance(year, int) and not isinstance(year, bool):
            return year
    return None


class CrossrefUnavailable(Exception):
    """Crossref API degraded -- caller MUST omit `crossref_unmatched`."""


class CrossrefClient:
    """Production lookup-by-(doi-with-cross-check-then-title) client for Crossref.

    Concurrency note: rate-limit pacing is per-instance.
    """

    def __init__(self, polite_email: str | None = None):
        self._polite_email = polite_email or os.environ.get(_POLITE_EMAIL_ENV)
        self._min_interval = (
            _POLITE_MIN_INTERVAL if self._polite_email else _ANONYMOUS_MIN_INTERVAL
        )
        self._last_request_at: float | None = None
        # Polite-pool email goes in User-Agent, not query param.
        ua = "ARS-v3.9.0"
        if self._polite_email:
            ua += f" (mailto:{self._polite_email})"
        self._user_agent = ua

    def _throttle(self) -> None:
        if self._last_request_at is None:
            return
        # time.monotonic for elapsed measurement: NTP / manual clock
        # adjustments can make time.time go backward, producing negative
        # elapsed and either huge sleep or zero sleep (#128 §6). Aligns
        # with semantic_scholar_client.py.
        elapsed = time.monotonic() - self._last_request_at
        if elapsed < self._min_interval:
            time.sleep(self._min_interval - elapsed)

    def _get(self, path: str, query: Mapping[str, str]) -> dict[str, Any]:
        url = f"{_API_BASE}{path}"
        if query:
            url += "?" + urllib.parse.urlencode(query)
        _require_api_url(url)
        # A setup error, not an outage.
        if re.search(r"[^\t\x20-\x7e\x80-\xff]", self._user_agent):
            raise ValueError("the Crossref contact e-mail has a character that an HTTP header cannot carry")
        req = urllib.request.Request(url, headers={"User-Agent": self._user_agent})

        self._throttle()
        self._last_request_at = time.monotonic()

        for attempt in range(_MAX_RETRIES + 1):
            try:
                # URL is fixed-host HTTPS after _require_api_url().
                try:
                    response = urllib.request.urlopen(req, timeout=30)  # nosec B310
                except ValueError as e:
                    # Such as a redirect target urllib cannot parse.
                    raise CrossrefUnavailable(
                        "Crossref request failed: unusable redirect target or proxy setting"
                    ) from e
                with response as resp:
                    # Wrap response body read + decode + parse in a narrow
                    # except so transient socket drops mid-stream, garbled
                    # bodies, or HTML error pages slipped through with 200
                    # status surface as CrossrefUnavailable — honoring the
                    # v3.9.0 spec §3.7 per-API degradation contract (one
                    # transient failure must drop only crossref_unmatched,
                    # not abort the whole backfill). Mirrors openalex_client.
                    try:
                        body = resp.read()
                        data = json.loads(body.decode("utf-8"))
                    except (
                        OSError,
                        http.client.HTTPException,
                        UnicodeDecodeError,
                        json.JSONDecodeError,
                    ) as e:
                        # http.client.HTTPException covers IncompleteRead
                        # (truncated body — canonical mid-stream socket drop)
                        # which inherits HTTPException, not OSError. Codex
                        # review v3.9.1 R1 P2.
                        raise CrossrefUnavailable(
                            f"Crossref response read/parse failed: {e}"
                        ) from e
                    # Callers read the body as an object (#1184 item 3). A 200
                    # is never an empty one, and `{}` is what a 404 returns.
                    if not isinstance(data, dict) or not data:
                        kind = "an empty JSON object" if data == {} else f"a JSON {type(data).__name__}"
                        raise CrossrefUnavailable(
                            f"Crossref response is {kind}, not a usable object"
                        )
                    return data
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    return {}
                if e.code == 429 and attempt < _MAX_RETRIES:
                    time.sleep(_BACKOFF_SECONDS)
                    # Refresh throttle anchor after backoff so the next outer
                    # _get call's _throttle() paces against actual wake time,
                    # not the original entry time (mirrors openalex_client.py).
                    self._last_request_at = time.monotonic()
                    continue
                raise CrossrefUnavailable(f"Crossref HTTP {e.code}: {e.reason}") from e
            except (OSError, http.client.HTTPException) as e:
                raise CrossrefUnavailable(f"Crossref network error: {e}") from e

        raise CrossrefUnavailable("Crossref rate limit exhausted after retries")

    def doi_lookup_with_title_check(
        self, doi: str, expected_title: str | None,
    ) -> dict[str, Any] | None:
        """DOI lookup with mandatory Levenshtein 0.70 title cross-check.

        Returns the `message` dict if DOI hit AND title cross-check passes;
        None on 404 (miss), DOI_MISMATCH, or network success but no match.
        """
        data = self._get(f"/works/{urllib.parse.quote(doi, safe='')}", {})
        if not data:  # 404 -> empty dict from _get
            return None
        message = data.get("message")
        # A 200 whose message is missing or not an object, such as
        # {"status": "error"} or a list, is not a work record (#1184 items 19, 21).
        if not isinstance(message, dict):
            raise CrossrefUnavailable("Crossref DOI response has no message object")
        title = _extract_title(message)
        # A blank title on either side was not cross-checked. Two empty
        # strings score 1.0, so require text before scoring (#1163).
        # A null reference title is that same empty text (#1171).
        reference_title = expected_title or ""
        if not _normalize_title(title) or not _normalize_title(reference_title):
            return None
        if _similarity(title, reference_title) >= _TITLE_SIMILARITY_THRESHOLD:
            return message
        return None  # DOI_MISMATCH

    def title_search(
        self, title: str | None, year: int | None = None,
    ) -> dict[str, Any] | None:
        """Title search under the #431 exact-title-or-bust gate.

        A candidate is a title match iff it clears the 0.70 ratio AND its title
        is an exact normalized match (§0.12.1) — title similarity + year/author
        can no longer alone promote a NON-exact title (that is the shared
        signature of an author's own related-but-distinct works: a correction
        and its original, Part I / Part II, a no-ordinal companion). A non-exact
        high-ratio #1 no longer ends the search, so a correct exact #2 is
        reachable (F3). On the title-fallback path no ID can corroborate (the
        DOI was absent or already missed before falling through here), so an
        exact-but-generic title (§0.12.2) is NOT promoted either. The loop
        returns the best exact candidate, or None → the resolver reduces a
        title-keyed miss to `unresolvable` (never a false `matched`)."""
        # A null or empty-normalized title matches a missing or punctuation-only
        # hit at similarity 1.0. Do not send that search (#1177).
        if title is None or not _normalize_title(title):
            return None
        if generic_title(title):
            return None
        data = self._get("/works", {"query.title": title, "rows": "5"})
        # A 404 comes back as {} and is a miss. A 200 without message.items,
        # such as {"status": "error"}, is not (#1184 item 4).
        message = data.get("message")
        if data and not (isinstance(message, dict) and isinstance(message.get("items"), list)):
            raise CrossrefUnavailable("Crossref search response has no message.items list")
        candidates = data.get("message", {}).get("items", [])
        # An item that is not an object is not a work record (#1184 item 20).
        if not all(isinstance(cand, dict) for cand in candidates):
            raise CrossrefUnavailable("Crossref search items hold a non-object entry")
        scored = []
        for cand in candidates:
            cand_title = _extract_title(cand)
            sim = _similarity(cand_title, title)
            if sim < _TITLE_SIMILARITY_THRESHOLD:
                continue
            if not exact_normalized_title(title, cand_title):
                continue
            year_match = year is not None and _extract_year(cand) == year
            score = sim + (0.05 if year_match else 0.0)
            scored.append((cand, score))
        if not scored:
            return None
        scored.sort(key=lambda cand_score: (-cand_score[1],))
        return scored[0][0]
