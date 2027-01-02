#!/usr/bin/env python3
"""obsidian: produce a literature_corpus passport from an Obsidian vault.

Convention A (preferred): frontmatter carries citekey/title/authors/year/...
Convention B (Karpathy-style): filename is the citekey, body has an H1 title
and a "**Authors**: A, B.; C, D." line, year from **Year**: line or frontmatter
source URL.

Files under _templates/ and .obsidian/ are skipped. Files that match neither
convention are rejected.

Usage:
  python scripts/adapters/obsidian.py \\
      --input <vault_dir> --passport <out.yaml> --rejection-log <out.yaml>
"""
from __future__ import annotations
import argparse
import datetime
import re
import sys
import urllib.parse
from pathlib import Path
from typing import Any

import yaml

# Allow running as a script: ensure repo root is importable for
# `from scripts.adapters._common import ...`
_THIS = Path(__file__).resolve()
_REPO_ROOT = _THIS.parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from scripts.adapters._common import (  # noqa: E402
    coerce_doi,
    write_passport,
    write_rejection_log,
    parse_semicolon_names,
    CitationKeysExhausted,
    citekey_base,
    citekey_needs_folding,
    ensure_unique_citekey,
    find_schema_problem,
    now_iso,
)

ADAPTER_NAME = "obsidian.py"
ADAPTER_VERSION = "1.1.2"

SKIP_DIR_NAMES = {"_templates", ".obsidian"}

# v3.10 (spec §3 PR-B item 13): valid venue_type enum values an obsidian note's
# frontmatter may declare. A markdown vault carries no structured source-type
# metadata, so the default is unknown/unknown; an explicit `venue_type` frontmatter
# field (a deliberate user declaration) is honored as `user_declared` IFF it is a
# valid enum member. Never inferred from free-form text (R-L3-2-D).
VALID_VENUE_TYPES = frozenset({
    "journal-article", "conference-paper", "book", "chapter", "dissertation",
    "preprint", "report", "dataset", "other", "unknown",
})


def declare_venue_type(fm: Any) -> tuple[str, str]:
    """Return (venue_type, venue_type_provenance) for an obsidian note.

    A frontmatter `venue_type` that is a valid enum member is honored as
    user_declared (with the unknown⟹unknown invariant enforced). Anything else —
    absent, invalid, or `unknown` — yields unknown/unknown. Honors the pair
    invariant: the two are always emitted together."""
    declared = fm.get("venue_type") if isinstance(fm, dict) else None
    if isinstance(declared, str) and declared in VALID_VENUE_TYPES and declared != "unknown":
        return declared, "user_declared"
    return "unknown", "unknown"

# Match Python str.splitlines() boundaries so Unicode/ASCII line separators
# neither leak into Convention B fields nor prevent matching adjacent lines.
_LINE_BREAK = r"\r\n\v\f\x1c-\x1e\x85\u2028\u2029"
_HSPACE = rf"[^\S{_LINE_BREAK}]"
_LINE_START = rf"(?:\A|(?<=[{_LINE_BREAK}]))"
_LINE_END = rf"(?=[{_LINE_BREAK}]|\Z)"
RE_FRONTMATTER = re.compile(r"^---\n(.*?)\n---(?:\n(.*))?$", re.DOTALL)
RE_H1 = re.compile(rf"{_LINE_START}#{_HSPACE}+(\S[^{_LINE_BREAK}]*){_LINE_END}")
RE_AUTHORS_LINE = re.compile(rf"{_LINE_START}\*\*Authors\*\*:{_HSPACE}*(\S[^{_LINE_BREAK}]*){_LINE_END}")
RE_YEAR_LINE = re.compile(rf"{_LINE_START}\*\*Year\*\*:{_HSPACE}*(\d{{4}}){_HSPACE}*{_LINE_END}")
RE_YEAR_IN_SOURCE = re.compile(r"((?:19|20)\d{2})")
# Years before 1900 must stand alone, or any longer number could contain one.
RE_EARLY_YEAR_IN_SOURCE = re.compile(r"((?:19|20)\d{2}|(?<!\d)1[5-8]\d{2}(?!\d))")
# YYMM.number, with four digits until 2014 and five since 2015.
RE_ARXIV_ID = re.compile(
    r"(?<!\d)(?:(?:0[7-9]|1[0-4])(?:0[1-9]|1[0-2])\.\d{4}"
    r"|(?:1[5-9]|[2-9]\d)(?:0[1-9]|1[0-2])\.\d{5})(?!\d)"
)
RE_DOI_PREFIX = re.compile(r"(?<!\d)(?<!\d\.)10\.\d{4,9}(?:\.\d+)*(?:/|%2F)", re.IGNORECASE)
RE_FENCE_TAIL = re.compile(rf"[ \t]*{_LINE_END}")


