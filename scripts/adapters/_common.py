"""Shared helpers for ARS reference adapters.

These helpers are used by folder_scan.py, zotero.py, and obsidian.py.
They are also what a user-written adapter would copy and adapt.
"""
from __future__ import annotations
import datetime
import functools
import hashlib
import io
import json
import re
import unicodedata
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator


def path_to_file_uri(path: Path | str) -> str:
    """Build an RFC 8089 ``file://`` URI from a filesystem path.

    Uses ``Path.as_uri()`` after resolving so spaces and reserved
    characters are percent-encoded (``Lee 2024 paper.pdf`` →
    ``file:///.../Lee%202024%20paper.pdf``). Naive ``f"file://{path}"``
    yields invalid URIs and is the codex-flagged P1 from T7.
    """
    return Path(path).resolve().as_uri()

ADAPTER_SPEC_VERSION = "1.0.0"  # bump when overview.md contract changes

_ENTRY_SCHEMA_PATH = (
    Path(__file__).resolve().parents[2]
    / "shared/contracts/passport/literature_corpus_entry.schema.json"
)
_RE_DOI_PREFIX = re.compile(r"^(?:https?://(?:dx\.|www\.)?doi\.org/|doi:)", re.I)
# Same pattern as `doi` in literature_corpus_entry.schema.json.
_RE_BARE_DOI = re.compile(r"10\.[0-9]{4,9}/[^\s]+")
_NON_ALNUM = re.compile(r"[^A-Za-z0-9]+")
_TITLE_WORD = re.compile(r"[A-Za-z]+")
_STOPWORDS = {
    "a", "an", "the", "of", "in", "on", "at", "by", "for", "to", "with",
    "and", "or", "but", "is", "are", "was", "were",
}


@functools.lru_cache(maxsize=1)
def _entry_validator() -> Draft202012Validator:
    schema = json.loads(_ENTRY_SCHEMA_PATH.read_text(encoding="utf-8"))
    return Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER)


def find_schema_problem(entry: dict[str, Any]) -> str | None:
    """Describe the first way `entry` fails the corpus entry schema, or return None.

    overview.md section 4 says an adapter must not emit an invalid entry, so
    a caller sends a failing entry to the rejection log as invalid_field_format.
    """
    errors = sorted(
        _entry_validator().iter_errors(entry),
        key=lambda error: [str(part) for part in error.absolute_path],
    )
    if not errors:
        return None
    where = ".".join(str(part) for part in errors[0].absolute_path) or "entry"
    return f"{where}: {errors[0].message[:200]}"


def strip_doi(doi: str | None) -> str | None:
    """Remove every leading DOI prefix. Blank input and bare prefixes give None."""
    if not doi:
        return None
    value = doi.strip()
    while prefix := _RE_DOI_PREFIX.match(value):
        value = value[prefix.end():].strip()
    return value or None


def coerce_doi(raw: Any) -> tuple[str | None, str | None]:
    """Turn a source DOI value into a bare DOI.

    Returns (doi, None) on success, where doi is None for an absent or blank
    value, or (None, error_detail) for a value that overview.md section 4
    sends to the rejection log as invalid_field_format.
    """
    if raw is None:
        return None, None
    if not isinstance(raw, str):
        return None, f"DOI must be a string, got {type(raw).__name__}"
    doi = strip_doi(raw)
    if doi and not _RE_BARE_DOI.fullmatch(doi):
        return None, f"DOI is not a bare DOI after removing prefixes: {doi}"
    return doi, None


def sanitize_citation_key(raw: str) -> str:
    """Strip non-alphanumeric characters. Does NOT lowercase."""
    return _NON_ALNUM.sub("", raw)


def _first_title_word_non_stopword(title_hint: str | None) -> str:
    if not title_hint:
        return ""
    for word in _TITLE_WORD.findall(title_hint):
        if word.lower() not in _STOPWORDS:
            return word.lower()
    return ""


