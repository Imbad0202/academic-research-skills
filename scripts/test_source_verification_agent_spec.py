"""Regression tests for deep-research/agents/source_verification_agent.md (#1137).

Guards two invariants:
1. The Output Format report template includes a dedicated per-claim verdict
   entry (`### Claim Verification Verdicts`) separate from the optional
   `Claim Decomposition` block, matching the Phase Boundary deliverable and
   the 30% factual-claim cross-reference criterion.
2. `UNVERIFIABLE` and `FABRICATED` in `#### Verification Outcome` are mutually
   exclusive and leave no gap: a work whose existence stays unconfirmed is
   `UNVERIFIABLE` whenever the evidence falls short of the `FABRICATED`
   condition, while `FABRICATED` requires positive evidence that establishes
   invention and cannot be triggered by exhausted lookup tiers or a screening
   red flag (such as absence from Scopus/WoS/DOAJ) alone.
"""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
AGENT_DOC = REPO_ROOT / "deep-research" / "agents" / "source_verification_agent.md"


def _section(text: str, heading: str) -> str:
    """Return the markdown section starting at `heading` until the next heading of same/higher level."""
    level = len(heading) - len(heading.lstrip("#"))
    pattern = re.compile(
        rf"^{re.escape(heading)}\s*$\n(.*?)(?=^#{{1,{level}}}\s|\Z)",
        re.MULTILINE | re.DOTALL,
    )
    match = pattern.search(text)
    assert match is not None, f"Missing section {heading!r} in {AGENT_DOC}"
    return match.group(1)


def _extract_output_format_template(text: str) -> str:
    match = re.search(
        r"^## Output Format\s*$\s*```markdown\s*\n(.*?)\n```",
        text,
        re.MULTILINE | re.DOTALL,
    )
    assert match is not None, "Missing ```markdown``` template block in ## Output Format"
    return match.group(1)


def test_output_format_has_claim_verification_verdicts_section() -> None:
    text = AGENT_DOC.read_text(encoding="utf-8")
    template = _extract_output_format_template(text)

    heading = re.search(r"^### Claim Verification Verdicts$", template, re.MULTILINE)
    assert heading is not None
    verdicts_pos = heading.start()
    decomp_pos = template.index("### Claim Decomposition")
    assert verdicts_pos < decomp_pos, (
        "Claim Verification Verdicts should appear as a standard report section "
        "before the conditional Claim Decomposition block"
    )

    verdicts_block = template[verdicts_pos:decomp_pos]
    table_lines = [line for line in verdicts_block.splitlines() if line.startswith("|")]
    assert len(table_lines) >= 3, "Missing header, separator, or example row in Claim Verification Verdicts table"
    header, _, example_row = table_lines[:3]
    columns = [cell.strip() for cell in header.strip("|").split("|")]
    assert columns == ["Claim", "Verdict", "Epistemic Status", "Independent Sources", "Basis / Notes"]
    cells = dict(zip(columns, (cell.strip() for cell in example_row.strip("|").split("|")), strict=True))
    for verdict in ("Verified", "Partially True", "False", "Unverifiable"):
        assert verdict in cells["Verdict"], f"Missing verdict option {verdict!r} in Verdict cell"
    for status in (
        "established fact",
        "supported hypothesis",
        "contested claim",
        "speculation",
        "undetermined (for Unverifiable)",
    ):
        assert status in cells["Epistemic Status"], f"Missing status option {status!r} in Epistemic Status cell"

    overall = _section(template, "### Overall Assessment")
    assert (
        "**Factual Claims Checked**: X / Y (Z%; target >= 30%). "
        "Count only claims checked against two or more independent sources in X. "
        "Keep attempts with fewer sources in the verdict table."
    ) in overall.splitlines()