def _year_from_source(source: str) -> int | None:
    """Year in a `source:` value, ignoring arXiv identifiers and DOI prefixes."""
    text, dois = RE_DOI_PREFIX.subn(" ", RE_ARXIV_ID.sub(" ", source))
    # Journals number their DOIs (10.1002/sim.1697), so an early year is not read there.
    found = (RE_YEAR_IN_SOURCE if dois else RE_EARLY_YEAR_IN_SOURCE).search(text)
    return int(found.group(1)) if found else None


# Sentinel: split_frontmatter uses this when '---' is present but YAML is invalid,
# so callers can reject malformed files rather than silently falling through to
# Convention B (which would misclassify the filename stem as a valid citekey).
_SENTINEL_MALFORMED = object()

# PyYAML's SafeLoader raises YAMLError for syntax/constructor errors, but leaks
# plain Python exceptions on several malformed inputs: ValueError on impossible
# dates/timestamps or out-of-range \U escapes, OverflowError on \U escapes above
# C int range or overflowing offsets, AttributeError on mismatched !!timestamp,
# KeyError on mismatched !!bool, and IndexError on empty !!int / !!float.
_YAML_FRONTMATTER_ERRORS = (
    yaml.YAMLError,
    ValueError,
    OverflowError,
    AttributeError,
    KeyError,
    IndexError,
)


def split_frontmatter(content: str) -> tuple[Any, str]:
    """Parse YAML frontmatter from `content`.

    Returns (fm, body) where:
    - fm is a dict            → valid frontmatter
    - fm is None              → no leading '---' delimiter (fall through to Convention B)
    A closing delimiter at the end of the file, with no trailing newline, still counts
    as frontmatter.
    - fm is _SENTINEL_MALFORMED → '---' present but YAML invalid (reject as malformed)
    """
    content = content.removeprefix("\ufeff")
    m = RE_FRONTMATTER.match(content)
    if not m:
        return None, content
    try:
        fm = yaml.safe_load(m.group(1))
    except _YAML_FRONTMATTER_ERRORS as exc:
        detail = str(exc) if isinstance(exc, yaml.YAMLError) else f"{type(exc).__name__}: {exc}"
        return _SENTINEL_MALFORMED, detail
    if fm is None:
        return {}, m.group(2) or ""
    if not isinstance(fm, dict):
        return _SENTINEL_MALFORMED, f"frontmatter parsed as {type(fm).__name__}, expected mapping"
    return fm, m.group(2) or ""


def build_pointer(vault_name: str, rel_path: Path) -> str:
    """Build an obsidian:// URI for a vault file.

    Uses URL percent-encoding for vault name and relative path (without
    extension), matching the Obsidian URI scheme
    obsidian://open?vault=NAME&file=RELATIVE_PATH.
    """
    return (
        "obsidian://open?"
        f"vault={urllib.parse.quote(vault_name)}"
        f"&file={urllib.parse.quote(str(rel_path.with_suffix('')))}"
    )


def _coerce_year(raw: Any) -> tuple[int | None, str | None]:
    """Try to parse year to int.

    Returns (year_int, None) on success, or (None, error_detail) on failure.
    Accepts int directly, or a string whose first 4 characters parse as a
    4-digit year (e.g. "2024", "2024-01", "2024-01-15" all yield 2024).
    """
    # bool is a subclass of int; `year: true` is not a year.
    if isinstance(raw, int) and not isinstance(raw, bool):
        return raw, None
    if isinstance(raw, datetime.date):
        # yaml.safe_load turns an unquoted ISO date (year: 2024-01-15) into a
        # date/datetime (datetime subclasses date) before it reaches us.
        return raw.year, None
    if isinstance(raw, str):
        # Accept leading-year patterns: "2024", "2024-01", "2024-01-15" → 2024
        candidate = raw.strip()[:4]
        # isdecimal, not isdigit: isdigit also accepts superscript digits,
        # which int() rejects with ValueError.
        if len(candidate) == 4 and candidate.isdecimal():
            return int(candidate), None
    return None, f"cannot parse year from {raw!r}"


def _coerce_authors(raw: Any) -> tuple[list[dict] | None, str | None]:
    """Coerce frontmatter authors value to a CSL name list.

    Accepts:
    - list of dicts, each with 'family' or 'literal'  → validated, returned as-is
    - str                                               → parsed via parse_semicolon_names
    Returns (authors_list, None) on success, or (None, error_detail) on failure.
    """
    if isinstance(raw, str):
        parsed = parse_semicolon_names(raw)
        if not parsed:
            return None, f"string {raw!r} yielded no parseable names"
        return parsed, None
    if isinstance(raw, list):
        for item in raw:
            if not isinstance(item, dict):
                return None, f"authors list contains non-dict item: {item!r}"
            if "family" not in item and "literal" not in item:
                return None, f"author dict missing 'family' and 'literal': {item!r}"
        return raw, None
    return None, f"authors must be a string or list, got {type(raw).__name__}"


