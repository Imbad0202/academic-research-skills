#!/usr/bin/env python3
"""Full-DOI registration evidence and public agency metadata for the gate."""
from __future__ import annotations

import re
import urllib.request
from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Any

# Prefer the package path so script and package callers share the exception.
try:
    from scripts._doi import DoiAuthorityUnavailable, fold_doi
except ModuleNotFoundError:  # pragma: no cover - direct script path
    from _doi import DoiAuthorityUnavailable, fold_doi

try:
    from chinese_literature_client import (
        ChineseLiteratureUnavailable, _DOI_MIN_INTERVAL, _JsonTransport,
        _SafeRedirectHandler, _quote_url_component, _require_api_url,
    )
except ImportError:  # pragma: no cover - package import path
    from scripts.chinese_literature_client import (
        ChineseLiteratureUnavailable, _DOI_MIN_INTERVAL, _JsonTransport,
        _SafeRedirectHandler, _quote_url_component, _require_api_url,
    )


_METADATA_APIS = {
    # DataCite anonymous: 500 per 5 minutes. JaLC: about 300 per minute.
    "datacite": ("https://api.datacite.org/dois/", "_last_datacite_at", 0.61),
    "jalc": ("https://api.japanlinkcenter.org/v2/dois/", "_last_jalc_at", 0.21),
}
_AUTHORITY_HOSTS = frozenset({"doi.org", "api.datacite.org", "api.japanlinkcenter.org"})
_MAX_DATACITE_TITLE_CANDIDATES = 16


@dataclass(frozen=True)
class DoiMetadata:
    titles: tuple[str, ...]
    first_author_families: tuple[str, ...]


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _object(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _rows(value: Any) -> list[dict[str, Any]]:
    return [_object(row) for row in value] if isinstance(value, list) else []


def _datacite_metadata(record: dict[str, Any]) -> DoiMetadata:
    title_rows: list[tuple[str, str, bool]] = []
    subtitles: dict[str, list[str]] = defaultdict(list)
    for row in _rows(record.get("titles")):
        title = _text(row.get("title"))
        if not title:
            continue
        lang = _text(row.get("lang")).casefold()
        title_type = row.get("titleType")
        if title_type == "Subtitle":
            if lang:
                subtitles[lang].append(title)
        else:
            title_rows.append((lang, title, title_type is None))

    title_counts = Counter(lang for lang, _title, _is_main in title_rows)
    titles = []
    for lang, title, is_main in title_rows:
        titles.append(title)
        suffixes = subtitles.get(lang)
        if is_main and title_counts[lang] == 1 and suffixes and len(suffixes) == 1:
            titles.append(f"{title}: {suffixes[0]}")
        if len(titles) >= _MAX_DATACITE_TITLE_CANDIDATES:
            break
    creators = _rows(record.get("creators"))
    first = creators[0] if creators else {}
    family = _text(first.get("familyName"))
    # DataCite recommends "family, given" for unstructured personal names.
    name = _text(first.get("name"))
    if not family and "," in name and first.get("nameType") != "Organizational":
        family = name.split(",", 1)[0].strip()
    return DoiMetadata(tuple(titles[:_MAX_DATACITE_TITLE_CANDIDATES]), (family,) if family else ())


def _jalc_metadata(record: dict[str, Any]) -> DoiMetadata:
    titles = []
    for row in _rows(record.get("title_list")):
        title = _text(row.get("title"))
        subtitle = _text(row.get("subtitle"))
        if title:
            titles.append(title)
            if subtitle:
                titles.append(f"{title}: {subtitle}")
    creators = _rows(record.get("creator_list"))
    first = next((row for row in creators if str(row.get("sequence")) == "1"), {})
    if creators and not any(row.get("sequence") is not None for row in creators):
        first = creators[0]
    families = tuple(
        family for name in _rows(first.get("names"))
        if (family := _text(name.get("last_name")))
    )
    return DoiMetadata(tuple(titles), families)


class DoiAuthorityClient(_JsonTransport):
    def __init__(self) -> None:
        self._last_ra_at: float | None = None
        self._last_datacite_at: float | None = None
        self._last_jalc_at: float | None = None

    def _validate_url(self, url: str) -> None:
        _require_api_url(url, _AUTHORITY_HOSTS)

    def _validate_response_url(self, url: str, request_host: str) -> None:
        _require_api_url(url, frozenset({request_host}))

    def _open(self, req: urllib.request.Request, timeout: float) -> Any:
        # Each authority response must come from the host queried.
        hosts = frozenset({req.host})
        return urllib.request.build_opener(_SafeRedirectHandler(hosts)).open(req, timeout=timeout)

    def _lookup_json(self, base: str, doi: str, throttle_attr: str, interval: float,
                     *, allow_404: bool = False) -> Any:
        try:
            url = base + _quote_url_component(doi)
            _, body = self._fetch_json(
                url, accept="application/json", throttle_attr=throttle_attr,
                interval=interval, allow_404=allow_404,
            )
            return body
        except ChineseLiteratureUnavailable as exc:
            raise DoiAuthorityUnavailable(str(exc)) from exc

    def registration_agency(self, doi: str) -> str | None:
        """Return the agency, or None for an explicit full-DOI negative."""
        if not re.fullmatch(r"10\.[0-9]+(?:\.[0-9]+)*/\S+", doi):
            raise DoiAuthorityUnavailable("Expected a full DOI")
        rows = self._lookup_json("https://doi.org/doiRA/", doi, "_last_ra_at", _DOI_MIN_INTERVAL)
        if not isinstance(rows, list) or len(rows) != 1:
            raise DoiAuthorityUnavailable("Expected one doiRA result")
        row = _object(rows[0])
        if fold_doi(_text(row.get("DOI"))) != fold_doi(doi):
            raise DoiAuthorityUnavailable("doiRA returned a different identifier")
        agency = _text(row.get("RA"))
        if "status" not in row and agency:
            return agency
        if row.get("RA") is None and row.get("status") == "DOI does not exist":
            return None
        raise DoiAuthorityUnavailable("Unusable doiRA result")

    def metadata(self, doi: str, agency: str) -> DoiMetadata | None:
        """Retrieve title variants and the first author's family names."""
        key = agency.casefold()
        api = _METADATA_APIS.get(key)
        if api is None:
            return None
        body = _object(self._lookup_json(api[0], doi, api[1], api[2], allow_404=True))
        data = _object(body.get("data"))
        doi_key = fold_doi(doi)
        if key == "datacite":
            record = _object(data.get("attributes"))
            if fold_doi(_text(data.get("id"))) != doi_key:
                return None
            parsed = _datacite_metadata(record)
        else:
            if body.get("status") != "OK":
                return None
            record = data
            parsed = _jalc_metadata(record)
        if fold_doi(_text(record.get("doi"))) != doi_key or not parsed.titles:
            return None
        return parsed
