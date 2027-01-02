"""Shared constants for v3.8 claim-faithfulness audit.

Single source of truth for the literals + regexes that appear in BOTH the
lint (`check_claim_audit_consistency.py`) and the pipeline runtime
(`claim_audit_pipeline.py`). Re-declaring these in both places opens a
drift hole — a spec bump that updates the lint without updating the
runtime would change one side silently. Tests cover both call sites; the
shared import binds them.

See docs/design/2026-05-15-issue-103-claim-alignment-audit-spec.md §3.1
(matrix + INV catalogue) and §4 step 3 (sampling) for canonical
definitions.
"""
from __future__ import annotations

import inspect
import re
from typing import Any

# Canonical sentinel for the MANIFEST-MISSING fallback path (spec §3.1 INV-15).
SENTINEL_MANIFEST_ID = "M-0000-00-00T00:00:00Z-0000"

# INV-6 canonical rationale prefix (v3.7.3 R-L3-1-A firm rule).
INV6_RATIONALE_PREFIX = "v3.7.3 R-L3-1-A violation"

# INV-14 audit-tool-failure rationale fault-class tags.
INV14_FAULT_CLASS_TAGS: tuple[str, ...] = (
    "judge_timeout",
    "judge_api_error",
    "judge_parse_error",
    "cache_corruption",
    "retrieval_api_error",
    "retrieval_timeout",
    "retrieval_network_error",
)

# Sampling strategy literal (S-INV schema constant).
SAMPLING_STRATEGY = "stratified_buckets_v1"

# Sub-claim breakdown sub_verdict enum (claim_audit_result.schema.json #213).
# The "non-SUPPORTED" set is the valid OPPOSING verdicts only — a missing or
# out-of-enum sub_verdict must NOT count as non-SUPPORTED, or a degenerate
# breakdown `[SUPPORTED, <missing>]` would masquerade as true-partial.
SUBCLAIM_VERDICTS: frozenset[str] = frozenset({"SUPPORTED", "UNSUPPORTED", "AMBIGUOUS"})
SUBCLAIM_NON_SUPPORTED: frozenset[str] = frozenset({"UNSUPPORTED", "AMBIGUOUS"})

# Claim centrality labels and retrieval scope enum (claim_audit_result.schema.json #1233).
CLAIM_CENTRALITY_LABELS: frozenset[str] = frozenset(
    {"central", "peripheral", "second_hand", "undetermined"}
)
CLAIM_CENTRALITY_ADVISORY_LABELS: frozenset[str] = frozenset({"peripheral", "second_hand"})
RETRIEVAL_SCOPES: frozenset[str] = frozenset({"full_text", "abstract_only"})
CENTRALITY_ADVISORY_MAX_LEN = 1000
# Stands in for advisory text that the judge left out of a second_hand result.
SECOND_HAND_ADVISORY_FALLBACK: dict[str, str] = {
    "located_passage": "The judge did not report the passage.",
    "suggested_rewording": (
        "Cite the original work, or say that this source reports a result from another work."
    ),
}


def is_well_formed_centrality_advisory(
    advisory: object, *, max_len: int | None = CENTRALITY_ADVISORY_MAX_LEN
) -> bool:
    """True iff `advisory` carries non-empty located_passage and suggested_rewording (#1233).

    When `max_len` is None, checks type and non-empty stripped strings only
    (used by the pipeline before success-path length clamping). When `max_len`
    is set (default 1000, matching claim_audit_result.schema.json), also
    enforces the upper length bound (used by the consistency lint).
    """
    if not isinstance(advisory, dict):
        return False
    for field in ("located_passage", "suggested_rewording"):
        value = advisory.get(field)
        if not isinstance(value, str) or not value.strip():
            return False
        if max_len is not None and len(value) > max_len:
            return False
    return True


def is_usable_supported_result(result: Any) -> bool:
    """True iff `result` is a SUPPORTED verdict that the pipeline can emit (#1233).

    The pipeline rejects a judge result without `rationale` as judge_parse_error.
    """
    return (
        isinstance(result, dict)
        and result.get("judgment") == "SUPPORTED"
        and "rationale" in result
    )


