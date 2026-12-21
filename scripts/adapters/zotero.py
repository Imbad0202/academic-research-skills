#!/usr/bin/env python3
"""zotero: produce a literature_corpus passport from a Better BibTeX
Extension JSON export. Reads only local files; does not call the Zotero
Web API.

See design doc §5.3. Users who want a live-sync API-based variant are
expected to write their own adapter using this file as a starting point
(see overview.md extension-point guidance).

Usage:
  python scripts/adapters/zotero.py \
      --input <bbt_export.json> --passport <out.yaml> --rejection-log <out.yaml>
"""
from __future__ import annotations
import argparse
import json
import re
import sys
from pathlib import Path
from typing import NamedTuple

# Allow running as a script: ensure repo root is importable for
# `from scripts.adapters._common import ...`
_THIS = Path(__file__).resolve()
_REPO_ROOT = _THIS.parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from scripts.adapters._common import (  # noqa: E402
    CitationKeysExhausted,
    citekey_base,
    citekey_needs_folding,
    coerce_doi,
    ensure_unique_citekey,
    find_schema_problem,
    write_passport,
    write_rejection_log,
    now_iso,
)

ADAPTER_NAME = "zotero.py"
ADAPTER_VERSION = "1.1.2"

# v3.10 (spec §3 PR-B item 13): Zotero item type → venue_type. Zotero's itemType
# is structured source metadata, so this is `adapter_declared` provenance — NOT
# inference from free-form text (R-L3-2-D). Item types not in this map (or absent)
# yield venue_type: unknown + venue_type_provenance: unknown, honoring the §3-PR-B-4
# pair invariant (venue_type present ⟺ provenance present; unknown ⟹ unknown).
ZOTERO_ITEM_TYPE_TO_VENUE_TYPE = {
    "journalArticle": "journal-article",
    "conferencePaper": "conference-paper",
    "book": "book",
    "bookSection": "chapter",
    "thesis": "dissertation",
    "preprint": "preprint",
    "report": "report",
    "dataset": "dataset",
}


def map_venue_type(item_type: str | None) -> tuple[str, str]:
    """Map a Zotero itemType to (venue_type, venue_type_provenance).

    Known structured types map to a declared venue_type with `adapter_declared`
    provenance. Unknown / absent types map to (`unknown`, `unknown`) — the type
    is never guessed from free-form text."""
    vt = ZOTERO_ITEM_TYPE_TO_VENUE_TYPE.get((item_type or "").strip())
    if vt is None:
        return "unknown", "unknown"
    return vt, "adapter_declared"

RE_YEAR = re.compile(r"\b((?:19|20)\d{2})\b")
# Read only when RE_YEAR finds nothing, so a modern year always wins. Anchored
# to the start because a later number can be a time zone offset (+1200).
RE_YEAR_BEFORE_1900 = re.compile(r"^(?:c\.\s*)?(1[0-8]\d{2})\b")
RE_STRIP_HTML = re.compile(r"<[^>]+>")
# The `select` link Better BibTeX writes for an item of a group library; a
# Zotero item key is eight upper-case letters and digits.
RE_GROUP_SELECT = re.compile(r"zotero://select/groups/[1-9][0-9]*/items/([A-Z0-9]{8})")

# Design doc §410: date strings whose first token is a month or season name
# are ambiguous and must be rejected — the year may be in a non-standard position.
_SEASONAL_PREFIXES = re.compile(
    r"^\s*(?:"
    r"jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?"
    r"|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?"
    r"|spring|summer|fall|autumn|winter"
    r")\b",
    re.IGNORECASE,
)


# Fields read as strings. DOI is not listed because coerce_doi checks it.
_STRING_FIELDS = (
    "citationKey", "key", "itemType", "title", "publicationTitle",
    "proceedingsTitle", "bookTitle", "abstractNote", "select",
)
# Fields read as lists of objects, and the string fields of those objects.
_OBJECT_LIST_FIELDS = {
    "creators": ("creatorType", "name", "lastName", "firstName"),
    "tags": ("tag",),
    "notes": ("note",),
}


