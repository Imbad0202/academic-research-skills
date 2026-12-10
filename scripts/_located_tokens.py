"""Shared token grammar for numbers and citations, with locations (#1244).

The number and citation patterns used by
``scripts/check_revision_token_conservation.py`` (#570) live here, so the
planned argument-map extraction (#1244) and the revision token audit read
text with one grammar.

``extract_numbers`` and ``extract_citation_tokens`` return the same counts as
before the move. ``located_numbers`` and ``located_citations`` return each
match with its character offset. Offsets count characters of the folded text
(NFKC plus dash folding, see ``normalize_text``); comments are blanked with
spaces of the same length, so a prose offset is never shifted by a marker.
"""
from __future__ import annotations

import re
import unicodedata
from collections import Counter
from typing import NamedTuple

COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
# Canonical ref-marker grammar (scripts/verify_submission_package.py,
# pipeline_orchestrator_agent.md L3-1): the finalizer resolves a bare
# <!--ref:slug--> into 0/1/2-status-token + optional policy_hash forms, and
# revision reruns run on already-resolved drafts. Key the citation multiset on
# the SLUG alone — status/suffix tokens are derived metadata, not writer
# content — so bare↔resolved churn is not a spurious delta and a DROPPED
# resolved marker still surfaces (matching only the bare shape would let it
# vanish under COMMENT_RE, the exact miss the revision audit exists to prevent).
REF_MARKER_RE = re.compile(r"<!--ref:([A-Za-z][A-Za-z0-9_:-]*)(?:\s[^>]*)?-->")
ANCHOR_MARKER_RE = re.compile(r"<!--(anchor:[^>]+?)-->")
# Sign attaches only when preceded by start/whitespace/([/=/:/,/; — never
# between digits, so `0.58-0.92` stays two unsigned range endpoints while
# `β = -0.45`, `CI [-0.45, ...]`, and a comma-led `-1.3` keep their sign.
# A sign right after a comparison or math sign (`z<-0.45`, `p>-1`, `z≠-0.45`,
# `$-0.45$`) is attached afterwards by `_numbers` (see there), which skips the
# two cases where that character is not a comparison: R's `<-` inside code, and
# the `>` that closes an HTML tag.
# Letter-adjacent embedded digits (H2, Model-A7, T0, v2.7.10a) are identifier
# fragments — entity-layer tokens for `--protected-terms`, not prose numbers —
# so the unsigned branch excludes them with an explicit [A-Za-z] guard (NOT
# \w: CJK-adjacent numbers like 共612名 must still count). A scientific
# exponent (`6.02e23`, `1.2E-5`) is part of the token, so `6.02e23`→`6.02e24`
# is a delta, not a truncation to a conserved `6.02`.
_MANTISSA = r"(?:\d+(?:,\d{3})*(?:\.\d+)?|\.\d+)"
_EXPONENT = r"(?:[eE][-+]?\d+)?"
NUMBER_RE = re.compile(
    rf"(?:(?<=[\s(\[=:,;])|^)-?{_MANTISSA}{_EXPONENT}%?"
    rf"|(?<![A-Za-z\d.]){_MANTISSA}{_EXPONENT}%?"
)
# A digit, then any digits and separators, up to `]`. The older form
# `\[(?:\d+[-,;\s]*)+\]` matched the same strings but could split one digit
# run in many ways, so `[` plus a long digit run with no `]` backtracked
# exponentially (found while fixing #1088).
SQUARE_CITATION_RE = re.compile(r"\[\d[\d,;\s-]*\]")
# Parenthetical author-year: `(Li & Chen, 2023)`. Also capture an optional
# NARRATIVE author phrase immediately preceding a bare `(year)` —
# `Smith (2020)`, `Okonkwo and Vidal (2021)`, `Al-Masri et al. (2019)` — so a
# `Smith`→`Jones` swap that keeps the same year and the same ref marker still
# surfaces as a citation delta. The author phrase is capitalized-word runs
# joined by `&` / `and` / `et al.`; the year alone is the parenthetical form.
# A long capital run with no year after it (`"A" * 40`) used to backtrack
# exponentially (#1088). Two guards stop that. On a scan from the start of
# the text, which is how the revision audit calls it, they change no match:
# - each author word ends where the word ends (`(?![\w'’-])`), so the regex
#   cannot split one capitalized word into several shorter words;
# - the phrase does not start right after a capital letter (`(?<![A-Z])`).
#   A match from there would also start at that capital, which the scan
#   reaches first, so a start there can only fail after reading to the end
#   of the run. A scan that starts after that capital (`finditer(s, pos)`)
#   can lose the match, so do not pass `pos`.
_NARRATIVE_AUTHOR = (
    r"(?<![A-Z])(?:[A-Z][\w'’-]+(?![\w'’-])(?:\s+(?:&|and|et\s+al\.?)\s*)?)+"
    r"(?:\s+et\s+al\.?)?\s+"
)
AUTHOR_YEAR_RE = re.compile(
    rf"(?:{_NARRATIVE_AUTHOR})?\((?:[^()]*\b(?:19|20)\d{{2}}[a-z]?\b[^()]*|(?:19|20)\d{{2}}[a-z]?)\)"
)