def extract_effective_centrality(
    result: Any, *, retrieval_scope: str | None = None
) -> str | None:
    """Return the `claim_centrality` label that the pipeline emits, or None (#1233).

    Only usable SUPPORTED results can carry `claim_centrality`. Under
    `abstract_only`, every valid label becomes `undetermined`. Otherwise
    `peripheral` requires a well-formed `centrality_advisory`. `second_hand` does
    not: it blocks the output, so the pipeline keeps it and fills the advisory.
    Used by both the pipeline validator (to drop invalid centrality fields
    without failing a valid SUPPORTED verdict) and calibration scoring.
    """
    if not is_usable_supported_result(result):
        return None
    centrality = result.get("claim_centrality")
    if not isinstance(centrality, str) or centrality not in CLAIM_CENTRALITY_LABELS:
        return None
    if retrieval_scope == "abstract_only":
        return "undetermined"
    if centrality == "peripheral" and not is_well_formed_centrality_advisory(
        result.get("centrality_advisory"), max_len=None
    ):
        return None
    return centrality


def judge_accepts_kwarg(judge_fn: Any, kwarg_name: str) -> bool:
    """Return True if `judge_fn` accepts `kwarg_name` as a keyword argument (#1233).

    Inspects the callable signature before invocation so legacy 6-arg judges
    omit `retrieval_scope` without catching genuine internal `TypeError`s. A
    callable whose signature cannot be read is treated as a legacy judge.
    """
    try:
        sig = inspect.signature(judge_fn)
    except Exception:  # noqa: BLE001 — a broken signature must not abort the audit
        return False
    for param in sig.parameters.values():
        if param.kind == inspect.Parameter.VAR_KEYWORD:
            return True
    return _judge_names_kwarg(judge_fn, kwarg_name)


def _judge_names_kwarg(judge_fn: Any, kwarg_name: str) -> bool:
    """True if `judge_fn` names `kwarg_name` in its signature, not only via `**kwargs`."""
    try:
        sig = inspect.signature(judge_fn)
    except Exception:  # noqa: BLE001 — a broken signature must not abort the audit
        return False
    target = sig.parameters.get(kwarg_name)
    return target is not None and target.kind in (
        inspect.Parameter.POSITIONAL_OR_KEYWORD,
        inspect.Parameter.KEYWORD_ONLY,
    )


def call_judge(judge_fn: Any, judge_kwargs: dict[str, Any], kwarg_name: str = "retrieval_scope") -> Any:
    """Call `judge_fn(**judge_kwargs)`; drop `kwarg_name` once if a wrapper rejects it (#1184 item 63).

    `judge_accepts_kwarg` cannot tell a judge that reads `**kwargs` from a
    wrapper that forwards `**kwargs` to an older six-argument judge. When the
    call raises `TypeError` for an unexpected `kwarg_name`, and `judge_fn`
    does not name that argument itself, the call is made once more without it.
    Any other `TypeError`, and any error from the second call, propagates.
    """
    try:
        return judge_fn(**judge_kwargs)
    except TypeError as exc:
        if (
            kwarg_name not in judge_kwargs
            or f"unexpected keyword argument '{kwarg_name}'" not in str(exc)
            or _judge_names_kwarg(judge_fn, kwarg_name)
        ):
            raise
    retry_kwargs = {k: v for k, v in judge_kwargs.items() if k != kwarg_name}
    return judge_fn(**retry_kwargs)