def _alpha_suffixes():
    """Yield 'a', 'b', ..., 'z', 'aa', 'ab', ..., 'zz'."""
    for c in "abcdefghijklmnopqrstuvwxyz":
        yield c
    for c1 in "abcdefghijklmnopqrstuvwxyz":
        for c2 in "abcdefghijklmnopqrstuvwxyz":
            yield c1 + c2


def make_citation_key(
    *, family: str, year: int, title_hint: str | None, existing: set[str]
) -> str:
    """Build a collision-safe citation key.

    Pattern: {family_lower}{year}{first_title_word_or_empty}. If that is
    already in `existing`, append `a`, `b`, `c`, ... (then aa, ab, ...).
    The chosen key is added to `existing` by reference.

    Falls back to "ref" when the sanitized base is empty (e.g., empty
    family with year=0 and no title_hint).
    """
    base = f"{family.lower()}{year}{_first_title_word_non_stopword(title_hint)}"
    base = sanitize_citation_key(base)
    # citation_key schema requires ^[A-Za-z]... so a pure-digit base
    # (e.g. family='' year=2024) would fail schema validation. Fall back.
    if not base or not base[0].isalpha():
        base = "ref"

    if base not in existing:
        existing.add(base)
        return base

    for suffix in _alpha_suffixes():
        candidate = f"{base}{suffix}"
        if candidate not in existing:
            existing.add(candidate)
            return candidate
    raise RuntimeError("exhausted citation key suffix space")  # practically unreachable


class CitationKeysExhausted(RuntimeError):
    """Every key that can be built from a citation key's base is taken."""


def citekey_needs_folding(key: str) -> bool:
    """Whether ``citekey_base`` folds ``key`` to ASCII.

    Only a key with a letter or number outside ASCII, or with a combining
    mark whose Unicode combining class is not 0 (such as an accent stored
    apart from its letter), is folded. Any other key only has characters
    dropped, so normalization never changes it (``™`` is dropped, not
    turned into ``TM``).
    """
    return any((ch.isalnum() and not ch.isascii()) or unicodedata.combining(ch) for ch in key)


def citekey_base(key: str) -> str:
    """Clean a supplied citation key into the base ``ensure_unique_citekey`` uses.

    The schema pattern ``^[A-Za-z][A-Za-z0-9_:-]*$`` is ASCII only, so a
    key that ``citekey_needs_folding`` is NFKD-normalized first: accented
    letters and full-width letters and digits become plain ASCII
    (``Müller`` -> ``Muller``). Then only ASCII letters, digits
    and ``_:-`` are kept. Empty / leading-digit / leading-punct bases
    fall back to ``ref``.

    Different keys can fold to the same text (``王2020`` and ``李2020`` both
    give ``ref2020``), so a folded base ends with a hash of the supplied
    key in NFC form (``ref2020-6950e976``). A suffix given in input order
    would move to another work when items are added, and a draft that cites
    the key would then cite that work (#1318).
    """
    digest = ""
    if citekey_needs_folding(key):
        # surrogatepass: json.load can return a key with a lone surrogate.
        nfc = unicodedata.normalize("NFC", key).encode("utf-8", "surrogatepass")
        digest = hashlib.sha256(nfc).hexdigest()[:8]
        key = unicodedata.normalize("NFKD", key)
    base = "".join(ch for ch in key if (ch.isascii() and ch.isalnum()) or ch in "_:-")
    if not base or not base[0].isalpha():
        # Prefix with 'ref' so the result satisfies the schema's
        # leading-letter constraint while preserving the original
        # numeric/punctuated tail when one exists.
        base = f"ref{base}" if base else "ref"
    return f"{base}-{digest}" if digest else base


def ensure_unique_citekey(key: str, existing: set[str]) -> str:
    """Disambiguate a pre-existing citation key against ``existing``.

    Used by adapters whose source already supplies a citekey (zotero
    Better BibTeX, obsidian frontmatter ``citekey:``). The returned
    key is cleaned by ``citekey_base`` to satisfy the schema pattern
    and is added to ``existing`` by reference. Collisions get an alpha
    suffix (a, b, ..., z, aa, ...) just like ``make_citation_key``.
    Raises ``CitationKeysExhausted`` when the base and all 702 suffixed
    keys are taken.
    """
    base = citekey_base(key)
    if base not in existing:
        existing.add(base)
        return base

    for suffix in _alpha_suffixes():
        candidate = f"{base}{suffix}"
        if candidate not in existing:
            existing.add(candidate)
            return candidate
    raise CitationKeysExhausted(f"{base!r} and every suffixed key up to {base + 'zz'!r} are taken")