def _is_wrong_string(value) -> bool:
    return value is not None and not isinstance(value, str)


def find_wrong_type(item: dict) -> str | None:
    """Return a description of the first field with the wrong JSON type, or None.

    Null means absent, so the required-field checks handle it. overview.md
    section 5 sends these items to the rejection log instead of stopping the run.
    """
    for field in _STRING_FIELDS:
        if _is_wrong_string(item.get(field)):
            return f"{field} must be a string, got {type(item[field]).__name__}"
    item_id = item.get("itemID")
    if item_id is not None and (isinstance(item_id, bool) or not isinstance(item_id, (int, str))):
        return f"itemID must be an integer or a string, got {type(item_id).__name__}"
    for field in ("date", "issued"):  # a date string or a CSL date object
        value = item.get(field)
        if value is not None and not isinstance(value, (str, dict)):
            return f"{field} must be a string or an object, got {type(value).__name__}"
    for field, subfields in _OBJECT_LIST_FIELDS.items():
        value = item.get(field)
        if value is None:
            continue
        if not isinstance(value, list):
            return f"{field} must be a list, got {type(value).__name__}"
        for element in value:
            if not isinstance(element, dict):
                return f"{field} must hold objects, got {type(element).__name__}"
            for subfield in subfields:
                if _is_wrong_string(element.get(subfield)):
                    return f"{field}[].{subfield} must be a string, got {type(element[subfield]).__name__}"
    return None


class _AuthorsResult(NamedTuple):
    """Structured return from extract_authors — avoids leaking a sentinel into
    the type system while still conveying why the result is empty."""
    authors: list[dict] | None  # None = no valid authors
    had_blank_literal: bool     # True = a corporate-author entry had an empty name


def extract_authors(creators: list[dict]) -> _AuthorsResult:
    """Pull only author-type creators.

    Returns an _AuthorsResult whose ``authors`` field is:
    - A non-empty list when valid authors are found.
    - None otherwise (caller checks ``had_blank_literal`` to distinguish
      "no author-type creators at all" from "blank corporate name").
    """
    out: list[dict] = []
    had_blank_literal = False
    for c in creators or []:
        if c.get("creatorType") != "author":
            continue
        if c.get("name") is not None:  # institution / corporate author
            literal = c["name"].strip()
            if not literal:
                # blank name would produce {"literal": ""} which violates the schema
                had_blank_literal = True
                continue
            out.append({"literal": literal})
            continue
        family = (c.get("lastName") or "").strip()
        given = (c.get("firstName") or "").strip()
        if not family:
            continue
        entry: dict[str, str] = {"family": family}
        if given:
            entry["given"] = given
        out.append(entry)
    return _AuthorsResult(authors=out if out else None, had_blank_literal=had_blank_literal)