def is_true_partial_breakdown(breakdown: object) -> bool:
    """True iff `breakdown` is a well-formed true-partial decomposition (#213).

    Single source of truth for the INV-19 true-partial test, shared by the lint
    (`check_claim_audit_consistency.py`), the runtime
    (`claim_audit_pipeline.py` PARTIAL normalization + judge-output validation),
    and the calibration subset metric (`claim_audit_calibration.py`). A list of
    >=2 dict items whose sub_verdicts include >=1 SUPPORTED AND >=1 valid
    non-SUPPORTED ({UNSUPPORTED, AMBIGUOUS}). A missing / out-of-enum sub_verdict
    is NOT counted as non-SUPPORTED.

    NOTE: this is the *content-shape* gate only. The lint additionally pins the
    enclosing row's judgment/defect_stage (INV-19) and the calibration subset
    metric additionally matches the breakdown against each fixture's expected
    sub-claims — neither of those belongs here.
    """
    if not isinstance(breakdown, list) or len(breakdown) < 2:
        return False
    verdicts = [
        item.get("sub_verdict")
        for item in breakdown
        if isinstance(item, dict) and isinstance(item.get("sub_verdict"), str)
    ]
    has_supported = any(v == "SUPPORTED" for v in verdicts)
    has_non_supported = any(v in SUBCLAIM_NON_SUPPORTED for v in verdicts)
    return has_supported and has_non_supported


def _is_schema_shaped_item(item: object) -> bool:
    """True iff a breakdown item satisfies the schema item shape (#213).

    Each item MUST be a dict with a non-empty-string `sub_claim_text` and a
    `sub_verdict` in the closed enum. The runtime needs this BEFORE it copies an
    item onto an emitted row — `is_true_partial_breakdown` only checks the verdict
    *mix*, so a degenerate item like `{"sub_verdict": "UNSUPPORTED"}` (no text)
    passes the mix gate but would emit `sub_claim_text: None`, a schema-invalid
    completed row (ship-gate round-2 finding).

    Validates the fields the runtime COPIES onto the row against the
    claim_audit_result.schema.json item shape: non-empty string sub_claim_text
    (<=1000), sub_verdict in the enum, and evidence_pointer — if present — a
    string (<=1000) or null. Extra keys are not rejected here because the runtime
    copy keeps only these three; but the copied fields' TYPES must be valid or a
    wrong-typed evidence_pointer (e.g. a number) would reach a completed row and
    violate the schema (ship-gate round-3 finding).
    """
    if not isinstance(item, dict):
        return False
    text = item.get("sub_claim_text")
    if not isinstance(text, str) or not text.strip() or len(text) > 1000:
        return False
    sub_verdict = item.get("sub_verdict")
    if not isinstance(sub_verdict, str) or sub_verdict not in SUBCLAIM_VERDICTS:
        return False
    if "evidence_pointer" in item:
        ep = item["evidence_pointer"]
        if ep is not None and (not isinstance(ep, str) or len(ep) > 1000):
            return False
    return True


def is_emittable_partial_breakdown(breakdown: object) -> bool:
    """True iff `breakdown` is true-partial AND every item is schema-shaped (#213).

    The runtime validation gate before a PARTIAL is normalized onto a *completed*
    row: it must be a genuine partial (`is_true_partial_breakdown`) AND every item
    must carry a non-empty sub_claim_text + valid sub_verdict, so the copied row
    satisfies the item schema. A breakdown that is true-partial by mix but has a
    malformed item is a judge parse failure, NOT a completed row.
    """
    if not is_true_partial_breakdown(breakdown):
        return False
    return all(_is_schema_shaped_item(item) for item in breakdown)

# rule_version literals for v3.8.0 release. Future revisions bump the literal
# and require re-lint per spec §3.3 / §3.4 / §3.5.
UNCITED_RULE_VERSION = "D4-c-v1"
DRIFT_RULE_VERSION = "D4-a-v1"
# v3.8.2 / #118 — uncited_audit_failure rule_version literal (§3.6).
# Distinct prefix from D4-c-v1 (uncited_assertion D4-c detector) and
# D4-a-v1 (constraint_violation) so the lint can route by literal.
UAF_RULE_VERSION = "D4-c-v1-uaf-v1"