def test_unverifiable_and_fabricated_outcomes_do_not_overlap() -> None:
    text = AGENT_DOC.read_text(encoding="utf-8")
    outcomes = _section(text, "#### Verification Outcome")

    rows = re.findall(r"^- `([A-Z0-9_]+)`: (.*)$", outcomes, re.MULTILINE)
    lines = dict(rows)
    assert len(rows) == len(lines), "Each verification verdict must have exactly one outcome row"
    conditions = {verdict: line.partition("→")[0].strip() for verdict, line in lines.items()}
    actions = {verdict: line.partition("→")[2].strip() for verdict, line in lines.items()}
    assert set(actions) == {"S2_VERIFIED", "VERIFIED", "PLAUSIBLE", "UNVERIFIABLE", "FABRICATED"}
    assert all(conditions.values()) and all(actions.values())
    assert actions["UNVERIFIABLE"] == "Keep and flag for human review."
    assert actions["FABRICATED"] == "CRITICAL, must remove"
    assert {verdict for verdict, action in actions.items() if "remove" in action.lower()} == {"FABRICATED"}
    other_verdicts = set(lines) - {"FABRICATED"}
    assert not any(other in conditions["FABRICATED"] for other in other_verdicts)
    assert not any(phrase in conditions["FABRICATED"].lower() for phrase in ("classify as", "mark as", "instead"))
    assert conditions["FABRICATED"] == "Positive evidence establishes that the cited work itself was invented."
    assert "DOI_MISMATCH" not in lines["FABRICATED"]
    # A work that is not found, with some evidence of invention that does not
    # establish it, must still have an outcome: UNVERIFIABLE takes everything
    # below the FABRICATED threshold.
    assert conditions["UNVERIFIABLE"] == (
        "Existence remains unconfirmed and the evidence does not meet the `FABRICATED` condition, "
        "whether because lookup across Tiers 0–2 was exhausted or because lookup tools are unavailable. "
        "A screening flag leads to this outcome only when existence remains unconfirmed."
    )
    assert "publisher record" in conditions["PLAUSIBLE"].lower()
    assert "missing or does not resolve" in conditions["PLAUSIBLE"]
    assert (
        "For a publisher-confirmed DOI that resolves to a different record, see the rule below."
    ) in conditions["PLAUSIBLE"]
    assert "DOI result" in actions["PLAUSIBLE"]
    assert "DOI resolves to the cited record and title and authors match (Tier 1)." in conditions["VERIFIED"]
    assert "Journal indexing flags do not change this verdict" in conditions["VERIFIED"]


def test_field_conflict_is_unverifiable_only_when_no_lookup_finds_the_work() -> None:
    # A DOI lookup can match title, authors, and year while the page range differs
    # and the title-and-author search finds nothing. The work was still found.
    text = AGENT_DOC.read_text(encoding="utf-8")
    outcomes = _section(text, "#### Verification Outcome")

    conflict = [line for line in outcomes.splitlines() if line.startswith("- When a citation field conflicts")]
    assert len(conflict) == 1
    sentences = [s.strip() for s in re.split(r"(?<=\.)\s+", conflict[0])]
    assert (
        "If the work is found and evidence shows that the citation copied a field incorrectly, "
        "record and correct that field, then assess the corrected record below."
    ) in sentences
    assert (
        "If the citation matches the publisher's printed DOI and the publisher confirms a "
        "replacement DOI for the cited work, record the correction, use the replacement DOI "
        "in the citation, and assess the corrected record below."
    ) in sentences
    assert (
        "If that replacement DOI resolves to a different record, apply the rule below to the "
        "replacement DOI."
    ) in sentences  # #1184 item 29
    assert (
        "If the citation matches the publisher's printed DOI and no replacement DOI is confirmed, "
        "keep that DOI and apply the rule below if it resolves to a different record."
    ) in sentences
    fallbacks = [s for s in sentences if "classify it as `UNVERIFIABLE`" in s]
    assert fallbacks == [
        "If no lookup finds the work, classify it as `UNVERIFIABLE` unless "
        "independent positive evidence meets the `FABRICATED` condition."
    ]


def test_red_flags_do_not_equate_missing_index_with_nonexistent_journal() -> None:
    text = AGENT_DOC.read_text(encoding="utf-8")
    red_flags = _section(text, "#### Red Flags for Hallucinated References")

    assert "Journal name does not exist (not indexed in Scopus/WoS/DOAJ)" not in red_flags
    assert "screening flag" in red_flags.lower()
    journal_items = [line for line in red_flags.splitlines() if line.startswith("- [ ] Journal not found in Scopus/WoS/DOAJ")]
    assert len(journal_items) == 1, "Missing the journal-indexing checklist item"
    assert "(screening flag only" in journal_items[0]
    assert "before concluding a journal does not exist" in journal_items[0]
    assert "not standalone proof of fabrication" in red_flags.lower()
