#!/usr/bin/env python3
"""Deterministic token-conservation audit between revision rounds (#570).

Compares the multisets of numeric tokens, citation tokens
(`<!--ref:-->` / `<!--anchor:-->` markers, bracketed groups, author-year
parentheticals), and optional protected terms between a source text and
its revision — either as a plain pair of drafts or per-op against a #390
revision patch document, attributing every delta to the op's
`roadmap_item_ids` and rendering `ADV-REV-<n>` advisory rows.

Contract boundaries (issue #570):

  - **Advisory, not a gate.** A delta is not a violation — the Revision
    Roadmap may authorize it. The checker surfaces every delta with its
    claimed roadmap items so the round checkpoint can judge; default exit
    is 0 regardless of deltas (`--strict` exits 1 on any delta, for
    fixtures and tests).
  - **Necessary but not sufficient.** Exact-token conservation cannot see
    negation, comparison direction, modality, causal strength, citation
    attachment, or paraphrase-level meaning change. Those stay with the
    LLM/human audit layers; a conserved result must never be presented as
    a semantic-fidelity guarantee.
  - **Fold before split.** The whole text is Unicode-normalized (NFKC +
    dash/minus folding) BEFORE any tokenization, so a fullwidth or
    homoglyph respelling can neither smuggle a changed value past the
    comparison nor false-flag an unchanged one (the #524 ordering
    lesson).
  - Tokens are compared verbatim after folding: `612,418` → `612418` is
    a reported delta, not a silent reformat — formatting changes are for
    the checkpoint to wave through, not for the checker to forgive.

Mechanism shape borrowed from Yila-AI/sci-ssci-skills
(`sci-ssci-polishing`, `scripts/check_invariants.py`), extended with
marker-aware citation tokens, patch-mode attribution, and fold-before-
split normalization.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

if __package__ in (None, ""):  # pragma: no cover - direct CLI invocation
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts._located_tokens import (  # noqa: E402  (one grammar, #1244)
    ANCHOR_MARKER_RE,
    AUTHOR_YEAR_RE,
    COMMENT_RE,
    NUMBER_RE,
    REF_MARKER_RE,
    SQUARE_CITATION_RE,
    extract_citation_tokens,
    extract_numbers,
    extract_numbers_signed,
    normalize_text,
)


def protected_term_counts(text: str, protected_terms) -> Counter:
    """Case-sensitive counts with word boundaries on alphanumeric edges."""
    normalized = normalize_text(text)
    counts: Counter = Counter()
    for term in protected_terms:
        pattern = re.escape(normalize_text(term))
        if term and term[0].isalnum():
            pattern = r"(?<!\w)" + pattern
        if term and term[-1].isalnum():
            pattern = pattern + r"(?!\w)"
        counts[term] = len(re.findall(pattern, normalized))
    return counts


def _counter_delta(source: Counter, revision: Counter) -> dict:
    return {"removed": dict(source - revision), "added": dict(revision - source)}


def _numbers_delta(source: str, revision: str) -> dict:
    """The number change, read two ways. The first reading is the audit's from
    #570, so a change it sees is reported exactly as before. Only when it sees
    none is the second reading used, which keeps a minus sign after `≤`, `≥`,
    `≈` or `≠` (`z≤-0.45` to `z≤0.45` is a change). Neither reading alone sees
    every change: `x≤-1, y=1` to `x≤1, y=-1` is the same multiset in the second
    reading and a change in the first. Known limit: a swap both readings cancel,
    such as `x≤-1, y≥1` to `x≤1, y≥-1`, is reported as conserved."""
    first = _counter_delta(extract_numbers(source), extract_numbers(revision))
    if first["removed"] or first["added"]:
        return first
    return _counter_delta(extract_numbers_signed(source), extract_numbers_signed(revision))


def audit_pair(source: str, revision: str, protected_terms=()) -> dict:
    result = {
        "numbers_delta": _numbers_delta(source, revision),
        "citations_delta": _counter_delta(
            extract_citation_tokens(source), extract_citation_tokens(revision)
        ),
        "protected_terms_delta": _counter_delta(
            protected_term_counts(source, protected_terms),
            protected_term_counts(revision, protected_terms),
        ),
    }
    result["conserved"] = all(
        not delta[side]
        for delta in result.values()
        for side in ("removed", "added")
    )
    return result


def _op_texts(op: dict, blocks: dict) -> tuple[str, str]:
    kind = op["op"]
    block_id = op["block_id"]
    if kind == "insert_after":
        return "", op["new_text"]
    if block_id not in blocks:
        raise ValueError(f"op targets unknown block {block_id}")
    old = blocks[block_id].normalized_text
    if kind == "replace_block":
        return old, op["new_text"]
    if kind == "delete_block":
        return old, ""
    raise ValueError(f"unknown op kind {kind!r}")


def _summarize_delta(delta: dict) -> str:
    parts = []
    for label, key in (
        ("numbers", "numbers_delta"),
        ("citations", "citations_delta"),
        ("protected terms", "protected_terms_delta"),
    ):
        for side in ("removed", "added"):
            tokens = delta[key][side]
            if tokens:
                listed = ", ".join(sorted(tokens))
                parts.append(f"{label} {side} [{listed}]")
    return "; ".join(parts)


def audit_patch(patch: dict, base_text: str, protected_terms=()) -> dict:
    from scripts._block_parser import parse_document

    blocks = parse_document(base_text).block_by_id()
    op_reports = []
    advisory_rows = []
    for op_index, op in enumerate(patch["ops"]):
        old, new = _op_texts(op, blocks)
        delta = audit_pair(old, new, protected_terms)
        roadmap_ids = op.get("roadmap_item_ids", [])
        op_reports.append(
            {
                "op_index": op_index,
                "op": op["op"],
                "block_id": op["block_id"],
                "roadmap_item_ids": roadmap_ids,
                "delta": delta,
            }
        )
        if not delta["conserved"]:
            roadmap = ", ".join(roadmap_ids) or "(none)"
            advisory_rows.append(
                f"ADV-REV-{len(advisory_rows) + 1}: op {op_index} {op['op']} "
                f"{op['block_id']} (roadmap: {roadmap}) — {_summarize_delta(delta)}"
            )
    return {
        "conserved": not advisory_rows,
        "op_reports": op_reports,
        "advisory_rows": advisory_rows,
    }


def _split_terms(raw: str | None) -> list[str]:
    return [t.strip() for t in raw.split(",") if t.strip()] if raw else []


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="mode", required=True)

    pair = sub.add_parser("pair", help="audit two full drafts")
    pair.add_argument("--source", type=Path, required=True)
    pair.add_argument("--revision", type=Path, required=True)

    patch = sub.add_parser("patch", help="audit a #390 patch against its base")
    patch.add_argument("--patch", type=Path, required=True)
    patch.add_argument("--base", type=Path, required=True)

    for p in (pair, patch):
        p.add_argument("--protected-terms", help="comma-separated protected terms")
        p.add_argument(
            "--strict",
            action="store_true",
            help="exit 1 on any delta (advisory default: always exit 0)",
        )

    args = parser.parse_args(argv)
    terms = _split_terms(args.protected_terms)
    if args.mode == "pair":
        report = audit_pair(
            args.source.read_text(encoding="utf-8"),
            args.revision.read_text(encoding="utf-8"),
            terms,
        )
    else:
        report = audit_patch(
            json.loads(args.patch.read_text(encoding="utf-8")),
            args.base.read_text(encoding="utf-8"),
            terms,
        )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if (args.strict and not report["conserved"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