# #361 — judge-prompt version, a HUMAN-READABLE LABEL ONLY. The judge prompt
# text lives in academic-pipeline/agents/claim_ref_alignment_audit_agent.md
# (### Step 5 — Judge invocation) and is supplied to the pipeline via an injected
# judge_fn, so the pipeline cannot hash the prompt text itself. This literal is a
# friendly name for the current prompt revision (e.g. the #213 Step-0
# sub-claim-decomposition prompt); BUMP IT whenever the judge prompt changes so
# logs/diffs read clearly. It is NO LONGER the judge-cache-key source of truth —
# the cache key tracks JUDGE_PROMPT_SHA256 below (the prompt fingerprint), which
# the lint keeps in lockstep with the prompt text. Decoupling the two means a
# forgotten label bump can never leave stale cache entries valid.
JUDGE_PROMPT_VERSION = "step0-decomp-v3-claim-centrality"

# #361 backstop: SHA-256 of the canonical judge-prompt section (the text between
# the JUDGE-PROMPT-CANONICAL-START/END markers in
# academic-pipeline/agents/claim_ref_alignment_audit_agent.md, stripped).
# scripts/check_judge_prompt_version.py recomputes this hash and fails CI if it
# drifts — forcing a human to update this hash whenever the prompt text changes.
# This hash DOUBLES AS the judge-cache-key prompt component (the single source of
# truth for cache invalidation): claim_audit_pipeline.py defaults
# prompt_version to this value, so because the lint pins the hash to the prompt
# text, any prompt edit automatically changes the cache key and invalidates stale
# entries — no reliance on a separate human-readable label bump.
JUDGE_PROMPT_SHA256 = "82d44732ad2900a2a7703d7b25f5156ceae1ed5534b7e584e9ae992dd317efca"

# Constraint id parse rules (spec §3.2 + INV-17 canonical form).
RE_NC_CONSTRAINT = re.compile(r"^NC-C([0-9]{3,})-([0-9]+)$")
RE_MNC_CONSTRAINT = re.compile(r"^MNC-([0-9]+)$")
RE_CLAIM_ID = re.compile(r"^C-([0-9]{3,})$")

# Schema rejects this pattern, but for malformed-on-purpose fixtures the lint
# surfaces INV-17 explicitly before schema validation runs.
RE_NC_INNER_HYPHEN = re.compile(r"^NC-C-[0-9]+-[0-9]+$")

# ---------------------------------------------------------------------------
# D4-c uncited-assertion detector constants (spec §"Uncited-assertion
# detector (D4-c)" in claim_ref_alignment_audit_agent.md).
#
# Centralised here so pipeline runtime, lint, and detector share one source
# of truth — a spec bump touches one literal, not three.
# ---------------------------------------------------------------------------

# Condition 1: empirical-claim verbs (case-insensitive whole-word match).
# Spec list: showed, demonstrated, observed, proved, confirmed.
UNCITED_EMPIRICAL_VERBS: frozenset[str] = frozenset(
    {"showed", "demonstrated", "observed", "proved", "confirmed"}
)

# Condition 1: fuzzy English quantifier words (case-insensitive whole-word).
# Spec list: most, several, two-thirds. Kept literal; numerical / percent
# quantifiers are caught by RE_NUMERIC_QUANTIFIER below.
UNCITED_FUZZY_QUANTIFIERS: frozenset[str] = frozenset(
    {"most", "several", "two-thirds"}
)

# Condition 1: numerical quantifier regex. Spec line 250 lists three numeric
# classes — `numbers / percentages / explicit quantifiers (50%, 67 of 100)`.
# All three fire D4-c condition 1; the detector then applies a guard pass
# (RE_NUMERIC_QUANTIFIER_GUARD below) that rejects matches whose surrounding
# context proves them to be years, version triples, or section numbers
# instead of quantifiers. Splitting into match-broadly + guard-narrowly is
# easier to read and to test than stuffing every exclusion into a single
# regex's negative lookaheads. The detector concatenates the matched
# substring into trigger_tokens verbatim so the schema's minItems=1
# invariant holds.
RE_NUMERIC_QUANTIFIER = re.compile(
    # Order matters: longest-prefix-first so percent and "N of M" bind
    # before the bare-number branch swallows the leading digits.
    r"\b\d+(?:\.\d+)?%"                  # percent quantifier
    r"|\b\d+(?:\.\d+)?\s+of\s+\d+\b"     # "N of M" quantifier idiom
    r"|\b\d+(?:\.\d+)*\b"                # bare number, possibly dotted
                                          # (3+ segments routed to guard
                                          # as version/section)
)

