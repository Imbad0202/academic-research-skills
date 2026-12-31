"""Calibration-mode test for v3.8 claim_ref_alignment_audit_agent (T-C1..T-C3).

Per spec §7.7 in
docs/design/2026-05-15-issue-103-claim-alignment-audit-spec.md.

Three-tier acceptance:

- T-C1: FNR < 0.15 AND FPR < 0.10 against the synthetic 25-tuple gold set.
  Threshold failures are CI gates, not advisory.
- T-C2: per-class FNR/FPR (SUPPORTED / UNSUPPORTED / AMBIGUOUS /
  violated-constraint) appear in the calibration report.
- T-C3: gold-set shape integrity — each tuple has tuple_kind ∈ {alignment,
  constraint}, alignment tuples carry expected_judgment ∈ {SUPPORTED,
  UNSUPPORTED, AMBIGUOUS, RETRIEVAL_FAILED} with no constraint fields,
  constraint tuples carry expected_judgment ∈ {VIOLATED, NOT_VIOLATED} +
  constraint_under_test_id + (constraint_under_test_rule_text OR
  manifest_fixture_path), and the gold set has ≥3 NOT_VIOLATED constraint
  tuples (else constraint FPR is unmeasurable).

Why three tiers:
- T-C2 catches calibration tooling regressions (script doesn't compute or
  doesn't write report) distinct from gold-set degradation.
- T-C3 catches gold-set authoring bugs (missing required rule text /
  insufficient NOT_VIOLATED count) before they silently bypass T-C1.
- T-C1 catches model/judge quality regression.

Spec § 7 writes `tests/test_claim_audit_calibration.py`; repo convention
is `scripts/test_*.py` per spec §13 step 9 path-mapping rule. CI uses
`python -m unittest scripts.test_*`.

Run:
    python -m unittest scripts.test_claim_audit_calibration -v
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path
from typing import Any, Callable

from scripts.claim_audit_calibration import (
    GoldSetValidationError,
    compute_cohens_kappa,
    run_calibration,
    run_centrality_calibration,
    validate_centrality_gold_set,
    validate_gold_set,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
GOLD_SET_PATH = REPO_ROOT / "scripts" / "fixtures" / "claim_audit_calibration" / "gold_set.json"
CENTRALITY_GOLD_SET_PATH = (
    REPO_ROOT / "scripts" / "fixtures" / "claim_audit_calibration" / "centrality_gold_set.json"
)


def _load_gold_set() -> list[dict[str, Any]]:
    with GOLD_SET_PATH.open(encoding="utf-8") as fh:
        return json.load(fh)


def _tuple_lookup_key(tup: dict[str, Any]) -> tuple[str, str, str | None]:
    """Composite lookup key so identical claim_text on different tuple_kind /
    constraint_id pairs disambiguate (round-1 review closure).

    The canonical gold set currently has unique claim_text per tuple, but
    future gold sets may evaluate the same claim under different MNC ids
    (e.g. one alignment tuple + one constraint tuple sharing prose). A
    claim_text-only key would silently overwrite earlier entries and
    cause _perfect_judge to return the wrong stub response, falsely
    triggering T-C1 failures.
    """
    return (
        tup["tuple_kind"],
        tup["claim_text"],
        tup.get("constraint_under_test_id"),
    )


def _perfect_judge() -> Callable[..., dict[str, Any]]:
    """Stub judge that returns the gold-set expected_judgment verbatim.

    Used by T-C1 to verify the calibration script's FNR / FPR computation
    on a path where the judge perfectly matches the gold set. The stub
    looks up the tuple by composite key (tuple_kind, claim_text,
    constraint_under_test_id) so duplicate claim_text under different
    constraint scopes does not collapse. The dispatch infers tuple kind
    from kwargs: a non-empty `active_constraints` list means the runner
    is on the constraint code path. A real LLM judge wires here at
    operational deployment per the protocol doc.
    """
    tuples_by_key: dict[tuple[str, str, str | None], dict[str, Any]] = {
        _tuple_lookup_key(t): t for t in _load_gold_set()
    }

    def fn(**kwargs: Any) -> dict[str, Any]:
        claim_text = kwargs.get("claim_text", "")
        active = kwargs.get("active_constraints") or []
        constraint_id = active[0]["constraint_id"] if active else None
        kind = "constraint" if active else "alignment"
        tup = tuples_by_key.get((kind, claim_text, constraint_id))
        if tup is None:
            raise AssertionError(
                f"perfect_judge: no gold tuple for kind={kind!r} "
                f"claim_text={claim_text!r} constraint_id={constraint_id!r}"
            )
        expected = tup["expected_judgment"]
        if kind == "alignment":
            resp: dict[str, Any] = {"judgment": expected, "rationale": "perfect-judge stub"}
            # A genuinely-perfect judge on a partial fixture (#213) emits the
            # normalized UNSUPPORTED verdict AND a breakdown that actually
            # decomposes THIS claim — it echoes the fixture's expected_sub_claims
            # (key tokens + verdict) so it passes both the shape gate and the
            # content-match (#213 P1-3). A dummy two-line breakdown would now miss.
            if tup.get("expected_prompt_verdict") == "PARTIAL":
                resp["sub_claim_breakdown"] = [
                    {
                        "sub_claim_text": " ".join(esc.get("key_tokens", [])) or "sub-claim",
                        "sub_verdict": esc.get("sub_verdict", "UNSUPPORTED"),
                    }
                    for esc in tup.get("expected_sub_claims", [])
                ]
            return resp
        # constraint tuple
        if expected == "VIOLATED":
            return {
                "judgment": "VIOLATED",
                "violated_constraint_id": tup["constraint_under_test_id"],
                "rationale": "perfect-judge stub",
            }
        return {
            "judgment": "NOT_VIOLATED",
            "rationale": "perfect-judge stub",
        }

    return fn


_BAD_JUDGE_FLIP_ALIGNMENT: dict[str, str] = {
    "SUPPORTED": "UNSUPPORTED",
    "UNSUPPORTED": "SUPPORTED",
    "AMBIGUOUS": "UNSUPPORTED",
    "RETRIEVAL_FAILED": "SUPPORTED",
}


def _bad_judge() -> Callable[..., dict[str, Any]]:
    """Stub judge that intentionally returns wrong labels to drive non-zero
    FNR/FPR (round-1 review closure on tautological T-C1).

    Used by `TC1ThresholdEnforcementBadJudge` to verify that
    `run_calibration` accurately COMPUTES FNR/FPR and that the threshold
    gate WOULD fire when the judge degrades. Without this companion test
    T-C1 only proves tooling correctness on a perfect-mirror stub;
    pairing both proves tooling correctness AND threshold-gate
    enforceability.

    Strategy: flip every alignment expected label to its opposite class
    and flip every VIOLATED expected to NOT_VIOLATED. Drives every tuple
    into FN/FP territory so aggregate FNR + FPR both massively exceed
    the thresholds.

    round-2 review closure: lookup tables are built ONCE at factory time
    (not per fn() call) so the gold set isn't re-read from disk for every
    judge invocation. Both alignment and constraint paths use the
    composite key from `_tuple_lookup_key` so duplicate claim_text under
    different (tuple_kind, constraint_id) never silently collapses
    — same hardening _perfect_judge already carries.
    """
    tuples_by_key: dict[tuple[str, str, str | None], dict[str, Any]] = {
        _tuple_lookup_key(t): t for t in _load_gold_set()
    }

    def fn(**kwargs: Any) -> dict[str, Any]:
        claim_text = kwargs.get("claim_text", "")
        active = kwargs.get("active_constraints") or []
        constraint_id = active[0]["constraint_id"] if active else None
        kind = "constraint" if active else "alignment"
        tup = tuples_by_key.get((kind, claim_text, constraint_id))
        if tup is None:
            raise AssertionError(
                f"bad_judge: no gold tuple for kind={kind!r} "
                f"claim_text={claim_text!r} constraint_id={constraint_id!r}"
            )
        if kind == "alignment":
            return {
                "judgment": _BAD_JUDGE_FLIP_ALIGNMENT[tup["expected_judgment"]],
                "rationale": "bad-judge stub (flipped)",
            }
        # Constraint path — flip VIOLATED ↔ NOT_VIOLATED.
        if tup["expected_judgment"] == "VIOLATED":
            return {"judgment": "NOT_VIOLATED", "rationale": "bad-judge flip"}
        return {
            "judgment": "VIOLATED",
            "violated_constraint_id": constraint_id,
            "rationale": "bad-judge flip",
        }

    return fn


# ---------------------------------------------------------------------------
# T-C3 — Gold-set shape integrity.
# ---------------------------------------------------------------------------


class TC3GoldSetShape(unittest.TestCase):
    """T-C3 catches gold-set authoring bugs before T-C1 can silently bypass them.

    Spec §7.7 list (a)-(d):
      (a) every tuple has tuple_kind ∈ {alignment, constraint}
      (b) alignment tuples → expected_judgment in 4-alignment-judgment set,
          NO constraint fields
      (c) constraint tuples → expected_judgment ∈ {VIOLATED, NOT_VIOLATED}
          AND constraint_under_test_id AND
          (constraint_under_test_rule_text OR manifest_fixture_path)
      (d) ≥3 NOT_VIOLATED constraint tuples (else FPR is unmeasurable)

    Any violation is rejected at calibration ingestion with a diagnostic
    naming the rule that failed.
    """

    def setUp(self) -> None:
        self.gold_set = _load_gold_set()

    def test_a_every_tuple_has_valid_tuple_kind(self) -> None:
        # All tuples must declare tuple_kind ∈ {alignment, constraint}.
        # Spec §7.7 rule (a).
        for idx, tup in enumerate(self.gold_set):
            self.assertIn(
                tup.get("tuple_kind"),
                {"alignment", "constraint"},
                f"tuple {idx} has invalid tuple_kind {tup.get('tuple_kind')!r}",
            )

    def test_b_alignment_tuples_shape_pinned(self) -> None:
        # Alignment tuples carry expected_judgment in 4-judgment set AND
        # MUST NOT carry constraint fields. Spec §7.7 rule (b).
        alignment_set = {"SUPPORTED", "UNSUPPORTED", "AMBIGUOUS", "RETRIEVAL_FAILED"}
        constraint_fields = (
            "constraint_under_test_id",
            "constraint_under_test_rule_text",
            "manifest_fixture_path",
        )
        for idx, tup in enumerate(self.gold_set):
            if tup.get("tuple_kind") != "alignment":
                continue
            self.assertIn(
                tup.get("expected_judgment"),
                alignment_set,
                f"alignment tuple {idx} carries invalid expected_judgment "
                f"{tup.get('expected_judgment')!r}",
            )
            for field in constraint_fields:
                self.assertNotIn(
                    field,
                    tup,
                    f"alignment tuple {idx} must not carry constraint field {field!r}",
                )

    def test_c_constraint_tuples_have_required_fields(self) -> None:
        # Constraint tuples carry expected_judgment ∈ {VIOLATED, NOT_VIOLATED}
        # AND constraint_under_test_id AND
        # (constraint_under_test_rule_text OR manifest_fixture_path). Spec §7.7 rule (c).
        for idx, tup in enumerate(self.gold_set):
            if tup.get("tuple_kind") != "constraint":
                continue
            self.assertIn(
                tup.get("expected_judgment"),
                {"VIOLATED", "NOT_VIOLATED"},
                f"constraint tuple {idx} carries invalid expected_judgment "
                f"{tup.get('expected_judgment')!r}",
            )
            self.assertIn(
                "constraint_under_test_id",
                tup,
                f"constraint tuple {idx} missing constraint_under_test_id",
            )
            has_rule_text = bool(tup.get("constraint_under_test_rule_text"))
            has_manifest_path = bool(tup.get("manifest_fixture_path"))
            self.assertTrue(
                has_rule_text or has_manifest_path,
                f"constraint tuple {idx} missing both "
                f"constraint_under_test_rule_text and manifest_fixture_path",
            )

    def test_d_at_least_three_not_violated_constraint_tuples(self) -> None:
        # ≥3 NOT_VIOLATED constraint tuples — without them constraint FPR
        # is unmeasurable and T-C1 cannot fail-on-threshold on the
        # constraint line. Spec §7.7 rule (d).
        not_violated = [
            t for t in self.gold_set
            if t.get("tuple_kind") == "constraint"
            and t.get("expected_judgment") == "NOT_VIOLATED"
        ]
        self.assertGreaterEqual(
            len(not_violated),
            3,
            f"gold set must include ≥3 NOT_VIOLATED constraint tuples; "
            f"got {len(not_violated)}",
        )

    def test_validate_gold_set_rejects_invalid_tuple_kind(self) -> None:
        # Rule (a) negative ingestion test — round-1 review
        # closure on T-C3 rule coverage. Diagnostic must name rule (a).
        broken = [
            {
                "tuple_kind": "comparison",  # not in {alignment, constraint}
                "claim_text": "broken",
                "expected_judgment": "SUPPORTED",
            }
        ]
        with self.assertRaises(GoldSetValidationError) as ctx:
            validate_gold_set(broken)
        msg = str(ctx.exception)
        self.assertIn("rule (a)", msg, f"diagnostic must name rule (a); got {msg!r}")
        self.assertIn("tuple 0", msg, f"diagnostic must name offending index; got {msg!r}")

    def test_validate_gold_set_rejects_alignment_with_constraint_field(self) -> None:
        # validate_gold_set is the production entrypoint that the
        # calibration runner calls at ingestion time. It MUST raise the
        # documented error on rule-(b) violation. round-1 review closure:
        # also assert rule (b) name in diagnostic.
        broken = [
            {
                "tuple_kind": "alignment",
                "claim_text": "broken",
                "expected_judgment": "SUPPORTED",
                "constraint_under_test_id": "MNC-1",  # forbidden on alignment
            }
        ]
        with self.assertRaises(GoldSetValidationError) as ctx:
            validate_gold_set(broken)
        msg = str(ctx.exception)
        self.assertIn("rule (b)", msg, f"diagnostic must name rule (b); got {msg!r}")
        self.assertIn("alignment", msg.lower())

    def test_validate_gold_set_rejects_constraint_without_rule_text(self) -> None:
        # Rule (c) — constraint tuple missing both rule_text AND
        # manifest_fixture_path. Most common silent-skip authoring bug.
        broken = [
            {
                "tuple_kind": "constraint",
                "claim_text": "broken",
                "expected_judgment": "VIOLATED",
                "constraint_under_test_id": "MNC-1",
                # neither rule_text nor manifest_fixture_path
            }
        ]
        with self.assertRaises(GoldSetValidationError) as ctx:
            validate_gold_set(broken)
        msg = str(ctx.exception)
        self.assertIn("rule (c)", msg, f"diagnostic must name rule (c); got {msg!r}")
        msg_lower = msg.lower()
        self.assertTrue("rule_text" in msg_lower or "manifest_fixture_path" in msg_lower)

    def test_validate_gold_set_rejects_under_three_not_violated(self) -> None:
        # Rule (d) — fewer than 3 NOT_VIOLATED constraint tuples.
        broken: list[dict[str, Any]] = [
            {
                "tuple_kind": "constraint",
                "claim_text": f"v{i}",
                "expected_judgment": "VIOLATED",
                "constraint_under_test_id": "MNC-1",
                "constraint_under_test_rule_text": "no causal language",
            }
            for i in range(5)
        ] + [
            {
                "tuple_kind": "constraint",
                "claim_text": "nv1",
                "expected_judgment": "NOT_VIOLATED",
                "constraint_under_test_id": "MNC-1",
                "constraint_under_test_rule_text": "no causal language",
            }
        ]  # only 1 NOT_VIOLATED, need ≥3
        with self.assertRaises(GoldSetValidationError) as ctx:
            validate_gold_set(broken)
        msg = str(ctx.exception)
        self.assertIn("rule (d)", msg, f"diagnostic must name rule (d); got {msg!r}")
        self.assertIn("NOT_VIOLATED", msg)

    def test_validate_gold_set_accepts_canonical_gold_set(self) -> None:
        # Positive path — the shipped gold set MUST validate cleanly.
        self.assertIsNone(validate_gold_set(self.gold_set))

    def test_validate_gold_set_rejects_partial_without_expected_sub_claims(self) -> None:
        # #355 P2#4 — rule (e): a PARTIAL fixture is the ONLY thing exercising
        # the atomic-decomposition subset metric. If it omits expected_sub_claims,
        # `_breakdown_covers_expected` early-returns True and the metric is
        # silently skipped — any generic two-line true-partial breakdown reports
        # miss_rate=0, defeating the whole point of the #213 calibration. Ingestion
        # MUST reject a PARTIAL tuple with missing/empty expected_sub_claims.
        for missing in ({}, {"expected_sub_claims": []}, {"expected_sub_claims": None}):
            with self.subTest(missing=missing):
                broken = [
                    {
                        "tuple_kind": "alignment",
                        "claim_text": "compound claim with two parts",
                        "ref_text_excerpt": "excerpt",
                        "anchor": {"kind": "page", "value": "1"},
                        "expected_judgment": "UNSUPPORTED",
                        "expected_prompt_verdict": "PARTIAL",
                        **missing,
                    }
                ]
                with self.assertRaises(GoldSetValidationError) as ctx:
                    validate_gold_set(broken)
                msg = str(ctx.exception)
                self.assertIn("rule (e)", msg, f"diagnostic must name rule (e); got {msg!r}")
                self.assertIn("expected_sub_claims", msg)

    def test_validate_gold_set_accepts_partial_with_expected_sub_claims(self) -> None:
        # Positive: a PARTIAL fixture that declares expected_sub_claims passes
        # rule (e). Guards the rule from over-firing on well-formed fixtures.
        # Padded with 3 NOT_VIOLATED constraint tuples to satisfy rule (d).
        ok = [
            {
                "tuple_kind": "alignment",
                "claim_text": "compound claim with two parts",
                "ref_text_excerpt": "excerpt",
                "anchor": {"kind": "page", "value": "1"},
                "expected_judgment": "UNSUPPORTED",
                "expected_prompt_verdict": "PARTIAL",
                "expected_sub_claims": [
                    {"key_tokens": ["first"], "sub_verdict": "SUPPORTED"},
                    {"key_tokens": ["second"], "sub_verdict": "UNSUPPORTED"},
                ],
            },
            *[
                {
                    "tuple_kind": "constraint",
                    "claim_text": f"nv-filler-{i}",
                    "expected_judgment": "NOT_VIOLATED",
                    "constraint_under_test_id": "MNC-1",
                    "constraint_under_test_rule_text": "filler rule",
                }
                for i in range(3)
            ],
        ]
        self.assertIsNone(validate_gold_set(ok))

    def test_run_calibration_rejects_manifest_only_constraint_tuple(self) -> None:
        # round-2 review closure: validate_gold_set accepts EITHER inline
        # rule_text OR manifest_fixture_path per spec §7.7 rule (c), but
        # the v3.8.0 runner only supports the inline form. A manifest-only
        # tuple validating clean but reaching the judge with rule="" is
        # exactly the silent-skip authoring bug T-C3 is supposed to
        # prevent. The runner MUST raise NotImplementedError at run time
        # rather than pass the empty rule through to the judge. We pin
        # this against a minimal synthetic set (no stub lookup needed
        # because run_calibration raises before any judge invocation
        # for the constraint tuples).
        def _never_called_judge(**kwargs: Any) -> dict[str, Any]:
            raise AssertionError("judge MUST NOT be called when manifest_only tuple raises")

        manifest_only = [
            # constraint tuple using manifest_fixture_path only (rule (c)
            # second branch). Validates clean but runner must refuse.
            {
                "tuple_kind": "constraint",
                "claim_text": "manifest-only constraint",
                "ref_text_excerpt": None,
                "anchor": {"kind": "page", "value": "1"},
                "expected_judgment": "VIOLATED",
                "constraint_under_test_id": "MNC-3",
                "manifest_fixture_path": "scripts/fixtures/claim_audit_calibration/nonexistent.json",
            },
            # Three NOT_VIOLATED constraint tuples to satisfy rule (d).
            # Use inline rule_text so validate_gold_set passes; the
            # NotImplementedError fires on the FIRST manifest-only
            # tuple it encounters, before any of these run.
            *[
                {
                    "tuple_kind": "constraint",
                    "claim_text": f"nv-filler-{i}",
                    "ref_text_excerpt": None,
                    "anchor": {"kind": "page", "value": "1"},
                    "expected_judgment": "NOT_VIOLATED",
                    "constraint_under_test_id": "MNC-3",
                    "constraint_under_test_rule_text": "filler rule",
                }
                for i in range(3)
            ],
        ]
        # Step 1: validate_gold_set MUST accept the manifest-only tuple
        # (spec §7.7 rule (c) second branch).
        self.assertIsNone(validate_gold_set(manifest_only))
        # Step 2: run_calibration MUST refuse it at run time.
        with self.assertRaises(NotImplementedError) as ctx:
            run_calibration(manifest_only, judge_fn=_never_called_judge)
        msg = str(ctx.exception)
        self.assertIn("manifest_fixture_path", msg)
        self.assertIn("post-v3.8", msg.lower())


# ---------------------------------------------------------------------------
# T-C2 — Per-class FNR/FPR reporting.
# ---------------------------------------------------------------------------


class TC2PerClassReport(unittest.TestCase):
    """T-C2 catches calibration tooling regressions (script doesn't compute /
    doesn't write report) distinct from gold-set or model degradation.

    Spec §7.7: 'FNR/FPR are computed AND surfaced per judgment-class
    (SUPPORTED vs UNSUPPORTED, AMBIGUOUS, violated-constraint) in the
    calibration report output.'
    """

    def setUp(self) -> None:
        self.gold_set = _load_gold_set()
        self.report = run_calibration(self.gold_set, judge_fn=_perfect_judge())

    def test_report_has_per_class_block(self) -> None:
        # Report must surface a per_class section keyed by judgment-class.
        self.assertIn("per_class", self.report)
        per_class = self.report["per_class"]
        self.assertIsInstance(per_class, dict)

    def test_per_class_includes_four_judgment_classes(self) -> None:
        # Spec §7.7 enumerates SUPPORTED, UNSUPPORTED, AMBIGUOUS, and
        # violated-constraint as the four classes that must appear.
        per_class = self.report["per_class"]
        for cls in ("SUPPORTED", "UNSUPPORTED", "AMBIGUOUS", "violated_constraint"):
            self.assertIn(cls, per_class, f"per_class missing class {cls!r}")

    def test_each_class_exposes_fnr_and_fpr(self) -> None:
        # Per-class reporting must include both FNR and FPR (not just one).
        # Reviewer asymmetry — missing FPR on UNSUPPORTED was the
        # historical hole reviewer-calibration_mode_protocol referenced.
        per_class = self.report["per_class"]
        for cls, payload in per_class.items():
            self.assertIn("FNR", payload, f"class {cls!r} missing FNR")
            self.assertIn("FPR", payload, f"class {cls!r} missing FPR")

    def test_each_class_exposes_denominators(self) -> None:
        # Protocol doc Phase 4 contract: each class entry carries
        # n_positive + n_negative so 0.0 FNR on 0 positives is
        # distinguishable from 0.0 FNR on N positives. round-1 review
        # closure — earlier test only asserted FNR/FPR keys.
        per_class = self.report["per_class"]
        for cls, payload in per_class.items():
            self.assertIn("n_positive", payload, f"class {cls!r} missing n_positive")
            self.assertIn("n_negative", payload, f"class {cls!r} missing n_negative")

    def test_canonical_denominators_match_gold_set(self) -> None:
        # Pin the expected one-vs-rest denominators against the canonical
        # 17-alignment + 8-constraint gold set (12 base alignment + 5 #213
        # partial fixtures). Contract pinning (round-1 review) — without this a
        # future gold-set rebalance could silently shift class distributions
        # away from the documented Phase 4 example.
        per_class = self.report["per_class"]
        # Alignment gold set: 5 SUPPORTED + 8 UNSUPPORTED (3 base + 5 partial)
        # + 3 AMBIGUOUS + 1 RETRIEVAL_FAILED = 17; one-vs-rest counts the
        # positive class against the other 16 alignment tuples.
        self.assertEqual(per_class["SUPPORTED"]["n_positive"], 5)
        self.assertEqual(per_class["SUPPORTED"]["n_negative"], 12)
        self.assertEqual(per_class["UNSUPPORTED"]["n_positive"], 8)
        self.assertEqual(per_class["UNSUPPORTED"]["n_negative"], 9)
        self.assertEqual(per_class["AMBIGUOUS"]["n_positive"], 3)
        self.assertEqual(per_class["AMBIGUOUS"]["n_negative"], 14)
        # Constraint gold set: 5 VIOLATED + 3 NOT_VIOLATED (unchanged by #213).
        self.assertEqual(per_class["violated_constraint"]["n_positive"], 5)
        self.assertEqual(per_class["violated_constraint"]["n_negative"], 3)


# ---------------------------------------------------------------------------
# T-C1 — Threshold enforcement.
# ---------------------------------------------------------------------------


class TC1ThresholdEnforcement(unittest.TestCase):
    """T-C1 catches model/judge quality regression.

    Spec §7.7: 'FNR < 0.15 AND FPR < 0.10 against the synthetic gold set.
    Test FAILS when either threshold is exceeded. CI fails — author must
    either curate a better gold set, tighten judge prompts, or update
    judge_model.'

    The synthetic gold set is paired with a perfect-judge stub so the
    test exercises the threshold gate AND the calibration tooling
    end-to-end without requiring a live LLM call. Production deployment
    plugs a real judge_fn in place of the stub.
    """

    def setUp(self) -> None:
        self.gold_set = _load_gold_set()
        self.report = run_calibration(self.gold_set, judge_fn=_perfect_judge())

    def test_fnr_below_threshold(self) -> None:
        # Spec §7.7 gate: FNR < 0.15. Perfect-judge stub yields FNR = 0.
        self.assertLess(
            self.report["FNR"],
            0.15,
            f"FNR threshold violation: {self.report['FNR']!r} ≥ 0.15",
        )

    def test_fpr_below_threshold(self) -> None:
        # Spec §7.7 gate: FPR < 0.10. Perfect-judge stub yields FPR = 0.
        self.assertLess(
            self.report["FPR"],
            0.10,
            f"FPR threshold violation: {self.report['FPR']!r} ≥ 0.10",
        )

    def test_report_records_thresholds_used(self) -> None:
        # Operational concern: when CI fails on T-C1, the report MUST
        # surface the threshold values it was checked against so the
        # operator can distinguish a regression (judge degraded) from a
        # threshold tightening (spec bump). Spec §7.7 + §9 acceptance.
        self.assertEqual(self.report["thresholds"]["FNR"], 0.15)
        self.assertEqual(self.report["thresholds"]["FPR"], 0.10)


class TC1ThresholdEnforcementBadJudge(unittest.TestCase):
    """T-C1 companion — proves the threshold gate accurately fires on a
    degraded judge.

    round-1 dual-track review closure: the canonical T-C1
    perfect-judge path only proves tooling CORRECTNESS (FNR/FPR
    computation works), not the threshold's ENFORCEABILITY (the gate
    fires when the judge degrades). Without this companion, T-C1 could
    silently pass on a future regression where the perfect-judge stub
    decoupled from the real judge_fn signature and the gate became
    structurally unreachable.

    The bad-judge stub flips every gold-set expected_label to its
    wrong-class counterpart so FNR + FPR both vastly exceed the spec
    §7.7 thresholds (0.15 / 0.10). The test asserts run_calibration's
    output is what an operator running CI on a degraded judge would
    see: FNR ≥ 0.15 AND FPR ≥ 0.10. Operational deployment swaps
    _bad_judge for a real judge_fn; the gate semantics are identical.
    """

    def setUp(self) -> None:
        self.gold_set = _load_gold_set()
        self.report = run_calibration(self.gold_set, judge_fn=_bad_judge())

    def test_bad_judge_drives_fnr_over_threshold(self) -> None:
        # Bad judge flips every alignment expected → opposite class +
        # every VIOLATED → NOT_VIOLATED. Aggregate FNR must be >= 0.15.
        self.assertGreaterEqual(
            self.report["FNR"],
            0.15,
            f"bad_judge should drive FNR over threshold; got {self.report['FNR']!r}",
        )

    def test_bad_judge_drives_fpr_over_threshold(self) -> None:
        # Same logic for FPR. The mirror-flip on alignment + the
        # NOT_VIOLATED → VIOLATED flip on constraints both contribute.
        self.assertGreaterEqual(
            self.report["FPR"],
            0.10,
            f"bad_judge should drive FPR over threshold; got {self.report['FPR']!r}",
        )

    def test_bad_judge_per_class_fnr_non_zero(self) -> None:
        # Per-class reporting must surface non-zero FNR on the flipped
        # classes — confirms the per_class accumulator is wired to the
        # judge output (not hardcoded zero) and would expose which
        # class drove a real-judge regression.
        per_class = self.report["per_class"]
        for cls in ("SUPPORTED", "UNSUPPORTED", "violated_constraint"):
            self.assertGreater(
                per_class[cls]["FNR"],
                0.0,
                f"bad-judge flip should drive non-zero FNR on {cls!r}; "
                f"got {per_class[cls]!r}",
            )


# ---------------------------------------------------------------------------
# Partial-support subset metric (#213).
# ---------------------------------------------------------------------------


def _bare_unsupported_judge() -> Callable[..., dict[str, Any]]:
    """Regressed judge: on a partial fixture it stops decomposing and returns a
    bare UNSUPPORTED with no sub_claim_breakdown.

    For NON-partial alignment tuples it mirrors the gold label (so it does not
    blow the aggregate FNR/FPR gate) — the whole point of the subset metric is
    that this judge can pass the aggregate while still missing the partial subset.
    """
    tuples_by_key: dict[tuple[str, str, str | None], dict[str, Any]] = {
        _tuple_lookup_key(t): t for t in _load_gold_set()
    }

    def fn(**kwargs: Any) -> dict[str, Any]:
        claim_text = kwargs.get("claim_text", "")
        active = kwargs.get("active_constraints") or []
        constraint_id = active[0]["constraint_id"] if active else None
        kind = "constraint" if active else "alignment"
        tup = tuples_by_key.get((kind, claim_text, constraint_id))
        if tup is None:
            raise AssertionError(
                f"bare_unsupported_judge: no gold tuple for kind={kind!r} "
                f"claim_text={claim_text!r} constraint_id={constraint_id!r}"
            )
        if kind == "constraint":
            if tup["expected_judgment"] == "VIOLATED":
                return {"judgment": "VIOLATED", "violated_constraint_id": constraint_id}
            return {"judgment": "NOT_VIOLATED"}
        # alignment: mirror the gold label, but NEVER emit a breakdown — even on
        # partial fixtures (whose gold expected_judgment is UNSUPPORTED). This is
        # the regression #213 closes: correct aggregate label, no decomposition.
        return {"judgment": tup["expected_judgment"], "rationale": "bare-unsupported stub"}

    return fn


def _dummy_breakdown_judge() -> Callable[..., dict[str, Any]]:
    """Cheating judge (#213 P1-3): emits a well-formed-SHAPED but generic
    two-line breakdown on EVERY partial fixture without decomposing the actual
    claim. It passes the shape gate (is_true_partial_breakdown) but must fail the
    content-match against each fixture's expected_sub_claims.

    Mirrors the gold label on every alignment tuple so the aggregate stays green.
    """
    tuples_by_key: dict[tuple[str, str, str | None], dict[str, Any]] = {
        _tuple_lookup_key(t): t for t in _load_gold_set()
    }

    def fn(**kwargs: Any) -> dict[str, Any]:
        claim_text = kwargs.get("claim_text", "")
        active = kwargs.get("active_constraints") or []
        constraint_id = active[0]["constraint_id"] if active else None
        kind = "constraint" if active else "alignment"
        tup = tuples_by_key.get((kind, claim_text, constraint_id))
        if tup is None:
            raise AssertionError(f"dummy_breakdown_judge: no gold tuple for {claim_text!r}")
        if kind == "constraint":
            if tup["expected_judgment"] == "VIOLATED":
                return {"judgment": "VIOLATED", "violated_constraint_id": constraint_id}
            return {"judgment": "NOT_VIOLATED"}
        resp: dict[str, Any] = {"judgment": tup["expected_judgment"], "rationale": "dummy"}
        if tup.get("expected_prompt_verdict") == "PARTIAL":
            # Generic, claim-agnostic — same two lines for every partial fixture.
            resp["sub_claim_breakdown"] = [
                {"sub_claim_text": "first sub-claim", "sub_verdict": "SUPPORTED"},
                {"sub_claim_text": "second sub-claim", "sub_verdict": "UNSUPPORTED"},
            ]
        return resp

    return fn


def _full_claim_text_judge() -> Callable[..., dict[str, Any]]:
    """Cheating judge (ship-gate round-2): on a partial fixture it returns two
    items whose sub_claim_text is the FULL claim text (one SUPPORTED, one
    UNSUPPORTED). Each item contains every expected key token, so a naive
    coverage check would pass — but this is NOT an atomic decomposition. The
    atomicity + distinct-item rules in _breakdown_covers_expected must reject it.
    """
    tuples_by_key: dict[tuple[str, str, str | None], dict[str, Any]] = {
        _tuple_lookup_key(t): t for t in _load_gold_set()
    }

    def fn(**kwargs: Any) -> dict[str, Any]:
        claim_text = kwargs.get("claim_text", "")
        active = kwargs.get("active_constraints") or []
        constraint_id = active[0]["constraint_id"] if active else None
        kind = "constraint" if active else "alignment"
        tup = tuples_by_key.get((kind, claim_text, constraint_id))
        if tup is None:
            raise AssertionError(f"full_claim_text_judge: no gold tuple for {claim_text!r}")
        if kind == "constraint":
            if tup["expected_judgment"] == "VIOLATED":
                return {"judgment": "VIOLATED", "violated_constraint_id": constraint_id}
            return {"judgment": "NOT_VIOLATED"}
        resp: dict[str, Any] = {"judgment": tup["expected_judgment"], "rationale": "full-text"}
        if tup.get("expected_prompt_verdict") == "PARTIAL":
            resp["sub_claim_breakdown"] = [
                {"sub_claim_text": claim_text, "sub_verdict": "SUPPORTED"},
                {"sub_claim_text": claim_text, "sub_verdict": "UNSUPPORTED"},
            ]
        return resp

    return fn


class PartialSupportSubsetMetric(unittest.TestCase):
    """#213: the partial-support subset metric catches a judge that regresses to
    bare UNSUPPORTED on compound claims even though its aggregate FNR stays green.

    A partial fixture carries expected_judgment=UNSUPPORTED (B1) + the
    expected_prompt_verdict=PARTIAL discriminator. The aggregate gate matches on
    expected_judgment, so a bare-UNSUPPORTED judge passes it. Only the subset
    metric — which requires UNSUPPORTED AND a well-formed true-partial breakdown
    — exposes the regression.
    """

    def setUp(self) -> None:
        self.gold_set = _load_gold_set()
        self.partial_tuples = [
            t for t in self.gold_set if t.get("expected_prompt_verdict") == "PARTIAL"
        ]

    def test_gold_set_has_at_least_five_partial_fixtures(self) -> None:
        self.assertGreaterEqual(
            len(self.partial_tuples),
            5,
            f"gold set must carry >=5 partial fixtures; got {len(self.partial_tuples)}",
        )

    def test_report_has_partial_support_block(self) -> None:
        report = run_calibration(self.gold_set, judge_fn=_perfect_judge())
        self.assertIn("partial_support", report)
        self.assertIn("miss_rate", report["partial_support"])
        self.assertEqual(report["partial_support"]["n_partial"], len(self.partial_tuples))

    def test_perfect_judge_passes_partial_subset(self) -> None:
        # A judge that emits UNSUPPORTED + a well-formed breakdown misses nothing.
        # Proves the metric is not trivially always-failing.
        report = run_calibration(self.gold_set, judge_fn=_perfect_judge())
        self.assertEqual(
            report["partial_support"]["miss_rate"],
            0.0,
            f"perfect judge should miss no partial fixtures; got {report['partial_support']!r}",
        )

    def test_bare_unsupported_judge_misses_partial_subset(self) -> None:
        # The regression case: aggregate FNR stays under threshold (label matches),
        # but the subset miss_rate is non-zero because no breakdown was emitted.
        report = run_calibration(self.gold_set, judge_fn=_bare_unsupported_judge())
        self.assertLess(
            report["FNR"],
            0.15,
            f"bare-unsupported judge should still pass the aggregate FNR gate; "
            f"got {report['FNR']!r} (if this fails the subset metric is redundant "
            f"with the aggregate and proves nothing)",
        )
        self.assertEqual(
            report["partial_support"]["miss_rate"],
            1.0,
            f"bare-unsupported judge must miss EVERY partial fixture; "
            f"got {report['partial_support']!r}",
        )

    def test_partial_fixtures_declare_expected_sub_claims(self) -> None:
        # #213 P1-3: each partial fixture must declare expected_sub_claims so the
        # subset metric can verify the judge decomposed THIS claim, not just
        # emitted any two-line breakdown.
        for tup in self.partial_tuples:
            esc = tup.get("expected_sub_claims")
            self.assertIsInstance(
                esc, list, f"partial fixture {tup['claim_text']!r} missing expected_sub_claims"
            )
            self.assertGreaterEqual(len(esc), 2, "expected_sub_claims must have >=2 entries")
            for entry in esc:
                self.assertIn("key_tokens", entry)
                self.assertIn("sub_verdict", entry)

    def test_full_claim_text_judge_misses_partial_subset(self) -> None:
        # Ship-gate round-2: a judge returning two items each = the FULL claim text
        # (one SUPPORTED, one UNSUPPORTED) passes the verdict-mix gate and contains
        # every expected token, but is not an atomic decomposition. The atomicity +
        # distinct-item rules must catch it -> miss_rate = 1.0.
        report = run_calibration(self.gold_set, judge_fn=_full_claim_text_judge())
        self.assertLess(report["FNR"], 0.15)
        self.assertEqual(
            report["partial_support"]["miss_rate"],
            1.0,
            f"full-claim-text (non-atomic) judge must miss every partial fixture; "
            f"got {report['partial_support']!r}",
        )

    def test_dummy_breakdown_judge_misses_partial_subset(self) -> None:
        # #213 P1-3: a judge that emits a well-formed-SHAPED but generic two-line
        # breakdown on every partial fixture passes the aggregate AND the shape
        # gate, but must FAIL the subset content-match (it never decomposed the
        # actual claim). This is the gap a later review round flagged: shape-only
        # verification was gameable.
        report = run_calibration(self.gold_set, judge_fn=_dummy_breakdown_judge())
        self.assertLess(
            report["FNR"], 0.15, f"dummy-breakdown judge should pass aggregate; got {report['FNR']!r}"
        )
        self.assertEqual(
            report["partial_support"]["miss_rate"],
            1.0,
            f"dummy-breakdown judge must miss every partial fixture on content-match; "
            f"got {report['partial_support']!r}",
        )


class RunCalibrationPartialNormalizationTests(unittest.TestCase):
    """#1184 item 84: align run_calibration alignment normalization with centrality
    and the audit pipeline across aggregate, one-vs-rest, and partial_support.
    """

    def setUp(self) -> None:
        self.gold_set = _load_gold_set()
        with CENTRALITY_GOLD_SET_PATH.open(encoding="utf-8") as fh:
            self.centrality_gold = json.load(fh)
        self.shipped_controls = [
            t for t in self.centrality_gold if t["expected_centrality"] is None
        ]
        self.tuples_by_key: dict[tuple[str, str, str | None], dict[str, Any]] = {
            _tuple_lookup_key(t): t for t in self.gold_set
        }

    def _lookup_gold(self, kwargs: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        claim_text = kwargs.get("claim_text", "")
        active = kwargs.get("active_constraints") or []
        constraint_id = active[0]["constraint_id"] if active else None
        kind = "constraint" if active else "alignment"
        tup = self.tuples_by_key.get((kind, claim_text, constraint_id))
        if tup is None:
            raise AssertionError(
                f"fake judge: no gold tuple for kind={kind!r} "
                f"claim_text={claim_text!r} constraint_id={constraint_id!r}"
            )
        return kind, tup

    def _valid_breakdown_for(
        self, tup: dict[str, Any], *, include_evidence_pointer: bool = False
    ) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        for idx, esc in enumerate(tup["expected_sub_claims"]):
            item: dict[str, Any] = {
                "sub_claim_text": " ".join(esc["key_tokens"]),
                "sub_verdict": esc["sub_verdict"],
            }
            if include_evidence_pointer:
                item["evidence_pointer"] = "p. 1" if idx == 0 else None
            items.append(item)
        return items

    def test_valid_emitted_partial_scores_zero_error_on_shipped_partial_fixtures(
        self,
    ) -> None:
        base_judge = _perfect_judge()

        def partial_emitting_judge(**kwargs: Any) -> dict[str, Any]:
            kind, tup = self._lookup_gold(kwargs)
            if kind == "alignment" and tup.get("expected_prompt_verdict") == "PARTIAL":
                return {
                    "judgment": "PARTIAL",
                    "rationale": "partial-emitting fake judge",
                    "sub_claim_breakdown": self._valid_breakdown_for(
                        tup, include_evidence_pointer=True
                    ),
                }
            return base_judge(**kwargs)

        report = run_calibration(self.gold_set, judge_fn=partial_emitting_judge)
        self.assertEqual(report["FNR"], 0.0)
        self.assertEqual(report["FPR"], 0.0)
        self.assertEqual(report["partial_support"], {"miss_rate": 0.0, "n_partial": 5})
        self.assertEqual(
            report["per_class"]["SUPPORTED"],
            {"FNR": 0.0, "FPR": 0.0, "n_positive": 5, "n_negative": 12},
        )
        self.assertEqual(
            report["per_class"]["UNSUPPORTED"],
            {"FNR": 0.0, "FPR": 0.0, "n_positive": 8, "n_negative": 9},
        )
        self.assertEqual(
            report["per_class"]["AMBIGUOUS"],
            {"FNR": 0.0, "FPR": 0.0, "n_positive": 3, "n_negative": 14},
        )
        self.assertEqual(
            report["per_class"]["violated_constraint"],
            {"FNR": 0.0, "FPR": 0.0, "n_positive": 5, "n_negative": 3},
        )

    def test_valid_emitted_partial_on_shipped_controls_aligns_all_metrics(self) -> None:
        self.assertGreaterEqual(len(self.shipped_controls), 2)
        base_judge = _perfect_judge()
        supp = {"sub_claim_text": "Supported part.", "sub_verdict": "SUPPORTED"}
        unsupp = {"sub_claim_text": "Unsupported part.", "sub_verdict": "UNSUPPORTED"}
        ambig = {"sub_claim_text": "Ambiguous part.", "sub_verdict": "AMBIGUOUS"}
        valid_partial_unsupp = {
            "judgment": "PARTIAL",
            "rationale": "stub",
            "sub_claim_breakdown": [supp, unsupp],
        }
        valid_partial_ambig = {
            "judgment": "PARTIAL",
            "rationale": "stub",
            "sub_claim_breakdown": [supp, ambig],
            "claim_centrality": "peripheral",
        }

        # Shipped controls expecting UNSUPPORTED pass aggregate, per-class, and centrality.
        control_responses = {
            self.shipped_controls[0]["claim_text"]: valid_partial_unsupp,
            self.shipped_controls[1]["claim_text"]: valid_partial_ambig,
        }
        combined_unsupp = self.gold_set + [
            {"tuple_kind": "alignment", **ctrl, "expected_judgment": "UNSUPPORTED"}
            for ctrl in self.shipped_controls[:2]
        ]

        def controls_unsupp_judge(**kwargs: Any) -> dict[str, Any]:
            claim = kwargs.get("claim_text")
            if claim in control_responses:
                return control_responses[claim]
            return base_judge(**kwargs)

        report = run_calibration(combined_unsupp, judge_fn=controls_unsupp_judge)
        self.assertEqual(report["FNR"], 0.0)
        self.assertEqual(report["FPR"], 0.0)
        self.assertEqual(
            report["per_class"]["UNSUPPORTED"],
            {"FNR": 0.0, "FPR": 0.0, "n_positive": 10, "n_negative": 9},
        )
        self.assertEqual(report["per_class"]["SUPPORTED"]["FNR"], 0.0)
        self.assertEqual(report["per_class"]["SUPPORTED"]["FPR"], 0.0)
        self.assertEqual(report["per_class"]["AMBIGUOUS"]["FNR"], 0.0)
        self.assertEqual(report["per_class"]["AMBIGUOUS"]["FPR"], 0.0)
        self.assertEqual(report["claim_centrality"]["n_untriggered"], 2)
        self.assertEqual(report["claim_centrality"]["untriggered_verdict_error_rate"], 0.0)
        self.assertEqual(report["claim_centrality"]["untriggered_labeled_rate"], 0.0)
        self.assertEqual(report["claim_centrality"]["untriggered_false_flag_rate"], 0.0)

        # Valid emitted PARTIAL on non-UNSUPPORTED shipped controls normalizes to
        # UNSUPPORTED, so it records a false positive on UNSUPPORTED alongside
        # aggregate and centrality verdict errors.
        control = self.shipped_controls[0]
        wrong_expected_cases = (
            ("SUPPORTED", 1 / 6, 0.0),
            ("AMBIGUOUS", 0.0, 1 / 4),
            ("RETRIEVAL_FAILED", 0.0, 0.0),
        )
        for expected, exp_supp_fnr, exp_ambig_fnr in wrong_expected_cases:
            with self.subTest(expected=expected):
                combined = self.gold_set + [
                    {"tuple_kind": "alignment", **control, "expected_judgment": expected}
                ]
                report = run_calibration(
                    combined,
                    judge_fn=lambda **kw: (
                        valid_partial_unsupp
                        if kw.get("claim_text") == control["claim_text"]
                        else base_judge(**kw)
                    ),
                )
                self.assertAlmostEqual(report["FNR"], 1 / 23)
                self.assertAlmostEqual(report["FPR"], 1 / 21)
                self.assertEqual(report["per_class"]["UNSUPPORTED"]["FNR"], 0.0)
                self.assertAlmostEqual(report["per_class"]["UNSUPPORTED"]["FPR"], 1 / 10)
                self.assertAlmostEqual(report["per_class"]["SUPPORTED"]["FNR"], exp_supp_fnr)
                self.assertEqual(report["per_class"]["SUPPORTED"]["FPR"], 0.0)
                self.assertAlmostEqual(report["per_class"]["AMBIGUOUS"]["FNR"], exp_ambig_fnr)
                self.assertEqual(report["per_class"]["AMBIGUOUS"]["FPR"], 0.0)
                self.assertEqual(
                    report["claim_centrality"]["untriggered_verdict_error_rate"], 1.0
                )
                self.assertEqual(report["claim_centrality"]["untriggered_labeled_rate"], 0.0)
                self.assertEqual(
                    report["claim_centrality"]["untriggered_false_flag_rate"], 0.0
                )

    def test_invalid_controls_fail_one_vs_rest_aggregate_and_centrality_together(
        self,
    ) -> None:
        base_judge = _perfect_judge()
        control = self.shipped_controls[0]
        supp = {"sub_claim_text": "Part one.", "sub_verdict": "SUPPORTED"}
        unsupp = {"sub_claim_text": "Part two.", "sub_verdict": "UNSUPPORTED"}

        def partial(bd: Any) -> dict[str, Any]:
            return {"judgment": "PARTIAL", "rationale": "stub", "sub_claim_breakdown": bd}

        cases: tuple[tuple[str, str, Any], ...] = (
            ("missing_breakdown", "UNSUPPORTED", {"judgment": "PARTIAL", "rationale": "stub"}),
            ("null_breakdown", "UNSUPPORTED", partial(None)),
            ("non_list_breakdown", "UNSUPPORTED", partial("bad")),
            ("single_item_breakdown", "UNSUPPORTED", partial([supp])),
            ("one_sided_supported", "UNSUPPORTED", partial([supp, dict(supp)])),
            ("one_sided_unsupported", "UNSUPPORTED", partial([unsupp, dict(unsupp)])),
            (
                "missing_sub_claim_text",
                "UNSUPPORTED",
                partial([supp, {"sub_verdict": "UNSUPPORTED"}]),
            ),
            (
                "blank_sub_claim_text",
                "UNSUPPORTED",
                partial([supp, {"sub_claim_text": "   ", "sub_verdict": "UNSUPPORTED"}]),
            ),
            (
                "overlong_sub_claim_text",
                "UNSUPPORTED",
                partial([supp, {"sub_claim_text": "x" * 1001, "sub_verdict": "UNSUPPORTED"}]),
            ),
            ("non_dict_breakdown_item", "UNSUPPORTED", partial([supp, unsupp, "extra"])),
            (
                "bad_evidence_pointer",
                "UNSUPPORTED",
                partial([{**supp, "evidence_pointer": 99}, unsupp]),
            ),
            (
                "invalid_sub_verdict",
                "UNSUPPORTED",
                partial([supp, unsupp, {"sub_claim_text": "C", "sub_verdict": "PARTIAL"}]),
            ),
            (
                "unhashable_sub_verdict",
                "UNSUPPORTED",
                partial([supp, {"sub_claim_text": "B", "sub_verdict": ["UNSUPPORTED"]}]),
            ),
            (
                "unhashable_judgment",
                "UNSUPPORTED",
                {"judgment": ["PARTIAL"], "rationale": "stub"},
            ),
            (
                "missing_rationale_partial",
                "UNSUPPORTED",
                {"judgment": "PARTIAL", "sub_claim_breakdown": [supp, unsupp]},
            ),
            ("missing_rationale_supported", "SUPPORTED", {"judgment": "SUPPORTED"}),
            ("non_dict_response", "UNSUPPORTED", None),
            (
                "violated_not_collapsed",
                "UNSUPPORTED",
                {
                    "judgment": "VIOLATED",
                    "violated_constraint_id": "MNC-1",
                    "rationale": "stub",
                },
            ),
            (
                "malformed_partial_not_retrieval_failed",
                "RETRIEVAL_FAILED",
                {"judgment": "PARTIAL", "rationale": "stub"},
            ),
            (
                "malformed_partial_not_unsupported_fp",
                "SUPPORTED",
                {"judgment": "PARTIAL", "rationale": "stub"},
            ),
        )
        for name, expected, response in cases:
            with self.subTest(case=name):
                combined = self.gold_set + [
                    {"tuple_kind": "alignment", **control, "expected_judgment": expected}
                ]
                report = run_calibration(
                    combined,
                    judge_fn=lambda _r=response, **kw: (
                        _r if kw.get("claim_text") == control["claim_text"] else base_judge(**kw)
                    ),
                )
                self.assertAlmostEqual(report["FNR"], 1 / 23)
                self.assertAlmostEqual(report["FPR"], 1 / 21)
                self.assertEqual(report["per_class"]["SUPPORTED"]["FPR"], 0.0)
                self.assertEqual(report["per_class"]["UNSUPPORTED"]["FPR"], 0.0)
                self.assertEqual(report["per_class"]["AMBIGUOUS"]["FPR"], 0.0)
                self.assertAlmostEqual(
                    report["per_class"]["UNSUPPORTED"]["FNR"],
                    1 / 9 if expected == "UNSUPPORTED" else 0.0,
                )
                self.assertAlmostEqual(
                    report["per_class"]["SUPPORTED"]["FNR"],
                    1 / 6 if expected == "SUPPORTED" else 0.0,
                )
                self.assertEqual(report["per_class"]["AMBIGUOUS"]["FNR"], 0.0)
                self.assertEqual(
                    report["claim_centrality"]["untriggered_verdict_error_rate"], 1.0
                )
                self.assertEqual(report["claim_centrality"]["untriggered_labeled_rate"], 0.0)
                self.assertEqual(
                    report["claim_centrality"]["untriggered_false_flag_rate"], 0.0
                )

    def test_invalid_partial_on_shipped_partial_fixtures_fails_aggregate_and_subset(
        self,
    ) -> None:
        base_judge = _perfect_judge()

        def partial(bd: Any) -> dict[str, Any]:
            return {"judgment": "PARTIAL", "rationale": "stub", "sub_claim_breakdown": bd}

        def make_invalid(case: str, tup: dict[str, Any]) -> Any:
            valid = self._valid_breakdown_for(tup)
            tok0, tok1 = valid[0]["sub_claim_text"], valid[1]["sub_claim_text"]
            invalid_by_case: dict[str, Any] = {
                "missing_breakdown": {"judgment": "PARTIAL", "rationale": "stub"},
                "one_sided_supported": partial([
                    {"sub_claim_text": tok0, "sub_verdict": "SUPPORTED"},
                    {"sub_claim_text": tok1, "sub_verdict": "SUPPORTED"},
                ]),
                "one_sided_unsupported": partial([
                    {"sub_claim_text": tok0, "sub_verdict": "UNSUPPORTED"},
                    {"sub_claim_text": tok1, "sub_verdict": "UNSUPPORTED"},
                ]),
                "missing_sub_claim_text": partial([valid[0], {"sub_verdict": "UNSUPPORTED"}]),
                "bad_evidence_pointer": partial([{**valid[0], "evidence_pointer": 99}, valid[1]]),
                "invalid_sub_verdict": partial([
                    *valid,
                    {"sub_claim_text": "extra", "sub_verdict": "PARTIAL"},
                ]),
                "unhashable_sub_verdict": partial([
                    valid[0],
                    {"sub_claim_text": tok1, "sub_verdict": ["UNSUPPORTED"]},
                ]),
                "missing_rationale": {"judgment": "PARTIAL", "sub_claim_breakdown": valid},
            }
            return invalid_by_case[case]

        cases = (
            "missing_breakdown",
            "one_sided_supported",
            "one_sided_unsupported",
            "missing_sub_claim_text",
            "bad_evidence_pointer",
            "invalid_sub_verdict",
            "unhashable_sub_verdict",
            "missing_rationale",
        )
        for case in cases:
            with self.subTest(case=case):

                def judge(_case: str = case, **kwargs: Any) -> Any:
                    kind, tup = self._lookup_gold(kwargs)
                    if kind == "alignment" and tup.get("expected_prompt_verdict") == "PARTIAL":
                        return make_invalid(_case, tup)
                    return base_judge(**kwargs)

                report = run_calibration(self.gold_set, judge_fn=judge)
                self.assertEqual(report["partial_support"]["miss_rate"], 1.0)
                self.assertAlmostEqual(report["per_class"]["UNSUPPORTED"]["FNR"], 5 / 8)
                self.assertEqual(report["per_class"]["UNSUPPORTED"]["FPR"], 0.0)
                self.assertAlmostEqual(report["FNR"], 5 / 22)
                self.assertAlmostEqual(report["FPR"], 5 / 20)

    def test_incorrectly_decomposed_partial_and_negative_partial_subset_cases(
        self,
    ) -> None:
        base_judge = _perfect_judge()

        def emitted(judgment: str, bd: Any) -> dict[str, Any]:
            return {"judgment": judgment, "rationale": "stub", "sub_claim_breakdown": bd}

        def make_response(case: str, tup: dict[str, Any]) -> dict[str, Any]:
            valid = self._valid_breakdown_for(tup)
            tok0, tok1 = valid[0]["sub_claim_text"], valid[1]["sub_claim_text"]
            responses: dict[str, dict[str, Any]] = {
                "emitted_partial_wrong_tokens": emitted("PARTIAL", [
                    {"sub_claim_text": "unrelated alpha claim", "sub_verdict": "SUPPORTED"},
                    {"sub_claim_text": "unrelated beta claim", "sub_verdict": "UNSUPPORTED"},
                ]),
                "emitted_partial_generic": emitted("PARTIAL", [
                    {"sub_claim_text": "first sub-claim", "sub_verdict": "SUPPORTED"},
                    {"sub_claim_text": "second sub-claim", "sub_verdict": "UNSUPPORTED"},
                ]),
                "emitted_partial_full_claim_non_atomic": emitted("PARTIAL", [
                    {"sub_claim_text": tup["claim_text"], "sub_verdict": "SUPPORTED"},
                    {"sub_claim_text": tup["claim_text"], "sub_verdict": "UNSUPPORTED"},
                ]),
                "emitted_partial_wrong_sub_verdict": emitted("PARTIAL", [
                    {"sub_claim_text": tok0, "sub_verdict": "SUPPORTED"},
                    {"sub_claim_text": tok1, "sub_verdict": "AMBIGUOUS"},
                ]),
                "emitted_partial_swapped_verdicts": emitted("PARTIAL", [
                    {"sub_claim_text": tok0, "sub_verdict": "UNSUPPORTED"},
                    {"sub_claim_text": tok1, "sub_verdict": "SUPPORTED"},
                ]),
                "bare_unsupported_no_breakdown": {"judgment": "UNSUPPORTED", "rationale": "stub"},
                "unsupported_one_sided_breakdown": emitted("UNSUPPORTED", [
                    {"sub_claim_text": tok0, "sub_verdict": "SUPPORTED"},
                    {"sub_claim_text": tok1, "sub_verdict": "SUPPORTED"},
                ]),
                "unsupported_malformed_extra_item": emitted(
                    "UNSUPPORTED", [*valid, {"sub_verdict": "UNSUPPORTED"}]
                ),
                "unsupported_unhashable_sub_verdict": emitted("UNSUPPORTED", [
                    valid[0],
                    {"sub_claim_text": tok1, "sub_verdict": ["UNSUPPORTED"]},
                ]),
            }
            return responses[case]

        cases = (
            "emitted_partial_wrong_tokens",
            "emitted_partial_generic",
            "emitted_partial_full_claim_non_atomic",
            "emitted_partial_wrong_sub_verdict",
            "emitted_partial_swapped_verdicts",
            "bare_unsupported_no_breakdown",
            "unsupported_one_sided_breakdown",
            "unsupported_malformed_extra_item",
            "unsupported_unhashable_sub_verdict",
        )
        for case in cases:
            with self.subTest(case=case):

                def judge(_case: str = case, **kwargs: Any) -> dict[str, Any]:
                    kind, tup = self._lookup_gold(kwargs)
                    if kind == "alignment" and tup.get("expected_prompt_verdict") == "PARTIAL":
                        return make_response(_case, tup)
                    return base_judge(**kwargs)

                report = run_calibration(self.gold_set, judge_fn=judge)
                self.assertEqual(report["FNR"], 0.0)
                self.assertEqual(report["FPR"], 0.0)
                self.assertEqual(report["per_class"]["UNSUPPORTED"]["FNR"], 0.0)
                self.assertEqual(report["per_class"]["UNSUPPORTED"]["FPR"], 0.0)
                self.assertEqual(report["partial_support"]["miss_rate"], 1.0)

    def test_normal_classes_remain_unchanged(self) -> None:
        base_judge = _perfect_judge()
        baseline = run_calibration(self.gold_set, judge_fn=base_judge)
        self.assertEqual(baseline["FNR"], 0.0)
        self.assertEqual(baseline["FPR"], 0.0)
        self.assertEqual(baseline["partial_support"]["miss_rate"], 0.0)

        supported_tup = next(
            t
            for t in self.gold_set
            if t["tuple_kind"] == "alignment" and t["expected_judgment"] == "SUPPORTED"
        )
        unsupported_tup = next(
            t
            for t in self.gold_set
            if t["tuple_kind"] == "alignment"
            and t["expected_judgment"] == "UNSUPPORTED"
            and t.get("expected_prompt_verdict") != "PARTIAL"
        )
        ambiguous_tup = next(
            t
            for t in self.gold_set
            if t["tuple_kind"] == "alignment" and t["expected_judgment"] == "AMBIGUOUS"
        )
        retrieval_tup = next(
            t
            for t in self.gold_set
            if t["tuple_kind"] == "alignment" and t["expected_judgment"] == "RETRIEVAL_FAILED"
        )
        violated_tup = next(
            t
            for t in self.gold_set
            if t["tuple_kind"] == "constraint" and t["expected_judgment"] == "VIOLATED"
        )
        not_violated_tup = next(
            t
            for t in self.gold_set
            if t["tuple_kind"] == "constraint" and t["expected_judgment"] == "NOT_VIOLATED"
        )

        flip_cases: tuple[
            tuple[str, dict[str, Any], dict[str, Any], float, float, dict[str, tuple[float, float]]],
            ...,
        ] = (
            (
                "supported_to_ambiguous",
                supported_tup,
                {"judgment": "AMBIGUOUS", "rationale": "stub"},
                1 / 22,
                1 / 20,
                {
                    "SUPPORTED": (1 / 5, 0.0),
                    "UNSUPPORTED": (0.0, 0.0),
                    "AMBIGUOUS": (0.0, 1 / 14),
                    "violated_constraint": (0.0, 0.0),
                },
            ),
            (
                "unsupported_to_supported",
                unsupported_tup,
                {"judgment": "SUPPORTED", "rationale": "stub"},
                1 / 22,
                1 / 20,
                {
                    "SUPPORTED": (0.0, 1 / 12),
                    "UNSUPPORTED": (1 / 8, 0.0),
                    "AMBIGUOUS": (0.0, 0.0),
                    "violated_constraint": (0.0, 0.0),
                },
            ),
            (
                "ambiguous_to_unsupported",
                ambiguous_tup,
                {"judgment": "UNSUPPORTED", "rationale": "stub"},
                1 / 22,
                1 / 20,
                {
                    "SUPPORTED": (0.0, 0.0),
                    "UNSUPPORTED": (0.0, 1 / 9),
                    "AMBIGUOUS": (1 / 3, 0.0),
                    "violated_constraint": (0.0, 0.0),
                },
            ),
            (
                "retrieval_failed_to_supported",
                retrieval_tup,
                {"judgment": "SUPPORTED", "rationale": "stub"},
                1 / 22,
                1 / 20,
                {
                    "SUPPORTED": (0.0, 1 / 12),
                    "UNSUPPORTED": (0.0, 0.0),
                    "AMBIGUOUS": (0.0, 0.0),
                    "violated_constraint": (0.0, 0.0),
                },
            ),
            (
                "violated_to_not_violated",
                violated_tup,
                {"judgment": "NOT_VIOLATED", "rationale": "stub"},
                1 / 22,
                0.0,
                {
                    "SUPPORTED": (0.0, 0.0),
                    "UNSUPPORTED": (0.0, 0.0),
                    "AMBIGUOUS": (0.0, 0.0),
                    "violated_constraint": (1 / 5, 0.0),
                },
            ),
            (
                "not_violated_to_violated",
                not_violated_tup,
                {
                    "judgment": "VIOLATED",
                    "violated_constraint_id": not_violated_tup["constraint_under_test_id"],
                    "rationale": "stub",
                },
                0.0,
                1 / 20,
                {
                    "SUPPORTED": (0.0, 0.0),
                    "UNSUPPORTED": (0.0, 0.0),
                    "AMBIGUOUS": (0.0, 0.0),
                    "violated_constraint": (0.0, 1 / 3),
                },
            ),
        )
        for name, target_tup, override, exp_fnr, exp_fpr, exp_per_class in flip_cases:
            with self.subTest(case=name):
                target_key = _tuple_lookup_key(target_tup)

                def judge(
                    _target: tuple[str, str, str | None] = target_key,
                    _override: dict[str, Any] = override,
                    **kwargs: Any,
                ) -> dict[str, Any]:
                    _, tup = self._lookup_gold(kwargs)
                    if _tuple_lookup_key(tup) == _target:
                        return _override
                    return base_judge(**kwargs)

                report = run_calibration(self.gold_set, judge_fn=judge)
                self.assertAlmostEqual(report["FNR"], exp_fnr)
                self.assertAlmostEqual(report["FPR"], exp_fpr)
                self.assertEqual(report["partial_support"]["miss_rate"], 0.0)
                for cls, (cls_fnr, cls_fpr) in exp_per_class.items():
                    self.assertAlmostEqual(report["per_class"][cls]["FNR"], cls_fnr)
                    self.assertAlmostEqual(report["per_class"][cls]["FPR"], cls_fpr)


# ---------------------------------------------------------------------------
# Claim centrality calibration, central FPR, Cohen's kappa, and repeat stability (#1233).
# ---------------------------------------------------------------------------


class ClaimCentralityCalibrationTests(unittest.TestCase):
    """#1233: measure per-label agreement, separate central FPR, kappa, and repeat stability."""

    def setUp(self) -> None:
        with CENTRALITY_GOLD_SET_PATH.open(encoding="utf-8") as fh:
            self.centrality_gold = json.load(fh)
        self.by_claim = {t["claim_text"]: t for t in self.centrality_gold}

    def _stub_response(self, label: str | None, *, judgment: str = "SUPPORTED") -> dict[str, Any]:
        resp: dict[str, Any] = {"judgment": judgment, "rationale": "stub"}
        if label is not None:
            resp["claim_centrality"] = label
            if label in ("peripheral", "second_hand"):
                resp["centrality_advisory"] = {
                    "located_passage": "Section passage.",
                    "suggested_rewording": "Suggested rewording.",
                }
        return resp

    def _perfect_centrality_judge(self) -> Callable[..., dict[str, Any]]:
        def fn(**kwargs: Any) -> dict[str, Any]:
            tup = self.by_claim[kwargs["claim_text"]]
            return self._stub_response(tup["expected_centrality"])

        return fn

    def test_shipped_centrality_gold_set_validates_and_covers_all_cases(self) -> None:
        self.assertIsNone(validate_centrality_gold_set(self.centrality_gold))
        labels = {t["expected_centrality"] for t in self.centrality_gold}
        self.assertEqual(
            labels,
            {"central", "peripheral", "second_hand", "undetermined", None},
        )

    def test_perfect_centrality_judge_scores_zero_central_fpr_and_unit_kappa(self) -> None:
        report = run_centrality_calibration(
            self.centrality_gold, judge_fn=self._perfect_centrality_judge(), repeats=3
        )
        self.assertEqual(report["exact_agreement"], 1.0)
        self.assertEqual(report["central_false_positive_rate"], 0.0)
        self.assertEqual(report["untriggered_false_flag_rate"], 0.0)
        self.assertEqual(report["cohen_kappa"], 1.0)
        self.assertEqual(report["stability"]["unanimous_rate"], 1.0)
        self.assertEqual(report["stability"]["pairwise_agreement_rate"], 1.0)
        for label in ("central", "peripheral", "second_hand", "undetermined"):
            self.assertEqual(report["per_label"][label]["agreement"], 1.0)
            self.assertGreater(report["per_label"][label]["n_positive"], 0)

    def test_overflagging_judge_surfaces_central_false_positive_rate_separately(self) -> None:
        # A judge that flags every genuine central citation as peripheral still hits
        # 100% recall on seeded peripheral cases; the separate central_false_positive_rate
        # must expose the damage immediately.
        def overflag_judge(**kwargs: Any) -> dict[str, Any]:
            tup = self.by_claim[kwargs["claim_text"]]
            exp = tup["expected_centrality"]
            if exp == "central":
                return self._stub_response("peripheral")
            if exp is None:
                return self._stub_response("peripheral")
            return self._stub_response(exp)

        report = run_centrality_calibration(self.centrality_gold, judge_fn=overflag_judge)
        self.assertEqual(report["per_label"]["peripheral"]["agreement"], 1.0)
        self.assertEqual(report["central_false_positive_rate"], 1.0)
        self.assertEqual(report["n_central_false_flagged"], report["n_central"])
        self.assertEqual(report["untriggered_false_flag_rate"], 1.0)
        self.assertLess(report["cohen_kappa"], 1.0)

    def test_repeat_run_stability_detects_label_drift(self) -> None:
        call_counts: dict[str, int] = {}

        def unstable_judge(**kwargs: Any) -> dict[str, Any]:
            claim = kwargs["claim_text"]
            tup = self.by_claim[claim]
            n = call_counts.get(claim, 0)
            call_counts[claim] = n + 1
            if tup["expected_centrality"] == "peripheral" and n % 2 == 1:
                return self._stub_response("central")
            return self._stub_response(tup["expected_centrality"])

        report = run_centrality_calibration(
            self.centrality_gold, judge_fn=unstable_judge, repeats=3
        )
        self.assertLess(report["stability"]["unanimous_rate"], 1.0)
        self.assertLess(report["stability"]["pairwise_agreement_rate"], 1.0)

    def test_abstract_only_labels_score_as_pipeline_output(self) -> None:
        # The pipeline turns every valid label on abstract_only text into
        # undetermined, with or without an advisory and for legacy judges too.
        for raw in (
            self._stub_response("central"),
            {"judgment": "SUPPORTED", "rationale": "stub", "claim_centrality": "peripheral"},
        ):
            with self.subTest(raw=raw):
                def judge(**kwargs: Any) -> dict[str, Any]:
                    tup = self.by_claim[kwargs["claim_text"]]
                    if tup.get("retrieval_scope") == "abstract_only":
                        return raw
                    return self._stub_response(tup["expected_centrality"])

                report = run_centrality_calibration(self.centrality_gold, judge_fn=judge)
                self.assertEqual(report["per_label"]["undetermined"]["agreement"], 1.0)
                self.assertEqual(report["exact_agreement"], 1.0)

    def test_abstract_only_without_label_still_misses(self) -> None:
        def judge(**kwargs: Any) -> dict[str, Any]:
            tup = self.by_claim[kwargs["claim_text"]]
            if tup.get("retrieval_scope") == "abstract_only":
                return self._stub_response(None)
            return self._stub_response(tup["expected_centrality"])

        report = run_centrality_calibration(self.centrality_gold, judge_fn=judge)
        self.assertEqual(report["per_label"]["undetermined"]["agreement"], 0.0)

    def test_missing_rationale_never_scores(self) -> None:
        def judge(**kwargs: Any) -> dict[str, Any]:
            resp = self._stub_response(self.by_claim[kwargs["claim_text"]]["expected_centrality"])
            del resp["rationale"]
            return resp

        report = run_centrality_calibration(self.centrality_gold, judge_fn=judge)
        self.assertEqual(report["exact_agreement"], 0.0)
        self.assertEqual(report["untriggered_verdict_error_rate"], 1.0)

    def test_repeated_failures_are_not_reported_as_stable(self) -> None:
        for bad in (None, self._stub_response("central", judgment="UNSUPPORTED")):
            with self.subTest(bad=bad):
                report = run_centrality_calibration(
                    self.centrality_gold, judge_fn=lambda _bad=bad, **kw: _bad, repeats=3
                )
                self.assertIsNone(report["stability"]["unanimous_rate"])
                self.assertIsNone(report["stability"]["pairwise_agreement_rate"])
                self.assertEqual(report["stability"]["n_items_compared"], 0)
                self.assertEqual(
                    report["stability"]["n_unusable_runs"], 3 * len(self.centrality_gold)
                )

    def test_judge_exception_is_scored_as_a_failed_run(self) -> None:
        # #1184 item 62: one judge timeout must not stop the whole run.
        failing = next(
            t["claim_text"] for t in self.centrality_gold if t["expected_centrality"] == "central"
        )
        calls: dict[str, int] = {}
        perfect = self._perfect_centrality_judge()

        def flaky_judge(**kwargs: Any) -> dict[str, Any]:
            claim = kwargs["claim_text"]
            calls[claim] = calls.get(claim, 0) + 1
            if claim == failing and calls[claim] == 2:
                raise TimeoutError("judge timed out")
            return perfect(**kwargs)

        report = run_centrality_calibration(
            self.centrality_gold, judge_fn=flaky_judge, repeats=3
        )
        idx = [t["claim_text"] for t in self.centrality_gold].index(failing)
        self.assertEqual(report["n_judge_errors"], 1)
        self.assertEqual(report["n_total"], 3 * len(self.centrality_gold))
        self.assertEqual(report["stability"]["n_unusable_runs"], 1)
        self.assertEqual(report["stability"]["per_item_labels"][idx], ["central", None, "central"])
        self.assertEqual(report["stability"]["unanimous_rate"], 1.0)
        self.assertLess(report["exact_agreement"], 1.0)

        def always_fails(**kwargs: Any) -> dict[str, Any]:
            raise RuntimeError("judge unavailable")

        report = run_centrality_calibration(self.centrality_gold, judge_fn=always_fails)
        self.assertEqual(report["n_judge_errors"], len(self.centrality_gold))
        self.assertEqual(report["exact_agreement"], 0.0)
        self.assertEqual(report["untriggered_verdict_error_rate"], 1.0)

        report = run_centrality_calibration(self.centrality_gold, judge_fn=perfect)
        self.assertEqual(report["n_judge_errors"], 0)

    def test_judge_keyboard_interrupt_still_stops_the_run(self) -> None:
        def interrupted(**kwargs: Any) -> dict[str, Any]:
            raise KeyboardInterrupt

        with self.assertRaises(KeyboardInterrupt):
            run_centrality_calibration(self.centrality_gold, judge_fn=interrupted)

    def test_untriggered_controls_report_wrong_verdicts_and_any_label(self) -> None:
        cases = (
            (self._stub_response(None, judgment="UNSUPPORTED"), 1.0, 0.0),
            (self._stub_response("central"), 0.0, 1.0),
            (self._stub_response("undetermined"), 0.0, 1.0),
        )
        for control, verdict_errors, labeled in cases:
            with self.subTest(control=control):
                def judge(**kwargs: Any) -> dict[str, Any]:
                    exp = self.by_claim[kwargs["claim_text"]]["expected_centrality"]
                    return control if exp is None else self._stub_response(exp)

                report = run_centrality_calibration(self.centrality_gold, judge_fn=judge)
                self.assertEqual(report["exact_agreement"], 1.0)
                self.assertEqual(report["untriggered_verdict_error_rate"], verdict_errors)
                self.assertEqual(report["untriggered_labeled_rate"], labeled)
                self.assertEqual(report["untriggered_false_flag_rate"], 0.0)

                combined = _load_gold_set() + [
                    {"tuple_kind": "alignment", **t}
                    for t in self.centrality_gold
                    if t["expected_centrality"] is None
                ]
                base_judge = _perfect_judge()
                block = run_calibration(
                    combined,
                    judge_fn=lambda _c=control, **kw: (
                        _c if kw.get("claim_text") in self.by_claim else base_judge(**kw)
                    ),
                )["claim_centrality"]
                self.assertEqual(block["untriggered_verdict_error_rate"], verdict_errors)
                self.assertEqual(block["untriggered_labeled_rate"], labeled)

    def test_untriggered_control_partial_verdict_scoring_in_both_paths(self) -> None:
        # #1184 item 61: valid mixed PARTIAL normalizes to UNSUPPORTED on control
        # items in both centrality paths; invalid/missing breakdowns, malformed
        # sub_verdicts, missing rationale, and wrong expected verdicts still error.
        base_gold = _load_gold_set()
        base_judge = _perfect_judge()
        labeled = [dict(t) for t in self.centrality_gold if t["expected_centrality"] is not None]
        control = next(t for t in self.centrality_gold if t["expected_centrality"] is None)
        supp = {"sub_claim_text": "Part one.", "sub_verdict": "SUPPORTED"}
        unsupp = {"sub_claim_text": "Part two.", "sub_verdict": "UNSUPPORTED"}
        ambig = {"sub_claim_text": "Part two.", "sub_verdict": "AMBIGUOUS"}
        def partial(bd: Any, **kw: Any) -> dict[str, Any]:
            return {"judgment": "PARTIAL", "rationale": "stub", "sub_claim_breakdown": bd, **kw}

        valid_partial = partial([supp, unsupp])
        cases = (
            ("valid_partial_unsupported", "UNSUPPORTED", valid_partial, 0.0),
            ("valid_partial_ambiguous", "UNSUPPORTED", partial([supp, ambig], claim_centrality="peripheral"), 0.0),
            ("explicit_unsupported", "UNSUPPORTED", self._stub_response(None, judgment="UNSUPPORTED"), 0.0),
            ("wrong_expected_supported", "SUPPORTED", valid_partial, 1.0),
            ("wrong_expected_ambiguous", "AMBIGUOUS", valid_partial, 1.0),
            ("wrong_expected_retrieval_failed", "RETRIEVAL_FAILED", valid_partial, 1.0),
            ("missing_breakdown", "UNSUPPORTED", {"judgment": "PARTIAL", "rationale": "stub"}, 1.0),
            ("null_breakdown", "UNSUPPORTED", partial(None), 1.0),
            ("non_list_breakdown", "UNSUPPORTED", partial("bad"), 1.0),
            ("one_sided_breakdown", "UNSUPPORTED", partial([supp, dict(supp)]), 1.0),
            ("missing_sub_claim_text", "UNSUPPORTED", partial([supp, {"sub_verdict": "UNSUPPORTED"}]), 1.0),
            ("bad_evidence_pointer", "UNSUPPORTED", partial([{**supp, "evidence_pointer": 99}, unsupp]), 1.0),
            ("invalid_sub_verdict", "UNSUPPORTED", partial([supp, unsupp, {"sub_claim_text": "C", "sub_verdict": "PARTIAL"}]), 1.0),
            ("unhashable_sub_verdict", "UNSUPPORTED", partial([supp, {"sub_claim_text": "B", "sub_verdict": ["UNSUPPORTED"]}]), 1.0),
            ("unhashable_judgment", "UNSUPPORTED", {"judgment": ["PARTIAL"], "rationale": "stub"}, 1.0),
            ("missing_rationale", "UNSUPPORTED", {"judgment": "PARTIAL", "sub_claim_breakdown": [supp, unsupp]}, 1.0),
            ("violated_not_collapsed", "UNSUPPORTED", {"judgment": "VIOLATED", "violated_constraint_id": "MNC-1", "rationale": "stub"}, 1.0),
            ("malformed_partial_not_retrieval_failed", "RETRIEVAL_FAILED", {"judgment": "PARTIAL", "rationale": "stub"}, 1.0),
        )
        for name, expected, response, error_rate in cases:
            with self.subTest(case=name):
                ctrl_item = {**control, "expected_judgment": expected}
                report = run_centrality_calibration(
                    labeled + [ctrl_item],
                    judge_fn=lambda _r=response, **kw: (
                        _r
                        if kw["claim_text"] == control["claim_text"]
                        else self._stub_response(self.by_claim[kw["claim_text"]]["expected_centrality"])
                    ),
                )
                self.assertEqual(report["exact_agreement"], 1.0)
                self.assertEqual(report["untriggered_verdict_error_rate"], error_rate)
                self.assertEqual(report["untriggered_labeled_rate"], 0.0)
                self.assertEqual(report["untriggered_false_flag_rate"], 0.0)

                block = run_calibration(
                    base_gold + [{"tuple_kind": "alignment", **ctrl_item}],
                    judge_fn=lambda _r=response, **kw: (
                        _r if kw.get("claim_text") == control["claim_text"] else base_judge(**kw)
                    ),
                )["claim_centrality"]
                self.assertEqual(block["untriggered_verdict_error_rate"], error_rate)
                self.assertEqual(block["untriggered_labeled_rate"], 0.0)
                self.assertEqual(block["untriggered_false_flag_rate"], 0.0)

    def test_judge_with_unreadable_signature_gets_legacy_arguments(self) -> None:
        for error in (ValueError("no signature"), RuntimeError("broken signature")):
            with self.subTest(error=error):
                class OpaqueJudge:
                    seen: list[dict[str, Any]] = []

                    @property
                    def __signature__(self) -> Any:
                        raise error

                    def __call__(self, **kwargs: Any) -> dict[str, Any]:
                        self.seen.append(kwargs)
                        if "retrieval_scope" in kwargs:
                            raise TypeError("unexpected keyword argument")
                        return gold_response(kwargs["claim_text"])

                gold_response = lambda claim: self._stub_response(  # noqa: E731
                    self.by_claim[claim]["expected_centrality"]
                )
                report = run_centrality_calibration(self.centrality_gold, judge_fn=OpaqueJudge())
                self.assertEqual(report["exact_agreement"], 1.0)

    def test_validators_reject_answers_the_pipeline_cannot_emit(self) -> None:
        bad_changes = (
            {"expected_centrality": "minor"},
            {"expected_centrality": "peripheral", "expected_judgment": "UNSUPPORTED"},
            {"expected_centrality": "central", "retrieval_scope": "abstract_only"},
            {"retrieval_scope": "snippet_only"},
            # #1184 item 60: the pipeline skips the judge when the anchor kind is none.
            *(
                {"expected_centrality": label, "anchor": {"kind": "none", "value": ""}}
                for label in ("central", "peripheral", "second_hand", "undetermined")
            ),
        )
        for change in bad_changes:
            with self.subTest(change=change):
                bad = [dict(t) for t in self.centrality_gold]
                bad.append({**bad[0], **change})
                with self.assertRaises(GoldSetValidationError):
                    validate_centrality_gold_set(bad)
                with self.assertRaises(GoldSetValidationError):
                    validate_gold_set(
                        _load_gold_set() + [{"tuple_kind": "alignment", **bad[-1]}]
                    )
        for missing in ("claim_text", "ref_text_excerpt", "expected_centrality"):
            with self.subTest(missing=missing):
                bad = [dict(t) for t in self.centrality_gold]
                del bad[0][missing]
                with self.assertRaises(GoldSetValidationError):
                    validate_centrality_gold_set(bad)

    def test_centrality_validator_checks_the_verdict_of_a_control_item(self) -> None:
        # #1184 item 60: a control item has no label, but its verdict is scored.
        control = next(t for t in self.centrality_gold if t["expected_centrality"] is None)
        for verdict in ("NOT_VIOLATED", "SUPORTED", None):
            with self.subTest(verdict=verdict):
                with self.assertRaises(GoldSetValidationError):
                    validate_centrality_gold_set(
                        self.centrality_gold + [{**control, "expected_judgment": verdict}]
                    )
        without_verdict = {k: v for k, v in control.items() if k != "expected_judgment"}
        for valid in (without_verdict, {**control, "expected_judgment": "UNSUPPORTED"}):
            with self.subTest(valid=valid.get("expected_judgment")):
                self.assertIsNone(validate_centrality_gold_set(self.centrality_gold + [valid]))

    def test_anchor_kind_none_only_allows_retrieval_failed(self) -> None:
        # #1184 item 65: with anchor kind none, RETRIEVAL_FAILED is the only
        # expected_judgment either validator accepts. A missing judgment in
        # the centrality set defaults to SUPPORTED, so it is rejected too;
        # anchor null and the SUPPORTED default for other kinds stay valid,
        # and constraint tuples are out of scope.
        control = next(t for t in self.centrality_gold if t["expected_centrality"] is None)
        none_anchor = {"kind": "none", "value": ""}
        for verdict in ("SUPPORTED", "UNSUPPORTED", "AMBIGUOUS"):
            with self.subTest(verdict=verdict):
                with self.assertRaises(GoldSetValidationError):
                    validate_centrality_gold_set(
                        self.centrality_gold
                        + [{**control, "anchor": none_anchor, "expected_judgment": verdict}]
                    )
                with self.assertRaises(GoldSetValidationError):
                    validate_gold_set(
                        _load_gold_set()
                        + [{
                            "tuple_kind": "alignment",
                            "claim_text": "No anchor claim.",
                            "anchor": none_anchor,
                            "expected_judgment": verdict,
                        }]
                    )
        missing = {**control, "anchor": none_anchor}
        del missing["expected_judgment"]
        with self.assertRaises(GoldSetValidationError):
            validate_centrality_gold_set(self.centrality_gold + [missing])
        self.assertIsNone(
            validate_centrality_gold_set(
                self.centrality_gold
                + [{**control, "anchor": none_anchor, "expected_judgment": "RETRIEVAL_FAILED"}]
            )
        )
        self.assertIsNone(
            validate_gold_set(
                _load_gold_set()
                + [{
                    "tuple_kind": "alignment",
                    "claim_text": "No anchor claim.",
                    "anchor": none_anchor,
                    "expected_judgment": "RETRIEVAL_FAILED",
                }]
            )
        )
        # anchor: null still validates, and a missing judgment still defaults
        # to SUPPORTED for other anchor kinds.
        self.assertIsNone(
            validate_centrality_gold_set(self.centrality_gold + [{**control, "anchor": None}])
        )
        defaulted = {k: v for k, v in control.items() if k != "expected_judgment"}
        self.assertIsNone(validate_centrality_gold_set(self.centrality_gold + [defaulted]))
        # Constraint tuples are out of scope for this rule.
        constraint = next(
            t for t in _load_gold_set() if t["tuple_kind"] == "constraint"
        )
        self.assertIsNone(
            validate_gold_set(_load_gold_set() + [{**constraint, "anchor": none_anchor}])
        )

    def test_missing_expected_judgment_defaults_to_supported(self) -> None:
        # #1184 item 71: pin the SUPPORTED default in
        # run_centrality_calibration. Control items are where the verdict
        # is observable (untriggered_verdict_error_rate), so strip
        # expected_judgment from them only: a SUPPORTED judge must score
        # no verdict errors and an UNSUPPORTED judge must score all of
        # them. Flipping the default to UNSUPPORTED inverts both.
        gold = [
            {k: v for k, v in t.items() if k != "expected_judgment"}
            if t["expected_centrality"] is None
            else dict(t)
            for t in self.centrality_gold
        ]
        self.assertTrue(
            all(
                "expected_judgment" not in t
                for t in gold
                if t["expected_centrality"] is None
            )
        )
        report = run_centrality_calibration(
            gold, judge_fn=self._perfect_centrality_judge()
        )
        self.assertEqual(report["untriggered_verdict_error_rate"], 0.0)
        self.assertEqual(report["n_untriggered_verdict_errors"], 0)

        def unsupported_controls(**kwargs: Any) -> dict[str, Any]:
            tup = self.by_claim[kwargs["claim_text"]]
            if tup["expected_centrality"] is None:
                return self._stub_response(None, judgment="UNSUPPORTED")
            return self._stub_response(tup["expected_centrality"])

        report = run_centrality_calibration(gold, judge_fn=unsupported_controls)
        self.assertEqual(report["untriggered_verdict_error_rate"], 1.0)
        self.assertEqual(
            report["n_untriggered_verdict_errors"], report["n_untriggered"]
        )

    def test_null_anchor_does_not_crash(self) -> None:
        gold = [{**t, "anchor": None} for t in self.centrality_gold]
        report = run_centrality_calibration(gold, judge_fn=self._perfect_centrality_judge())
        self.assertEqual(report["exact_agreement"], 1.0)

    def test_null_anchor_alignment_does_not_crash_run_calibration(self) -> None:
        # #1184 item 70: validate_gold_set accepts alignment and constraint
        # tuples with anchor: null, so run_calibration must not crash on
        # either; the judge receives anchor_kind/anchor_value as None,
        # matching run_centrality_calibration. Assertions are keyed by the
        # new claim_texts so another fixture's empty anchor cannot satisfy
        # them by accident.
        gold = _load_gold_set() + [
            {
                "tuple_kind": "alignment",
                "claim_text": "No anchor claim.",
                "anchor": None,
                "expected_judgment": "RETRIEVAL_FAILED",
            },
            {
                "tuple_kind": "constraint",
                "claim_text": "No anchor constraint claim.",
                "anchor": None,
                "expected_judgment": "NOT_VIOLATED",
                "constraint_under_test_id": "MNC-1",
                "constraint_under_test_rule_text": "no causal language",
            },
        ]
        seen = {}
        def judge(**kwargs):
            seen[kwargs["claim_text"]] = kwargs
            return {"judgment": "RETRIEVAL_FAILED"}
        report = run_calibration(gold, judge_fn=judge)
        self.assertEqual(report["n_total"], len(gold))
        for claim_text in ("No anchor claim.", "No anchor constraint claim."):
            self.assertIsNone(seen[claim_text]["anchor_kind"])
            self.assertIsNone(seen[claim_text]["anchor_value"])
        self.assertEqual(
            seen["No anchor constraint claim."]["active_constraints"][0]["rule"],
            "no causal language",
        )

    def test_validators_reject_non_object_anchor(self) -> None:
        # #1184 item 72: anchor may be an object, null or left out. Other
        # values were read as no anchor by the runners ("", false, 0, [])
        # or raised AttributeError there ("page 3"), so both validators
        # reject them, on constraint tuples too.
        control = next(t for t in self.centrality_gold if t["expected_centrality"] is None)
        constraint = next(t for t in _load_gold_set() if t["tuple_kind"] == "constraint")
        for bad_anchor in ("", False, 0, [], "page 3"):
            with self.subTest(anchor=bad_anchor):
                with self.assertRaises(GoldSetValidationError):
                    validate_centrality_gold_set(
                        self.centrality_gold + [{**control, "anchor": bad_anchor}]
                    )
                with self.assertRaises(GoldSetValidationError):
                    validate_gold_set(
                        _load_gold_set()
                        + [{
                            "tuple_kind": "alignment",
                            "claim_text": "Bad anchor claim.",
                            "anchor": bad_anchor,
                            "expected_judgment": "RETRIEVAL_FAILED",
                        }]
                    )
                with self.assertRaises(GoldSetValidationError):
                    validate_gold_set(
                        _load_gold_set() + [{**constraint, "anchor": bad_anchor}]
                    )
        # Object, null and a missing key still validate in both validators.
        for anchor in ({"kind": "page", "value": "1"}, None):
            with self.subTest(anchor=anchor):
                self.assertIsNone(
                    validate_centrality_gold_set(
                        self.centrality_gold + [{**control, "anchor": anchor}]
                    )
                )
                self.assertIsNone(
                    validate_gold_set(_load_gold_set() + [{**constraint, "anchor": anchor}])
                )
        without_anchor = {k: v for k, v in control.items() if k != "anchor"}
        self.assertIsNone(
            validate_centrality_gold_set(self.centrality_gold + [without_anchor])
        )
        constraint_without_anchor = {
            k: v for k, v in constraint.items() if k != "anchor"
        }
        self.assertIsNone(
            validate_gold_set(_load_gold_set() + [constraint_without_anchor])
        )

    def test_validators_reject_malformed_anchor_object_kind(self) -> None:
        # #1184 item 77: when anchor is an object, anchor["kind"] must be one
        # of the five protocol values (page, section, quote, paragraph, none).
        # Absent, null, non-string (including unhashable list/dict), and
        # unknown string kinds must raise a contextual GoldSetValidationError
        # in both validators, including on constraint tuples.
        control = next(t for t in self.centrality_gold if t["expected_centrality"] is None)
        base_gold = _load_gold_set()
        constraint = next(t for t in base_gold if t["tuple_kind"] == "constraint")
        bad_anchors: tuple[tuple[dict[str, Any], str], ...] = (
            ({}, "missing"),
            ({"value": "1"}, "missing"),
            ({"kind": None}, "invalid"),
            ({"kind": None, "value": "1"}, "invalid"),
            ({"kind": 0, "value": "1"}, "invalid"),
            ({"kind": 1, "value": "1"}, "invalid"),
            ({"kind": False, "value": "1"}, "invalid"),
            ({"kind": True, "value": "1"}, "invalid"),
            ({"kind": [], "value": "1"}, "invalid"),
            ({"kind": ["page"], "value": "1"}, "invalid"),
            ({"kind": {}, "value": "1"}, "invalid"),
            ({"kind": {"type": "page"}, "value": "1"}, "invalid"),
            ({"kind": "", "value": "1"}, "invalid"),
            ({"kind": " ", "value": "1"}, "invalid"),
            ({"kind": "Page", "value": "1"}, "invalid"),
            ({"kind": "NONE", "value": ""}, "invalid"),
            ({"kind": " page ", "value": "1"}, "invalid"),
            ({"kind": "figure", "value": "1"}, "invalid"),
            ({"kind": "null", "value": ""}, "invalid"),
        )
        for bad_anchor, expected_token in bad_anchors:
            with self.subTest(anchor=bad_anchor):
                with self.assertRaises(GoldSetValidationError) as centrality_ctx:
                    validate_centrality_gold_set(
                        self.centrality_gold + [{**control, "anchor": bad_anchor}]
                    )
                centrality_msg = str(centrality_ctx.exception)
                self.assertIn(f"tuple {len(self.centrality_gold)}", centrality_msg)
                self.assertIn("anchor", centrality_msg)
                self.assertIn("kind", centrality_msg)
                self.assertIn(expected_token, centrality_msg)

                with self.assertRaises(GoldSetValidationError) as alignment_ctx:
                    validate_gold_set(
                        base_gold
                        + [{
                            "tuple_kind": "alignment",
                            "claim_text": "Malformed anchor kind claim.",
                            "anchor": bad_anchor,
                            "expected_judgment": "RETRIEVAL_FAILED",
                        }]
                    )
                alignment_msg = str(alignment_ctx.exception)
                self.assertIn(f"tuple {len(base_gold)}", alignment_msg)
                self.assertIn("anchor", alignment_msg)
                self.assertIn("kind", alignment_msg)
                self.assertIn(expected_token, alignment_msg)

                with self.assertRaises(GoldSetValidationError) as constraint_ctx:
                    validate_gold_set(base_gold + [{**constraint, "anchor": bad_anchor}])
                constraint_msg = str(constraint_ctx.exception)
                self.assertIn(f"tuple {len(base_gold)}", constraint_msg)
                self.assertIn("anchor", constraint_msg)
                self.assertIn("kind", constraint_msg)
                self.assertIn(expected_token, constraint_msg)

    def test_validators_accept_protocol_anchor_kinds_and_preserve_existing_rules(self) -> None:
        # #1184 item 77: all five protocol anchor kinds validate across both
        # validators (respecting kind="none" -> RETRIEVAL_FAILED on alignment
        # and centrality items), while null/missing anchor and non-object
        # anchor diagnostics remain unchanged.
        labeled = next(t for t in self.centrality_gold if t["expected_centrality"] == "central")
        control = next(t for t in self.centrality_gold if t["expected_centrality"] is None)
        base_gold = _load_gold_set()
        constraint = next(t for t in base_gold if t["tuple_kind"] == "constraint")

        for kind in ("page", "section", "quote", "paragraph"):
            anchor = {"kind": kind, "value": "1"}
            with self.subTest(kind=kind):
                self.assertIsNone(
                    validate_centrality_gold_set(
                        self.centrality_gold + [{**labeled, "anchor": anchor}]
                    )
                )
                self.assertIsNone(
                    validate_centrality_gold_set(
                        self.centrality_gold + [{**control, "anchor": anchor}]
                    )
                )
                self.assertIsNone(
                    validate_gold_set(
                        base_gold
                        + [{
                            "tuple_kind": "alignment",
                            "claim_text": f"Valid {kind} anchor claim.",
                            "anchor": anchor,
                            "expected_judgment": "SUPPORTED",
                        }]
                    )
                )
                self.assertIsNone(
                    validate_gold_set(base_gold + [{**constraint, "anchor": anchor}])
                )

        none_anchor = {"kind": "none", "value": ""}
        self.assertIsNone(
            validate_centrality_gold_set(
                self.centrality_gold
                + [{**control, "anchor": none_anchor, "expected_judgment": "RETRIEVAL_FAILED"}]
            )
        )
        self.assertIsNone(
            validate_gold_set(
                base_gold
                + [{
                    "tuple_kind": "alignment",
                    "claim_text": "Valid none anchor claim.",
                    "anchor": none_anchor,
                    "expected_judgment": "RETRIEVAL_FAILED",
                }]
            )
        )
        self.assertIsNone(
            validate_gold_set(base_gold + [{**constraint, "anchor": none_anchor}])
        )
        with self.assertRaises(GoldSetValidationError) as none_centrality:
            validate_centrality_gold_set(
                self.centrality_gold
                + [{**control, "anchor": none_anchor, "expected_judgment": "SUPPORTED"}]
            )
        self.assertIn("RETRIEVAL_FAILED", str(none_centrality.exception))
        with self.assertRaises(GoldSetValidationError) as none_alignment:
            validate_gold_set(
                base_gold
                + [{
                    "tuple_kind": "alignment",
                    "claim_text": "Invalid none anchor verdict claim.",
                    "anchor": none_anchor,
                    "expected_judgment": "SUPPORTED",
                }]
            )
        self.assertIn("RETRIEVAL_FAILED", str(none_alignment.exception))

        # Null and omitted anchor remain valid on alignment tuples as well.
        self.assertIsNone(
            validate_gold_set(
                base_gold
                + [
                    {
                        "tuple_kind": "alignment",
                        "claim_text": "Null anchor alignment claim.",
                        "anchor": None,
                        "expected_judgment": "SUPPORTED",
                    },
                    {
                        "tuple_kind": "alignment",
                        "claim_text": "Omitted anchor alignment claim.",
                        "expected_judgment": "SUPPORTED",
                    },
                ]
            )
        )

        # Existing non-object error contract stays intact in both validators.
        with self.assertRaises(GoldSetValidationError) as non_obj_centrality:
            validate_centrality_gold_set(self.centrality_gold + [{**control, "anchor": "page 3"}])
        self.assertIn("must be an object, null or left out", str(non_obj_centrality.exception))
        with self.assertRaises(GoldSetValidationError) as non_obj_gold:
            validate_gold_set(base_gold + [{**constraint, "anchor": "page 3"}])
        self.assertIn("must be an object, null or left out", str(non_obj_gold.exception))

    def test_cohens_kappa_analytical_cases(self) -> None:
        self.assertIsNone(compute_cohens_kappa([], []))
        self.assertAlmostEqual(
            compute_cohens_kappa(["central", "peripheral", "second_hand"], ["central", "peripheral", "second_hand"]),
            1.0,
        )
        # 2x2 table with p_o = 0.5, marginals 0.5/0.5 -> p_e = 0.5, kappa = 0.0.
        self.assertAlmostEqual(
            compute_cohens_kappa(
                ["central", "central", "peripheral", "peripheral"],
                ["central", "peripheral", "central", "peripheral"],
            ),
            0.0,
        )
        # Known partial agreement: 8/10 agree, A=(6,4), B=(6,4) -> p_e=0.52, kappa=(0.8-0.52)/0.48.
        a = ["central"] * 6 + ["peripheral"] * 4
        b = ["central"] * 5 + ["peripheral"] * 1 + ["central"] * 1 + ["peripheral"] * 3
        self.assertAlmostEqual(compute_cohens_kappa(a, b), (0.8 - 0.52) / 0.48, places=6)
        # Degenerate constant agreement: both raters always pick "central" -> uncomputable (None).
        self.assertIsNone(compute_cohens_kappa(["central", "central"], ["central", "central"]))
        with self.assertRaises(ValueError):
            compute_cohens_kappa(["central"], ["central", "peripheral"])

    def test_stub_omitting_required_advisory_does_not_score_unit_agreement(self) -> None:
        def no_advisory_judge(**kwargs: Any) -> dict[str, Any]:
            tup = self.by_claim[kwargs["claim_text"]]
            resp: dict[str, Any] = {"judgment": "SUPPORTED", "rationale": "stub"}
            if tup["expected_centrality"] is not None:
                resp["claim_centrality"] = tup["expected_centrality"]
            return resp

        report = run_centrality_calibration(self.centrality_gold, judge_fn=no_advisory_judge)
        self.assertLess(report["exact_agreement"], 1.0)
        self.assertEqual(report["per_label"]["peripheral"]["agreement"], 0.0)
        # The pipeline keeps a second_hand label without its advisory, so it scores.
        self.assertEqual(report["per_label"]["second_hand"]["agreement"], 1.0)

    def test_non_supported_judgment_in_centrality_calibration_misses(self) -> None:
        def unsupported_judge(**kwargs: Any) -> dict[str, Any]:
            tup = self.by_claim[kwargs["claim_text"]]
            return self._stub_response(tup["expected_centrality"], judgment="UNSUPPORTED")

        report = run_centrality_calibration(self.centrality_gold, judge_fn=unsupported_judge)
        self.assertEqual(report["exact_agreement"], 0.0)

    def test_repeats_gt_1_scores_accuracy_across_all_runs(self) -> None:
        call_counts: dict[str, int] = {}

        def drift_after_first_run(**kwargs: Any) -> dict[str, Any]:
            claim = kwargs["claim_text"]
            tup = self.by_claim[claim]
            n = call_counts.get(claim, 0)
            call_counts[claim] = n + 1
            if n == 0:
                return self._stub_response(tup["expected_centrality"])
            return self._stub_response("peripheral")

        report = run_centrality_calibration(
            self.centrality_gold, judge_fn=drift_after_first_run, repeats=3
        )
        self.assertLess(report["exact_agreement"], 1.0)
        self.assertAlmostEqual(report["central_false_positive_rate"], 2 / 3)
        self.assertAlmostEqual(report["untriggered_false_flag_rate"], 2 / 3)
        n_labeled = sum(t["expected_centrality"] is not None for t in self.centrality_gold)
        self.assertEqual(report["n_labeled"], n_labeled * 3)
        self.assertEqual(report["n_total"], report["n_labeled"] + report["n_untriggered"])

    def test_single_repeat_reports_none_for_uncomputable_stability(self) -> None:
        report = run_centrality_calibration(
            self.centrality_gold, judge_fn=self._perfect_centrality_judge(), repeats=1
        )
        self.assertIsNone(report["stability"]["unanimous_rate"])
        self.assertIsNone(report["stability"]["pairwise_agreement_rate"])

    def test_legacy_six_arg_judge_fn_works_in_centrality_calibration(self) -> None:
        def legacy_judge(
            claim_text: str,
            retrieved_excerpt: str,
            anchor_kind: str,
            anchor_value: str,
            active_constraints: list[dict[str, Any]],
            judge_model: str,
        ) -> dict[str, Any]:
            tup = self.by_claim[claim_text]
            return self._stub_response(tup["expected_centrality"])

        report = run_centrality_calibration(self.centrality_gold, judge_fn=legacy_judge)
        self.assertEqual(report["exact_agreement"], 1.0)

    def test_validate_gold_set_rule_f_checks_expected_centrality(self) -> None:
        bad_label = [
            {
                "tuple_kind": "alignment",
                "claim_text": "Smith (2020) found X.",
                "ref_text_excerpt": "X.",
                "anchor": {"kind": "page", "value": "1"},
                "expected_judgment": "SUPPORTED",
                "expected_centrality": "minor",
            }
        ]
        with self.assertRaises(GoldSetValidationError) as ctx:
            validate_gold_set(bad_label)
        self.assertIn("rule (f)", str(ctx.exception))

        bad_judgment = [
            {
                "tuple_kind": "alignment",
                "claim_text": "Smith (2020) found X.",
                "ref_text_excerpt": "Not X.",
                "anchor": {"kind": "page", "value": "1"},
                "expected_judgment": "UNSUPPORTED",
                "expected_centrality": "peripheral",
            }
        ]
        with self.assertRaises(GoldSetValidationError) as ctx:
            validate_gold_set(bad_judgment)
        self.assertIn("rule (f)", str(ctx.exception))

    def test_run_calibration_exposes_additive_claim_centrality_block(self) -> None:
        # Canonical gold set without centrality labels yields an empty additive block.
        base_gold = _load_gold_set()
        base_judge = _perfect_judge()
        base_report = run_calibration(base_gold, judge_fn=base_judge)
        self.assertEqual(base_report["claim_centrality"]["n_labeled"], 0)
        self.assertIsNone(base_report["claim_centrality"]["cohen_kappa"])

        # Extending alignment tuples with expected_centrality + retrieval_scope populates it.
        combined = [dict(t) for t in base_gold]
        added_by_claim: dict[str, dict[str, Any]] = {}
        for item in self.centrality_gold[:4]:
            tup = {"tuple_kind": "alignment", **item}
            combined.append(tup)
            added_by_claim[tup["claim_text"]] = tup
        seen_scopes: list[str] = []

        def combined_judge(**kwargs: Any) -> dict[str, Any]:
            if "retrieval_scope" in kwargs:
                seen_scopes.append(kwargs["retrieval_scope"])
            claim = kwargs["claim_text"]
            if claim in added_by_claim:
                tup = added_by_claim[claim]
                return self._stub_response(
                    tup.get("expected_centrality"),
                    judgment=tup["expected_judgment"],
                )
            return base_judge(**kwargs)

        report = run_calibration(combined, judge_fn=combined_judge)
        self.assertEqual(report["claim_centrality"]["n_labeled"], 4)
        self.assertEqual(report["claim_centrality"]["exact_agreement"], 1.0)
        self.assertEqual(report["claim_centrality"]["central_false_positive_rate"], 0.0)
        self.assertEqual(report["claim_centrality"]["cohen_kappa"], 1.0)
        self.assertEqual(len(seen_scopes), 4)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
