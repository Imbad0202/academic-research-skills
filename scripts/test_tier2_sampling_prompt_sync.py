#!/usr/bin/env python3
"""Prompt pin for #1149 — Tier 2 takes mandatory references before sampling.

The old instructions drew 50% of sources and could skip a reference that
Tier 0 had already required to proceed. Selection order is now:

1. Every reference Tier 0 requires to proceed to Tier 2, every tier_3 and
   tier_4 source, and any other flagged reference. A reference selected by
   more than one of those rules is verified once.
2. A random draw from the remaining eligible tier_1 and tier_2 sources until
   the selection includes at least half of all bibliography references,
   rounding a fraction up. A tier_1 or tier_2 reference that passed Tier 0
   and is not flagged is not eligible. If the mandatory set already meets
   that half, verify the entire mandatory set. If too few eligible
   references remain, verify every remaining eligible reference and do not
   add an unflagged Tier 0 pass to fill the half.

Actual coverage is the number of distinct references a WebSearch check was
performed on, divided by all bibliography references. A selected reference
that was not checked adds nothing.

Worked cases, with the other references unflagged tier_1 or tier_2 passes
unless noted:

- Six Tier 0 referrals out of ten: 6 checks. Half of 10 is 5, so the
  mandatory set already meets the minimum.
- One of those referrals is also tier_3: still 6 checks, not 7.
- Two mandatory references out of ten, with eight unflagged Tier 0 passes:
  no references are eligible for the draw, so actual coverage is 2/10.
- Semantic Scholar unavailable from the start, 10 references, 3 of them
  tier_3 or tier_4 and one tier_1 source with a Tier 1 DOI 404: the four
  are mandatory and one of the six remaining sources is sampled.
- Semantic Scholar drops on the second lookup after a tier_1 Tier 0
  referral: the first reference stays mandatory. The interrupted lookup
  and later skips do not create new Tier 0 referrals.

The ethics reviewer keeps its own minimum of at least 50% of all cited
references. This file pins the prompt text. It does not sample.

Run:
    PYTHONPATH=. python -m pytest scripts/test_tier2_sampling_prompt_sync.py -v
"""
from __future__ import annotations

import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
AGENT = REPO_ROOT / "deep-research" / "agents" / "source_verification_agent.md"
PROTOCOL = (
    REPO_ROOT / "deep-research" / "references" / "semantic_scholar_api_protocol.md"
)
QUALITY = (
    REPO_ROOT / "deep-research" / "references" / "cross_agent_quality_definitions.md"
)

MANDATORY = (
    "First include every reference Tier 0 requires to proceed to Tier 2, "
    "every tier_3 and tier_4 source, and every reference flagged for another reason."
)
VERIFY_ONCE = "Verify each selected reference once, even if more than one rule selects it."
FLAG_SCOPE = "Flags here concern reference existence or bibliographic accuracy"
INELIGIBLE_PASS = (
    "A tier_1 or tier_2 reference that passed Tier 0 and is not flagged "
    "is not eligible and skips Tier 2."
)
DRAW = (
    "Then randomly select from the remaining eligible tier_1 and tier_2 "
    "sources until the selection includes at least half of all bibliography "
    "references, rounding a fraction up."
)
MANDATORY_MEETS_MINIMUM = (
    "If the mandatory set already meets that minimum, verify the entire mandatory set."
)
ELIGIBLE_POOL_EXHAUSTED = (
    "If too few eligible references remain to reach half, verify every remaining "
    "eligible reference, and do not add an unflagged Tier 0 pass to fill the half."
)
COVERAGE = (
    "Actual coverage is the number of distinct references a WebSearch check "
    "was performed on, divided by all bibliography references."
)
UNCHECKED = "A selected reference that was not checked adds nothing to actual coverage."
OUTAGE_NO_REFERRAL = (
    "The outage produces no Tier 0 referral for references whose Tier 0 checks "
    "were skipped or interrupted."
)


def _between(text: str, start: str, end: str) -> str:
    start_at = text.index(start)
    end_at = text.index(end, start_at + len(start))
    return text[start_at:end_at]


def _tier2_section() -> str:
    return _between(
        AGENT.read_text(encoding="utf-8"),
        "#### Tier 2:",
        "#### Red Flags",
    )


def _quality_row() -> str:
    return next(
        line
        for line in QUALITY.read_text(encoding="utf-8").splitlines()
        if line.startswith("| **Verification Threshold** |")
    )


def _assert_selection_rules(text: str) -> None:
    assert MANDATORY in text
    assert VERIFY_ONCE in text
    assert DRAW in text
    assert text.index(MANDATORY) < text.index(DRAW)
    assert MANDATORY_MEETS_MINIMUM in text
    assert ELIGIBLE_POOL_EXHAUSTED in text