_DASH_FOLD = str.maketrans({"–": "-", "—": "-", "−": "-"})


def normalize_text(text: str) -> str:
    """NFKC + dash/minus folding over the WHOLE text, before any split."""
    return unicodedata.normalize("NFKC", text).translate(_DASH_FOLD)


def _prose(normalized: str) -> str:
    return COMMENT_RE.sub(" ", normalized)


_SIGN_AFTER = "<>≤≥≈≠$"
# Fenced code (``` or ~~~, closed by the same fence) and inline code spans.
_CODE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?^ {0,3}\1[ \t]*$|`[^`\n]+`", re.M | re.S)
_TAG_END_RE = re.compile(r"</?[A-Za-z][^<>]*$")


def _numbers(prose: str):
    """(token, offset) for every number. A minus sign right after one of
    ``_SIGN_AFTER`` belongs to the number, so `z<-0.45` changing to `z<0.45` is a
    change. Two exceptions keep the sign off: `<-` inside code, where R reads it
    as assignment (`z<-0.45` sets z to 0.45), and a `>` that closes an HTML tag
    (`</em>-2`, where the dash is a range or a minus the tag does not own)."""
    code = None
    for m in NUMBER_RE.finditer(prose):
        token, start = m.group(0), m.start()
        if (not token.startswith("-") and start >= 2 and prose[start - 1] == "-"
                and prose[start - 2] in _SIGN_AFTER):
            sign = prose[start - 2]
            if sign == "<":
                if code is None:
                    code = [c.span() for c in _CODE_RE.finditer(prose)]
                keep = not any(lo <= start - 2 < hi for lo, hi in code)
            elif sign == ">":
                keep = not _TAG_END_RE.search(prose, max(0, start - 202), start - 2)
            else:
                keep = True
            if keep:
                token, start = "-" + token, start - 1
        yield token, start


class LocatedToken(NamedTuple):
    token: str
    offset: int


def _blank_comments(normalized: str) -> str:
    return COMMENT_RE.sub(lambda m: " " * len(m.group(0)), normalized)


def located_numbers(text: str) -> list[LocatedToken]:
    prose = _blank_comments(normalize_text(text))
    return [LocatedToken(token, start) for token, start in _numbers(prose)]


def located_citations(text: str) -> list[LocatedToken]:
    normalized = normalize_text(text)
    found: list[LocatedToken] = []
    for m in REF_MARKER_RE.finditer(normalized):
        found.append(LocatedToken(f"ref:{m.group(1)}", m.start()))
    for m in ANCHOR_MARKER_RE.finditer(normalized):
        found.append(LocatedToken(m.group(1), m.start()))
    prose = _blank_comments(normalized)
    for pattern in (SQUARE_CITATION_RE, AUTHOR_YEAR_RE):
        for m in pattern.finditer(prose):
            found.append(LocatedToken(re.sub(r"\s+", " ", m.group(0)), m.start()))
    found.sort(key=lambda t: t.offset)
    return found


# The two counters below are the #570 audit's functions, moved unchanged so its
# output (including the order of keys in each delta) stays byte for byte the
# same. The located functions above find the same tokens; a test pins that.


def extract_numbers(text: str) -> Counter:
    return Counter(token for token, _ in _numbers(_prose(normalize_text(text))))


def extract_citation_tokens(text: str) -> Counter:
    normalized = normalize_text(text)
    tokens: Counter = Counter()
    for m in REF_MARKER_RE.finditer(normalized):
        tokens[f"ref:{m.group(1)}"] += 1  # keyed on slug, status tokens ignored
    for m in ANCHOR_MARKER_RE.finditer(normalized):
        tokens[m.group(1)] += 1
    prose = _prose(normalized)
    for pattern in (SQUARE_CITATION_RE, AUTHOR_YEAR_RE):
        for m in pattern.finditer(prose):
            tokens[re.sub(r"\s+", " ", m.group(0))] += 1
    return tokens