def parse_csl_name(raw: str) -> dict[str, str]:
    """Parse a single name string into a CSL-JSON name object.

    Rules:
    - "{Institution Name}" -> {"literal": "Institution Name"}
    - "Family, Given" -> {"family": "Family", "given": "Given"}
    - "Family" (single token) -> {"family": "Family"}
    """
    raw = raw.strip()
    if raw.startswith("{") and raw.endswith("}"):
        return {"literal": raw[1:-1].strip()}
    if "," in raw:
        family, _, given = raw.partition(",")
        return {"family": family.strip(), "given": given.strip()}
    return {"family": raw}


def parse_semicolon_names(raw: str) -> list[dict[str, str]]:
    """Parse 'A, B; C, D' into a CSL name list. Empty segments are skipped."""
    raw = raw.strip()
    if not raw:
        return []
    return [parse_csl_name(part) for part in raw.split(";") if part.strip()]


class _StableSafeDumper(yaml.SafeDumper):
    """SafeDumper that preserves U+0085 (NEL) across YAML 1.1 round-trips.

    PyYAML 6.0.x emits raw U+0085 inside single-quoted scalars without
    doubling the line break, so yaml.safe_load folds U+0085 into a space.
    Double-quoting strings containing U+0085 makes PyYAML emit ``\\N``,
    which round-trips losslessly while leaving all other strings unchanged.
    """


def _represent_str_preserving_nel(
    dumper: yaml.SafeDumper, value: str
) -> yaml.ScalarNode:
    style = '"' if "\u0085" in value else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", value, style=style)


_StableSafeDumper.add_representer(str, _represent_str_preserving_nel)


def dump_yaml_stable(data: Any) -> str:
    """Dump YAML with sorted keys and deterministic formatting."""
    buf = io.StringIO()
    yaml.dump(
        data,
        buf,
        Dumper=_StableSafeDumper,
        sort_keys=True,
        default_flow_style=False,
        allow_unicode=True,
        width=1000,
    )
    return buf.getvalue()


def now_iso() -> str:
    """ISO 8601 in UTC with trailing 'Z' (RFC 3339 compatible)."""
    return datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def write_passport(path: Path, entries: list[dict[str, Any]]) -> None:
    """Write passport.yaml with literature_corpus[] sorted by citation_key."""
    sorted_entries = sorted(entries, key=lambda e: e.get("citation_key", ""))
    doc = {"literature_corpus": sorted_entries}
    path.write_text(dump_yaml_stable(doc), encoding="utf-8")


def write_rejection_log(
    path: Path,
    *,
    adapter_name: str,
    adapter_version: str,
    rejected: list[dict[str, Any]],
    input_source: str | None = None,
    total_input: int | None = None,
    total_accepted: int | None = None,
) -> None:
    """Write rejection_log.yaml with rejected[] sorted by source.

    summary.total_rejected is always set from len(rejected). When the caller
    knows the upstream input or accept count, pass total_input / total_accepted
    so the summary tells the full story; otherwise those keys are omitted.
    """
    sorted_rejected = sorted(rejected, key=lambda r: r.get("source", ""))
    summary: dict[str, int] = {"total_rejected": len(sorted_rejected)}
    if total_input is not None:
        summary["total_input"] = total_input
    if total_accepted is not None:
        summary["total_accepted"] = total_accepted

    doc: dict[str, Any] = {
        "adapter_name": adapter_name,
        "adapter_version": adapter_version,
        "generated_at": now_iso(),
        "rejected": sorted_rejected,
        "summary": summary,
    }
    if input_source is not None:
        doc["input_source"] = input_source

    path.write_text(dump_yaml_stable(doc), encoding="utf-8")