def test_tier2_includes_mandatory_references_before_the_sample() -> None:
    """All three mandatory groups come before the random draw."""
    section = _tier2_section()
    _assert_selection_rules(section)
    assert section.startswith("#### Tier 2: WebSearch Spot-Check\n")
    assert "(50% coverage)" not in section
    assert "Randomly select 50% of sources" not in section
    assert "Priority sampling" not in section
    assert (
        "A reference flagged for another reason remains mandatory even if it passed Tier 0."
        in section
    )
    assert (
        FLAG_SCOPE + ", such as a Tier 1 DOI 404 or the hallucinated-reference red flags below. "
        "Conflict-of-interest flags belong to the separate conflict-of-interest assessment."
    ) in section
    assert INELIGIBLE_PASS in section
    assert COVERAGE in section
    assert UNCHECKED in section
    assert section.index(DRAW) < section.index("- Search:")
    assert section.index("- Search:") < section.index("- Verify:")
    assert '"{exact title}" {first author last name} {year}' in section


def test_protocol_pins_the_same_mandatory_set_and_denominator() -> None:
    """The Tier 2 table cell and the execution-order paragraph match the agent."""
    protocol = PROTOCOL.read_text(encoding="utf-8")
    row = next(line for line in protocol.splitlines() if line.startswith("| Tier 2 |"))
    _assert_selection_rules(row)
    assert "50% of sources" not in row

    paragraph = next(
        line for line in protocol.splitlines() if line.startswith("**Execution order**:")
    )
    assert "Tier 0 first (batch, 1 req/sec)." in paragraph
    assert (
        "References that PASS Tier 0 skip Tier 2 unless they are tier_3 or tier_4 "
        "or flagged for another reason."
    ) in paragraph
    assert INELIGIBLE_PASS in paragraph
    assert (
        "A flagged reference is in the mandatory set before the random sample, "
        "even if Tier 0 passed it or did not produce a result."
    ) in paragraph
    assert (
        FLAG_SCOPE + ", such as a Tier 1 DOI 404 or a hallucinated-reference red flag."
    ) in paragraph
    assert (
        "References that FAIL Tier 0 proceed to Tier 1 + Tier 2 for manual investigation."
        in paragraph
    )
    assert COVERAGE in paragraph
    assert UNCHECKED in paragraph
    assert paragraph.index("Tier 0 first") < paragraph.index("not eligible")
    assert paragraph.index("not eligible") < paragraph.index("References that FAIL Tier 0")


def test_quality_definition_keeps_the_ethics_minimum_separate() -> None:
    """One row: source-verifier denominator, ethics reviewer's own 50% minimum."""
    row = _quality_row()
    _assert_selection_rules(row)
    assert row.endswith("| source_verification_agent, ethics_review_agent |")
    assert "100% DOI check" in row
    assert FLAG_SCOPE + "." in row
    assert INELIGIBLE_PASS in row
    assert COVERAGE in row
    assert UNCHECKED in row
    assert (
        "The ethics reviewer keeps its own minimum of at least 50% of all cited references"
        in row
    )
    assert row.count("at least 50% of all cited references") == 1


def test_tier2_keeps_flags_mandatory_without_a_tier0_result() -> None:
    """An outage and a Tier 1 DOI 404 have different effects on selection."""
    section = _tier2_section()
    assert OUTAGE_NO_REFERRAL in section
    assert (
        "Among them, include every tier_3 and tier_4 source plus any reference flagged "
        "for another reason (for example, a DOI that returns 404 in Tier 1) "
        "in the mandatory set."
    ) in section
    assert (
        "The other tier_1 and tier_2 sources with no completed Tier 0 result stay "
        "eligible for the random sample."
    ) in section


def test_mid_batch_outage_preserves_completed_tier0_results() -> None:
    agent_tier0 = _between(
        AGENT.read_text(encoding="utf-8"), "#### Tier 0:", "#### Tier 1:"
    )
    assert (
        "If the Semantic Scholar API is unavailable before or during the batch, "
        "keep all completed Tier 0 results and skip Tier 0 for the rest of the batch."
    ) in agent_tier0
    assert (
        "If the Semantic Scholar API is unavailable before or during the batch, "
        "keep all completed Tier 0 results. " + OUTAGE_NO_REFERRAL
    ) in _tier2_section()

    api_failure = _between(
        PROTOCOL.read_text(encoding="utf-8"), "### On API failure", "## Deduplication"
    )
    assert (
        "Network error: keep all completed Tier 0 results, skip S2 for the rest "
        "of the batch, and log `[S2-API-UNAVAILABLE]`."
    ) in api_failure
    assert OUTAGE_NO_REFERRAL in api_failure
    assert (
        "Apply the Tier 2 selection rules above to the whole bibliography, "
        "using the completed results where available."
    ) in api_failure
    row = _quality_row()
    assert "After an outage, keep all completed Tier 0 results. " + OUTAGE_NO_REFERRAL in row


if __name__ == "__main__":
    import pytest

    sys.exit(pytest.main([__file__, "-v"]))
