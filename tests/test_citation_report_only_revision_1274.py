"""#1274: report-only styles have one revision-mode deliverable across citation_compliance_agent.

In revision mode, Chicago 17th, MLA 9th, IEEE, and Vancouver follow the
report-only rule: propose no corrections, omit the corrections table, and keep
the unchanged reference-list heading. The Output Format revision paragraph, the
User row of Output Destinations, the Auto-Correction Protocol revision branch,
and Step 6 must all state the same exception alongside the unconfirmed-style
exception.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENT = ROOT / "academic-paper" / "agents" / "citation_compliance_agent.md"
REPORT_ONLY_STYLES = ("Chicago 17th", "MLA 9th", "IEEE", "Vancouver")
UNCHANGED_LIST_HEADING = (
    "### Reference List (unchanged; see Attribution Errors and Items Flagged for Review)"
)


def _agent() -> str:
    return AGENT.read_text(encoding="utf-8")


def _flat(text: str) -> str:
    return " ".join(text.split())


def _between(text: str, start: str, end: str) -> str:
    assert start in text, start
    tail = text.split(start, 1)[1]
    assert end in tail, end
    return tail.split(end, 1)[0]


def test_report_only_section_forbids_revision_mode_proposals() -> None:
    section = _flat(
        _between(
            _agent(),
            "### Other Citation Styles: Report Only",
            "## Verification Checklist",
        )
    )
    for style in REPORT_ONLY_STYLES:
        assert style in section
    assert "In `revision` mode, propose no corrections." in section
    assert f"`{UNCHANGED_LIST_HEADING}`" in section
    assert "Leave the Corrections Made (or Proposed Corrections) table out." in section


def test_output_format_revision_paragraph_exempts_report_only_styles() -> None:
    text = _agent()
    paragraph = _flat(
        "In `revision` mode nothing above is applied to the draft"
        + text.split("In `revision` mode nothing above is applied to the draft", 1)[1].split(
            "\n\n", 1
        )[0]
    )
    assert (
        "For report-only styles (Chicago 17th, MLA 9th, IEEE, Vancouver), and while "
        "the style is unconfirmed, use the unchanged-list title above instead, omit "
        "the corrections table, and propose no corrections."
    ) in paragraph
    assert (
        "While the style is unconfirmed, use the unchanged-list title above instead and "
        "propose no corrections."
    ) not in paragraph
    assert "Leave Attribution Errors (claim-source) as its own section" in paragraph


def test_output_destinations_user_row_exempts_report_only_styles_in_revision_mode() -> None:
    destinations = _between(
        _agent(),
        "### Output Destinations",
        "### Handoff Format Requirements",
    )
    user_rows = [
        line for line in destinations.splitlines() if line.startswith("| User |")
    ]
    assert len(user_rows) == 1, user_rows
    cells = [cell.strip() for cell in user_rows[0].strip("|").split("|")]
    assert len(cells) == 3, cells
    output_content, data_format = cells[1], cells[2]

    assert (
        "`revision` mode: the whole Citation Audit Report, with its corrections and "
        "Corrected Reference List as proposals, or, for report-only styles and while "
        "the style is unconfirmed, with the unchanged list and no proposals "
        "(Output Format note);"
    ) in output_content
    assert (
        "`revision` mode: this agent's Output Format, with the revision-mode headings, "
        "or, for report-only styles and while the style is unconfirmed, the "
        "unchanged-list heading and no corrections table;"
    ) in data_format
    assert "or, while the style is unconfirmed," not in output_content
    assert "or, while the style is unconfirmed," not in data_format


def test_auto_correction_protocol_and_step6_exempt_report_only_styles_in_revision_mode() -> None:
    text = _agent()
    protocol = _flat(_between(text, "When errors are found:", "2. **Log**"))
    revision_branch = _between(protocol, "**`revision` mode:**", "**`citation-check` mode:**")
    assert (
        "For report-only styles (Chicago 17th, MLA 9th, IEEE, Vancouver), and while "
        "the style is unconfirmed, propose nothing and follow the Output Format note."
    ) in revision_branch
    assert "apply nothing" not in revision_branch

    algorithm = _between(
        text,
        "### Per-Citation Verification Algorithm",
        "### Citation Format Auto-Detection",
    )
    step6 = algorithm.split("Step 6: Output", 1)[1].split("```", 1)[0]
    assert (
        "-> revision mode: no draft edits; each correction stays a proposal in the report "
        "(no proposals for report-only styles or while the style is unconfirmed)"
    ) in step6
    assert "(no proposals while the style is unconfirmed)" not in step6
