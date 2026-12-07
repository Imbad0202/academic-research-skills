"""#1238: claim-source findings have their own Summary row and report section.

The Citation Audit Report template must count attribution errors on a Summary
row that is not a format row, and list them in a section that is not
Corrections Made or Items Flagged for Review. The decision tree and
citation-check mode must name that section, including for report-only styles.
This file does not read the citation-style detection table.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENT = ROOT / "academic-paper" / "agents" / "citation_compliance_agent.md"
SKILL = ROOT / "academic-paper" / "SKILL.md"

SECTION = "Attribution Errors (claim-source)"
SUMMARY_ROW = "Attribution errors (claim-source)"
KINDS = ("wrong source", "claim not in source", "paraphrase drift")
REPORT_ONLY_STYLES = ("Chicago 17th", "MLA 9th", "IEEE", "Vancouver")


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _fenced_block_after(text: str, lead: str) -> str:
    """Return the body of the first fenced block whose opening follows ``lead``."""
    start = text.index(lead)
    fence = text.index("```", start)
    body_start = text.index("\n", fence) + 1
    body_end = text.index("```", body_start)
    return text[body_start:body_end]


def _audit_template(agent: str) -> str:
    output = agent.split("## Output Format", 1)[1].split("## Detailed Execution Algorithm", 1)[0]
    return _fenced_block_after(output, "```markdown")


def _summary_labels(template: str) -> list[str]:
    summary = template.split("### Summary", 1)[1].split("### ", 1)[0]
    labels = []
    for line in summary.splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if not cells or cells[0] in {"Metric", "---"} or set(cells[0]) <= {"-", ":"}:
            continue
        labels.append(cells[0])
    return labels


def _heading_index(template: str, heading: str) -> int:
    return template.index(f"### {heading}")


def _section_between(text: str, start_heading: str, level: int = 2) -> str:
    marker = "#" * level + " " + start_heading
    start = text.index(marker) + len(marker)
    rest = text[start:]
    offset = 0
    prefix = "#" * level + " "
    deeper = "#" * (level + 1)
    for line in rest.splitlines(keepends=True):
        if line.startswith(prefix) and not line.startswith(deeper):
            return rest[:offset]
        offset += len(line)
    return rest


def _decision_tree(agent: str) -> str:
    return _fenced_block_after(agent, "#### Citation Auto-Correction Decision Tree")


def _report_only(agent: str) -> str:
    return _section_between(agent, "Other Citation Styles: Report Only", level=3)


def _citation_check(skill: str) -> str:
    return _section_between(skill, "Citation-Check Mode", level=2)


def test_summary_counts_attribution_before_format_errors():
    labels = _summary_labels(_audit_template(_read(AGENT)))
    assert SUMMARY_ROW in labels
    assert "Format" not in SUMMARY_ROW
    attribution = labels.index(SUMMARY_ROW)
    assert attribution < labels.index("Format errors (auto-corrected)")
    assert attribution < labels.index("Format errors (flagged for review)")
    assert labels.count(SUMMARY_ROW) == 1


def test_attribution_section_is_separate_from_format_sections():
    template = _audit_template(_read(AGENT))
    attribution = _heading_index(template, SECTION)
    assert attribution < _heading_index(template, "Corrections Made")
    assert attribution < _heading_index(template, "Items Flagged for Review")
    section = template[attribution:_heading_index(template, "Corrections Made")]
    assert "| Kind |" in section
    # The section table is not the format-flag table.
    assert "Source from 2008" not in section


def test_decision_tree_lists_each_kind_in_the_attribution_section():
    tree = _decision_tree(_read(AGENT))
    for kind in KINDS:
        lines = [line for line in tree.splitlines() if kind in line]
        assert lines, kind
        assert all(SECTION in line for line in lines), lines
        assert all("Items Flagged for Review" not in line for line in lines)


def test_citation_check_mode_names_the_attribution_section():
    section = _citation_check(_read(SKILL))
    assert "error list" not in section
    misstates = [line for line in section.splitlines() if "misstates" in line]
    assert misstates
    window = section[section.index("misstates"):section.index("misstates") + 400]
    assert SECTION in window
    assert "Format errors" not in window
    report_only = section[section.index("Chicago 17th"):]
    assert SECTION in report_only
    for style in REPORT_ONLY_STYLES:
        assert style in section


def test_report_only_styles_still_list_attribution_in_its_section():
    paragraph = _report_only(_read(AGENT))
    assert "change nothing" in paragraph
    assert SECTION in paragraph
    assert SUMMARY_ROW in paragraph
    assert "Report each finding under Items Flagged for Review" not in paragraph
    for style in REPORT_ONLY_STYLES:
        assert style in paragraph
    for kind in KINDS:
        assert kind in paragraph