def extract_year(date_val: str | dict | None) -> int | None:
    """Extract a four-digit year from a date value.

    Accepts:
    - A plain string like "2024", "2024-03", "2024-03-15"
    - A CSL ``issued`` dict like ``{"date-parts": [[2023]]}``

    Returns None for seasonal / month-leading strings ("Spring 2024",
    "January 2024"), strings with no recognizable YYYY pattern, and
    malformed CSL dicts.
    """
    if not date_val:
        return None

    # CSL issued dict: {"date-parts": [[2023, ...]]}
    if isinstance(date_val, dict):
        parts = date_val.get("date-parts")
        if parts and isinstance(parts, list) and parts[0] and isinstance(parts[0], list):
            # CSL-JSON date-parts hold integers or numeric strings.
            if isinstance(parts[0][0], (bool, float)):
                return None
            try:
                return int(parts[0][0])
            except (TypeError, ValueError):
                return None
        return None

    date_str = str(date_val).strip()
    if not date_str:
        return None

    # Reject seasonal / month-leading strings before the year regex fires,
    # since RE_YEAR.search() is unanchored and would accept "Spring 2024".
    if _SEASONAL_PREFIXES.match(date_str):
        return None

    m = RE_YEAR.search(date_str) or RE_YEAR_BEFORE_1900.search(date_str)
    if m:
        return int(m.group(1))
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", type=Path, required=True, help="BBT JSON export file")
    ap.add_argument("--passport", type=Path, required=True)
    ap.add_argument("--rejection-log", dest="rejection_log", type=Path, required=True)
    args = ap.parse_args()

    try:
        raw = args.input.read_text(encoding="utf-8")
    except FileNotFoundError:
        print(f"ERROR: input not found: {args.input}", file=sys.stderr)
        return 1
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        print(f"ERROR: input is not valid JSON: {e}", file=sys.stderr)
        return 1
    # A Better BibTeX JSON export is an object that holds the items next to
    # its config, version and collections. A bare array of items is also read.
    if isinstance(data, dict) and isinstance(data.get("items"), list):
        data = data["items"]
    if not isinstance(data, list):
        got = "an object without an items array" if isinstance(data, dict) else type(data).__name__
        print(
            "ERROR: expected a Better BibTeX JSON export (an object with an "
            f"items array) or an array of items, got {got}",
            file=sys.stderr,
        )
        return 1

    entries: list[dict] = []
    rejected: list[dict] = []
    # (entry, supplied key, source, raw item) for each accepted item. The
    # keys are reserved after the loop.
    keyed: list[tuple[dict, str, str, dict]] = []

    for item in data:
        if not isinstance(item, dict):
            rejected.append({
                "source": "<unknown>",
                "reason": "invalid_field_format",
                "detail": f"item must be an object, got {type(item).__name__}",
                "raw": json.dumps(item),
            })
            continue

        citekey = item.get("citationKey") or ""
        # Folded keys hash the original text, including surrounding whitespace.
        if isinstance(citekey, str) and not citekey.strip():
            citekey = ""
        item_id = str(item.get("itemID") or "").strip()
        zotero_key = str(item.get("key") or "").strip()
        source_key = item_id or str(citekey) or "<unknown>"

        wrong_type = find_wrong_type(item)
        if wrong_type:
            rejected.append({
                "source": source_key,
                "reason": "invalid_field_format",
                "detail": wrong_type,
                "raw": item,
            })
            continue

        # Validate all required fields up front; collect every missing field name
        # so the rejection log gives the full picture in one entry.
        missing: list[str] = []

        if not citekey:
            missing.append("citation_key")

        title = (item.get("title") or "").strip()
        if not title:
            missing.append("title")

        authors_result = extract_authors(item.get("creators", []))
        if authors_result.authors is None:
            missing.append("authors")

        # `date` is read first; `issued` (CSL) is the fallback for BBT exports
        # that omit or leave blank the Zotero `date` field in favour of the CSL form.
        raw_date = item.get("date")
        date_val = (
            raw_date.strip() if isinstance(raw_date, str) else raw_date
        ) or item.get("issued")
        year = extract_year(date_val)
        if not year:
            missing.append("year")

        # A group item's `select` link names its group library; one whose key
        # is not the row's own `key` would open another item, so it is not used.
        group_select = RE_GROUP_SELECT.fullmatch(item.get("select") or "")
        if group_select and zotero_key and group_select.group(1) != zotero_key:
            group_select = None

        # Design §5.3: source_pointer must be a real Zotero URI, built from
        # the 8-char item key (or itemID when there is no key), or the group
        # link above.  @citekey is not a documented Zotero URI form and is
        # rejected.
        if not item_id and not zotero_key and not group_select:
            missing.append("source_pointer")

        if missing:
            # Preserve backward-compatible reason strings for the single-field
            # cases that existing callers already test against.
            if missing == ["authors"] and not authors_result.had_blank_literal:
                reason = "authors_unparseable"
            elif missing == ["year"]:
                reason = "year_unparseable"
            else:
                reason = "missing_required_field"
            rejected.append({
                "source": source_key,
                "reason": reason,
                "raw": item,
                "missing_fields": missing,
            })
            continue

        doi, doi_error = coerce_doi(item.get("DOI"))
        if doi_error:
            rejected.append({
                "source": source_key,
                "reason": "invalid_field_format",
                "detail": doi_error,
                "raw": item,
            })
            continue

        # Both branches below are only reached when missing is empty, so all
        # required fields are guaranteed valid at this point. The cleaned key
        # stands in until the keys are reserved after the loop.
        cleaned_key = citekey_base(citekey)

        # Zotero reads zotero://select/items/<libraryID>_<key>, 0 being the
        # user's library. A Better BibTeX export gives each item its key and
        # a numeric itemID that is local to one database, so the key comes
        # first; an item without a key falls back to itemID. An item of a
        # group library is not in the user's library: Better BibTeX's
        # `select` names its group, and Zotero's select handler reads
        # zotero://select/groups/<groupID>/items/<key>.
        if group_select:
            source_pointer = group_select.group(0)
        else:
            source_pointer = f"zotero://select/items/0_{zotero_key or item_id}"

        venue = (
            (item.get("publicationTitle") or "").strip()
            or (item.get("proceedingsTitle") or "").strip()
            or (item.get("bookTitle") or "").strip()
            or None
        )

        entry: dict = {
            "citation_key": cleaned_key,
            "title": title,
            "authors": authors_result.authors,
            "year": year,
            "source_pointer": source_pointer,
            "obtained_via": "zotero-bbt-export",
            "obtained_at": now_iso(),
            "adapter_name": ADAPTER_NAME,
            "adapter_version": ADAPTER_VERSION,
        }
        if venue:
            entry["venue"] = venue
        # v3.10: declare venue_type from the structured Zotero itemType. Always
        # emit the pair together (venue_type + venue_type_provenance) so the
        # schema pair-invariant holds; unknown types declare unknown/unknown.
        venue_type, venue_type_provenance = map_venue_type(item.get("itemType"))
        entry["venue_type"] = venue_type
        entry["venue_type_provenance"] = venue_type_provenance
        if doi:
            entry["doi"] = doi
        tags = [t.get("tag") for t in item.get("tags") or [] if t.get("tag")]
        if tags:
            entry["tags"] = tags
        abstract = item.get("abstractNote")
        if abstract:
            entry["abstract"] = abstract
        notes = item.get("notes") or []
        if notes:
            plain = "\n\n".join(
                RE_STRIP_HTML.sub("", n.get("note", ""))
                for n in notes
                if n.get("note")
            )
            if plain.strip():
                entry["user_notes"] = plain

        problem = find_schema_problem(entry)
        if problem:
            rejected.append({
                "source": source_key,
                "reason": "invalid_field_format",
                "detail": problem,
                "raw": item,
            })
            continue

        entries.append(entry)
        keyed.append((entry, citekey, source_key, item))

    # Choose which accepted record keeps each base: unchanged keys first,
    # then keys cleaned by dropping spaces and symbols or adding `ref`, then
    # folded keys, with ties in input order.
    base_owners: dict[str, dict] = {}
    for entry, _, _, _ in sorted(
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
    seen_keys = set(supplied_bases)

    # Assign suffixes in input order within each folding group.
    dropped: set[int] = set()
    for entry, citekey, source, raw in sorted(keyed, key=lambda row: citekey_needs_folding(row[1])):
        base = entry["citation_key"]
        if base_owners[base] is entry:
            if base in supplied_bases:
                continue
            if base not in seen_keys:
                # A cleaned or folded base that no record supplies as-is is
                # claimed by its owner when the owner is reached.
                seen_keys.add(base)
                continue
        try:
            entry["citation_key"] = ensure_unique_citekey(citekey, seen_keys)
        except CitationKeysExhausted as exc:
            dropped.add(id(entry))
            rejected.append({
                "source": source,
                "reason": "duplicate_citation_key",
                "detail": str(exc),
                "raw": raw,
            })
    entries = [entry for entry in entries if id(entry) not in dropped]

    write_passport(args.passport, entries)
    # input_source is intentionally omitted: it is a machine-dependent absolute
    # path that would make the golden fixture non-portable. The rejection log
    # schema marks input_source as optional precisely for this use case.
    write_rejection_log(
        args.rejection_log,
        adapter_name=ADAPTER_NAME,
        adapter_version=ADAPTER_VERSION,
        rejected=rejected,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