# Condition 1 guard: rejects bare-number matches whose surrounding context
# identifies them as years, version triples, or section numbers — none of
# those are quantitative claims, and treating them as such produced
# false-positive LOW-WARN advisories before the guard landed (see codex
# R1 P1-3). Applied AFTER RE_NUMERIC_QUANTIFIER to the matched substring +
# its character offsets in the sentence; bare-number matches that satisfy
# any guard branch are dropped, percent and `N of M` matches always pass
# through.
#
# Guard branches:
#   1. Standalone 4-digit year in plausible academic range (1900-2099).
#   2. Version triple `X.Y.Z` (dotted form with 3+ segments — the broad
#      regex captures only the first two segments, so we re-scan).
#   3. Dotted section number `X.Y[.Z…]` (treated as section ref, not
#      quantifier). Distinguished from version by `section` / `§` /
#      `chapter` / `figure` / `table` cue word within a 24-char left
#      window, OR by `v` immediately preceding (version literal).
RE_BARE_NUMERIC_YEAR = re.compile(r"^(19|20)\d{2}$")
RE_DOTTED_TRIPLE_OR_MORE = re.compile(r"^\d+(?:\.\d+){2,}$")
RE_DOTTED_PAIR = re.compile(r"^\d+\.\d+$")
RE_SECTION_CUE = re.compile(
    r"(?:section|chapter|figure|table|fig\.|tbl\.|step|appendix|§)\s*$",
    re.IGNORECASE,
)
RE_VERSION_PREFIX = re.compile(r"v\s*$", re.IGNORECASE)
# Catches the case where Python's `\b` fails between a letter and a digit
# (both are \w characters) — e.g. `v3.7.3` has no \b between `v` and `3`,
# so RE_NUMERIC_QUANTIFIER starts matching from the SECOND segment (`7.3`)
# and the guard never sees the version-triple shape. This pattern detects
# a digit-then-dot prefix immediately attached to the left of the match.
# Requires exactly one digit-run + `.` ending the window — combined with
# the surrounding match (also dotted or bare number), this signals a
# multi-segment dotted form that should be treated as a version/section
# reference rather than a quantifier.
RE_NUMERIC_LEFT_ATTACHED = re.compile(r"\d+\.$")

# Condition 2: three-layer-citation ref-marker probe. Presence probe
# WITHIN the v3.7.3 ref-marker namespace — accepts any `<!--ref:...-->`
# shape where the slug payload begins with a non-whitespace character,
# rejects HTML comments that happen to start with `ref:` but use it as
# a label rather than a citation marker (e.g.
# `<!-- ref: $internal.notebook.cell -->`).
#
# Iteration history:
#   R0 `[^-]+`                                — rejected hyphenated slugs.
#   R1 `[A-Za-z][A-Za-z0-9_:-]* + 0-2 tokens` — rejected digit-leading
#                                                 slugs, plus-sign slugs,
#                                                 and 3+ status tokens.
#   R2 `[^>]*?`                                — too broad; matched
#                                                 `<!-- ref: $analysis -->`
#                                                 and similar code/internal
#                                                 ref comments (codex
#                                                 R3 P2-NEW-A).
#   R3 `[^\s>][^>]*?`                          — current. Slug must begin
#                                                 with a non-whitespace
#                                                 non-`>` character; the
#                                                 v3.7.3 strict validator
#                                                 in
#                                                 scripts/check_v3_7_3_three_layer_citation.py
#                                                 catches any remaining
#                                                 shape errors.
RE_REF_MARKER = re.compile(r"<!--\s*ref:[^\s>][^>]*?-->")

# Condition 3: definitional-phrase substrings (case-insensitive). Spec list:
# `refers to`, `is defined as`, `we define`, `for the purposes of`.
UNCITED_DEFINITION_PHRASES: tuple[str, ...] = (
    "refers to",
    "is defined as",
    "we define",
    "for the purposes of",
)