def _convention_b_fields(
    body: str,
) -> tuple[re.Match[str] | None, re.Match[str] | None, re.Match[str] | None, str]:
    """Read metadata and remove it from notes in the same pass, skipping fenced examples."""
    title = authors = year = None
    notes: list[str] = []
    fence = ""
    for line in body.splitlines(keepends=True):
        marker = re.match(r" {0,3}(`{3,}|~{3,})", line)
        if fence:
            # Only ASCII spaces and tabs may follow a closing fence on its line.
            if marker and marker[1].startswith(fence) and RE_FENCE_TAIL.match(line, marker.end()):
                fence = ""
        elif marker and (marker[1][0] == "~" or "`" not in line[marker.end():]):
            fence = marker[1]
        else:
            if title is None and (match := RE_H1.match(line)):
                title = match
            elif match := RE_AUTHORS_LINE.match(line):
                authors = authors or match
            elif match := RE_YEAR_LINE.match(line):
                year = year or match
            if match:
                line = line[match.end():]  # Keep the original line break.
        # Drop leading blank lines, not the indentation of the first Markdown block.
        if notes or line.strip():
            notes.append(line)
    # process_file adds the final newline. Inside an unclosed fence all other
    # trailing whitespace is literal, including spaces after a false closer.
    text = "".join(notes)
    return title, authors, year, text.removesuffix("\n") if fence else text.rstrip()


def process_file(
    md_path: Path, vault_root: Path, vault_name: str
) -> tuple[dict | None, dict | None]:
    """Return (accepted_entry, rejection) — exactly one is None.

    The entry's `citation_key` is the key as the note gives it; main()
    chooses the final key once every note is read.
    """
    rel = md_path.relative_to(vault_root)
    raw = md_path.read_text(encoding="utf-8")
    fm, body = split_frontmatter(raw)

    if fm is _SENTINEL_MALFORMED:
        return None, {
            "source": str(rel),
            "reason": "invalid_field_format",
            "detail": f"YAML frontmatter parse error: {body}",
            "raw": str(rel),
        }

    # Convention A: frontmatter has citekey
    if fm is not None and "citekey" in fm:
        missing = [k for k in ("citekey", "title", "authors", "year") if not fm.get(k)]
        if missing:
            return None, {
                "source": str(rel),
                "reason": "missing_required_field",
                "missing_fields": missing,
                "raw": str(rel),
            }

        year_val, year_err = _coerce_year(fm["year"])
        if year_err is not None:
            return None, {
                "source": str(rel),
                "reason": "year_unparseable",
                "detail": year_err,
                "raw": str(rel),
            }

        authors_val, authors_err = _coerce_authors(fm["authors"])
        if authors_err is not None:
            return None, {
                "source": str(rel),
                "reason": "authors_unparseable",
                "detail": authors_err,
                "raw": str(rel),
            }

        doi, doi_err = coerce_doi(fm.get("doi"))
        if doi_err is not None:
            return None, {
                "source": str(rel),
                "reason": "invalid_field_format",
                "detail": doi_err,
                "raw": str(rel),
            }

        entry: dict[str, Any] = {
            "citation_key": str(fm["citekey"]),
            "title": str(fm["title"]),
            "authors": authors_val,
            "year": year_val,
            "source_pointer": build_pointer(vault_name, rel),
            "obtained_via": "obsidian-vault",
            "obtained_at": now_iso(),
            "adapter_name": ADAPTER_NAME,
            "adapter_version": ADAPTER_VERSION,
        }
        if doi:
            entry["doi"] = doi
        for opt in ("venue", "tags"):
            if fm.get(opt):
                entry[opt] = fm[opt]
        vt, vtp = declare_venue_type(fm)
        entry["venue_type"] = vt
        entry["venue_type_provenance"] = vtp
        body_stripped = body.strip()
        if body_stripped:
            entry["user_notes"] = body_stripped + "\n"
        return entry, None

    # Convention B: derive from filename + body H1 + "**Authors**:" line
    citekey = md_path.stem
    title_match, authors_line, year_match, body_clean = _convention_b_fields(body)

    title = title_match.group(1).strip() if title_match else None
    authors = parse_semicolon_names(authors_line.group(1).strip()) if authors_line else None
    year: int | None = None
    if year_match:
        year = int(year_match.group(1))
    elif fm is not None and fm.get("source"):
        year = _year_from_source(str(fm["source"]))

    missing_b: list[str] = []
    if not title:
        missing_b.append("title")
    if not authors:
        missing_b.append("authors")
    if not year:
        missing_b.append("year")

    if missing_b:
        return None, {
            "source": str(rel),
            "reason": "authors_unparseable" if "authors" in missing_b else "missing_required_field",
            "missing_fields": missing_b,
            "raw": str(rel),
        }

    entry = {
        "citation_key": citekey,
        "title": title,
        "authors": authors,
        "year": year,
        "source_pointer": build_pointer(vault_name, rel),
        "obtained_via": "obsidian-vault",
        "obtained_at": now_iso(),
        "adapter_name": ADAPTER_NAME,
        "adapter_version": ADAPTER_VERSION,
    }
    # Convention B has no structured frontmatter type; honor a frontmatter
    # venue_type if one is present (fm may exist even in Convention B), else
    # unknown/unknown.
    vt, vtp = declare_venue_type(fm)
    entry["venue_type"] = vt
    entry["venue_type_provenance"] = vtp
    if body_clean:
        entry["user_notes"] = body_clean + "\n"
    return entry, None


def iter_markdown_files(vault: Path):
    """Yield .md files under vault, skipping SKIP_DIR_NAMES and hidden dirs."""
    for md in sorted(vault.rglob("*.md")):
        # Skip files whose relative path includes a skip dir or hidden dir
        parts = md.relative_to(vault).parts[:-1]
        if any(p in SKIP_DIR_NAMES or p.startswith(".") for p in parts):
            continue
        if md.name.startswith("."):
            continue
        yield md


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", type=Path, required=True)
    ap.add_argument("--passport", type=Path, required=True)
    ap.add_argument("--rejection-log", dest="rejection_log", type=Path, required=True)
    args = ap.parse_args()

    if not args.input.exists() or not args.input.is_dir():
        print(f"ERROR: vault directory not found: {args.input}", file=sys.stderr)
        return 1

    vault_name = args.input.name
    entries: list[dict] = []
    rejected: list[dict] = []
    # (entry, supplied key, source) for each accepted note. The keys are
    # reserved after the loop.
    keyed: list[tuple[dict, str, str]] = []

    for md in iter_markdown_files(args.input):
        accepted, rejection = process_file(md, args.input, vault_name)
        if accepted is not None:
            source = str(md.relative_to(args.input))
            supplied_key = accepted["citation_key"]
            # The cleaned key stands in until the keys are reserved below.
            accepted["citation_key"] = citekey_base(supplied_key)
            problem = find_schema_problem(accepted)
            if problem:
                rejected.append({
                    "source": source,
                    "reason": "invalid_field_format",
                    "detail": problem,
                    "raw": source,
                })
                continue
            entries.append(accepted)
            keyed.append((accepted, supplied_key, source))
        elif rejection is not None:
            rejected.append(rejection)

    # Choose which accepted record keeps each base: unchanged keys first,
    # then keys cleaned by dropping spaces and symbols or adding `ref`, then
    # folded keys, with ties in vault order.
    base_owners: dict[str, dict] = {}
    for entry, _, _ in sorted(
        keyed, key=lambda row: (citekey_needs_folding(row[1]), row[1] != row[0]["citation_key"]),
    ):
        base_owners.setdefault(entry["citation_key"], entry)
    # Reserve only bases that an accepted record supplies as-is. A base that
    # exists only after cleaning (such as `Aa` from `A a`) is not reserved, so
    # duplicate suffixes keep the order they had before (#1319).
    supplied_bases = {
        entry["citation_key"] for entry, supplied, *_ in keyed
        if supplied == entry["citation_key"]
    }
    existing_keys = set(supplied_bases)

    # Assign suffixes in vault order within each folding group.
    dropped: set[int] = set()
    for entry, supplied_key, source in sorted(keyed, key=lambda row: citekey_needs_folding(row[1])):
        base = entry["citation_key"]
        if base_owners[base] is entry:
            if base in supplied_bases:
                continue
            if base not in existing_keys:
                # A cleaned or folded base that no record supplies as-is is
                # claimed by its owner when the owner is reached.
                existing_keys.add(base)
                continue
        try:
            entry["citation_key"] = ensure_unique_citekey(supplied_key, existing_keys)
        except CitationKeysExhausted as exc:
            dropped.add(id(entry))
            rejected.append({
                "source": source,
                "reason": "duplicate_citation_key",
                "detail": str(exc),
                "raw": source,
            })
    entries = [entry for entry in entries if id(entry) not in dropped]

    write_passport(args.passport, entries)
    write_rejection_log(
        args.rejection_log,
        adapter_name=ADAPTER_NAME,
        adapter_version=ADAPTER_VERSION,
        rejected=rejected,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
