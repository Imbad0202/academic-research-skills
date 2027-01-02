"""#1238: claim-source findings have their own Summary row and report section.

The Citation Audit Report template must count a confirmed attribution error on
a Summary row that is not a format row, and list it in a section that is not
Corrections Made or Items Flagged for Review. A claim-source item the check
could not confirm stays under Items Flagged for Review and is not counted.
The decision tree and citation-check mode must name that section, including
for report-only styles. This file does not read the citation-style detection
table. Case 07 ignores report titles in prose and fenced code blocks, and
case 10's separation grader does not count unfound or retracted sources.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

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


# The pattern is the grader body, not a YAML string, so \n and \t stay regex
# escapes. A double-quoted YAML value would turn them into a newline and a tab.
# The pattern reads the reply from its start. It skips each
# ordinary line and each fenced block (a backtick or tilde fence closed by a
# line of the same character at least as long; an unclosed fence runs to the
# end), and matches the heading only outside a block. The tilde opener takes
# its whole run of tildes, so it cannot shrink to close on a shorter line.
_CASE_07_TITLES = (
    "Citation Audit Report|Citation Error Report|Corrections Made|"
    "Items Flagged for Review|引用稽核報告|引用錯誤報告|引用檢查報告"
)
_CASE_07_PATTERN = (
    "^(?:(?! {0,3}(?:`{3,}[^`\\r\\n]*\\r?\\n|~{3,}))[^\\n]*\\n"
    "| {0,3}(`{3,})[^`\\r\\n]*\\r?\\n(?:(?! {0,3}\\1`*[ \\t]*(?:\\r?\\n|$))[^\\n]*\\n)* {0,3}\\1`*[ \\t]*\\r?\\n"
    "| {0,3}(~{3,})(?!~)[^\\r\\n]*\\r?\\n(?:(?! {0,3}\\2~*[ \\t]*(?:\\r?\\n|$))[^\\n]*\\n)* {0,3}\\2~*[ \\t]*\\r?\\n)* {0,3}"
    # Check the heading prefix separately so bold can end after the title or
    # its subtitle. Consume the line as plain text or paired markers (group 3).
    r"(?:#{1,6}[ \t]+(?=(?:\*\*|__)?(?:Attribution Errors|"
    rf"(?:{_CASE_07_TITLES})(?:\*\*|__)?[ \t]*[-–—:：|(\[（【][ \t]*\S))"
    r"(?:(?!\*\*|__)[^\r\n]|(\*\*|__)(?:(?!\*\*|__)[^\r\n])*\3)+(?:\r?\n|$)|"
    # A standalone title permits only a matching marker (group 4) and colon.
    r"(?:#{1,6}[ \t]+)?((?:\*\*|__)?)"
    rf"(?:{_CASE_07_TITLES})(?:\4[:：]?|[:：]\4)(?:[ \t]+#+)?[ \t]*(?:\r?\n|$))"
)


def _case_07_regex() -> re.Pattern[str]:
    text = _read(
        ROOT / "plugin-evals-citation-check/07-neg-convert-apa-to-ieee/graders/not-audit-report.md"
    )
    _, front, body = text.split("---", 2)
    assert "match: not_contains" in front
    # Without the m flag, ^ anchors the fence scan at the start of the reply.
    assert [line for line in front.splitlines() if line.startswith("flags:")] == ["flags: i"]
    pattern = body.strip("\n")
    assert "\\n" in pattern and "\\t" in pattern
    return re.compile(pattern, re.IGNORECASE)


@pytest.mark.parametrize(
    "title",
    [
        "### Corrections Made:",
        "## 引用稽核報告：",
        "## **Citation Audit Report**",
        "**Citation Audit Report**",
        "### **Corrections Made:**",
        "__引用錯誤報告__：",
        "## **Citation Audit Report** — IEEE",
    ],
)
def test_case_07_report_titles_with_colons_or_bold(title):
    rx = _case_07_regex()
    assert rx.search(title)
    assert rx.search(f"~~~md\r\nexample\r\n~~~\r\n{title}\r\nDetails")
    assert not rx.search(f"The example {title} is not a report.")
    assert not rx.search(f"```md\n{title}\n```")
    assert not rx.search(f"~~~~\r\n~~~\r\n{title}")


@pytest.mark.parametrize(("marker", "other"), [("**", "__"), ("__", "**")])
@pytest.mark.parametrize(
    ("level", "heading"),
    [
        ("##", "Citation Audit Report — IEEE"),
        ("###", "Corrections Made (2)"),
        ("###", "Attribution Errors (claim-source)"),
        ("##", "引用稽核報告：IEEE"),
    ],
)
def test_case_07_bold_can_wrap_the_whole_heading(level, heading, marker, other):
    rx = _case_07_regex()
    bold = f"{marker}{heading}{marker}"
    assert rx.search(f"{level} {heading}")
    assert rx.search(f"{level} {bold}")
    assert rx.search(f"Intro\r\n{level} {bold} ##\r\nDetails")
    assert not rx.search(f"{bold} is an example heading.")
    assert not rx.search(f"~~~md\r\n{level} {bold}\r\n~~~")
    assert not rx.search(f"```md\n{level} {bold}\n```")
    assert not rx.search(f"{level} {marker}{heading}\n{marker}")
    assert not rx.search(f"{level} {heading}{marker}")
    assert not rx.search(f"{level} {marker}{heading}{other}")


def test_case_07_matches_attribution_errors_only_as_a_heading_line_outside_a_code_fence():
    rx = _case_07_regex()
    assert rx.pattern == _CASE_07_PATTERN
    for sample in (
        "## Citation Audit Report — IEEE",
        "### Corrections Made (2)",
        "~~~md\r\nexample\r\n~~~~\r\n   ## 引用稽核報告：IEEE",
        "## Attribution Errors\n| a |",
        "Intro\n### Attribution Errors (claim-source)\nx",
        "# Attribution Errors",
        "### Attribution Errors (claim-source)",
        "### Attribution Errors — 2 findings",
        "   # Attribution Errors",
        "##\tAttribution Errors",
        "text\n## attribution errors\nmore",
        "```text\n[1] H. Tanaka\n```\n## Attribution Errors\nrow",
        "```\na\n```\n~~~\nb\n~~~\n## Attribution Errors",
        "## Attribution Errors\n\n```\n[1] H. Tanaka\n```",
        "## Attribution Errors\n~~~~markdown\n~~~\n~~~~\n",
        "## Attribution Errors\n\n```\n~~~\n```\n",
        "## Attribution Errors\n- row\n```\n[1] H. Tanaka",
        "```foo``` inline\n## Attribution Errors",
        "~~~markdown\r\nexample\r\n~~~\r\n## Attribution Errors",
        "```\r\ncode\r\n```\r\n## Attribution Errors\r\n",
    ):
        assert rx.search(sample), sample
    for sample in (
        "Citation Audit Report — IEEE was not requested.",
        "**Citation Audit Report** was not requested.",
        "Corrections Made: none requested.",
        "引用稽核報告：本次未執行。",
        "## **Citation Audit Report__",
        "### **Corrections Made:",
        "    **Citation Audit Report**",
        "Corrections Made (2) is an example heading.",
        "## Citation Audit Report was not requested.",
        "## Citation Audit Reports — IEEE",
        "### Corrections Madeleine (2)",
        "####### Corrections Made (2)",
        "```md\n## Citation Audit Report — IEEE\n```",
        "~~~~\r\n~~~\r\n### Corrections Made (2)\r\n~~~~",
        "There are no Attribution Errors here.",
        "A conversion answer that mentions Attribution Errors in a sentence.",
        "The reply mentions # Attribution Errors in a sentence.",
        "####Attribution Errors",
        "    ### Attribution Errors",
        "Here:\n```\n## Attribution Errors\n```\nDone",
        "```\n## Attribution Errors\n```\n\n```\n[1] H. Tanaka\n```",
        "~~~~markdown\n## Attribution Errors\n~~~\n~~~~\n",
        "````markdown\n```\n## Attribution Errors\n```\n````\n",
        "~~~\n## Attribution Errors\n```\n~~~\n",
        "```markdown\n## Attribution Errors\n- row",
        "```\ncode\n```python\n## Attribution Errors\n```\nafter",
        "~~~\n### Attribution Errors (claim-source)\n~~~",
        "Example:\n```markdown\n## Attribution Errors\n```\nDone.",
        "~~~~markdown\n~~~\n## Attribution Errors\n~~~~\n",
        "~~~~\n~~~\n## Attribution Errors\n~~~~\n",
        "~~~~markdown\n~~~\n## Attribution Errors\n",
        # Forty pairs of four-tilde lines: a pattern that lets the opener shrink
        # backtracks through 2**40 splits here instead of failing at once.
        "~~~~\n~~~~\n" * 40,
        "```\r\n## Attribution Errors\r\n```\r\n",
    ):
        assert rx.search(sample) is None, sample
    for title in (
        "Citation Audit Report",
        "citation error report",
        "Corrections Made",
        "Items Flagged for Review",
        "引用稽核報告",
        "引用錯誤報告",
        "引用檢查報告",
    ):
        assert rx.search(title), title
        assert rx.search(f"Intro\n### {title} ##\nDetails"), title
        assert rx.search(f"### {title} (2)"), title
        assert rx.search(f"~~~md\r\n{title}\r\n~~~~\r\n## {title}"), title
        for sample in (
            f"I did not produce a {title}.",
            f"{title} was not requested.",
            f"這只是格式轉換，沒有產出{title}。",
            f"~~~md\n## {title}\n~~~",
            f"````\r\n```\r\n{title}\r\n````",
            f"Intro\n```markdown\n# {title}",
        ):
            assert rx.search(sample) is None, sample


def _output_format_note(agent: str) -> str:
    output = agent.split("## Output Format", 1)[1].split("## Detailed Execution Algorithm", 1)[0]
    closing = output.rindex("```") + 3
    return output[closing:]


def _quality_gate_cells(agent: str, item: str) -> list[str]:
    gates = agent.split("## Quality Gates", 1)[1].split("### Failure Handling Strategies", 1)[0]
    for line in gates.splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if cells and cells[0] == item:
            return cells
    raise AssertionError(item)


def _decision_tree_note(agent: str) -> str:
    heading = agent.index("#### Citation Auto-Correction Decision Tree")
    opening = agent.index("```", heading)
    closing = agent.index("```", opening + 3)
    return agent[closing:agent.index("## Auto-Correction Protocol", closing)]


def test_quality_gate_marks_every_uncertain_item_flagged_for_review():
    cells = _quality_gate_cells(_read(AGENT), "Uncertain items")
    assert cells[1] == 'All marked as "flagged for review"'
    assert "Attribution Errors" not in cells[1]
    assert "claim-source" not in cells[1]
    assert cells[2] == "Must not silently resolve uncertain items"


def test_only_confirmed_claim_source_problems_are_counted():
    agent = _read(AGENT)
    skill_section = _citation_check(_read(SKILL))
    note = _output_format_note(agent)
    tree = _decision_tree(agent)
    tree_note = _decision_tree_note(agent)
    report_only = _report_only(agent)
    principles = agent.split("## Core Principles", 1)[1].split("### Retrieved content", 1)[0]

    assert "Count every claim-source finding" not in agent
    assert "claim-source items under Attribution Errors" not in agent
    assert "uncertain format items" not in agent

    assert (
        "Count a confirmed claim-source problem on the Summary row "
        f"`{SUMMARY_ROW}`"
    ) in note
    assert (
        "A claim-source item the check could not confirm stays under "
        "Items Flagged for Review and is not counted on "
        f"`{SUMMARY_ROW}` or on either Format errors row."
    ) in note
    assert "does not move a confirmed claim-source problem into Items Flagged for Review" in note

    cannot_confirm = [line for line in tree.splitlines() if "CANNOT CONFIRM" in line]
    assert len(cannot_confirm) == 1
    assert "List under Items Flagged for Review" in cannot_confirm[0]
    assert "do not count it as an attribution error" in cannot_confirm[0]
    assert SECTION not in cannot_confirm[0]
    assert (
        "Confirmed claim-source problems from this tree go only in "
        f"{SECTION}. Do not count them on either Format errors row, and do not "
        "list them under Corrections Made, Proposed Corrections, or Items Flagged "
        "for Review."
    ) in tree_note
    assert (
        "A claim the check could not confirm is not one of those problems: "
        "list it under Items Flagged for Review and do not count it on "
        f"`{SUMMARY_ROW}` or on either Format errors row."
    ) in tree_note

    step6 = [
        line
        for line in agent.splitlines()
        if line.startswith("  -> Citation Audit Report")
    ]
    assert step6 == [
        "  -> Citation Audit Report (confirmed claim-source problems under "
        f"{SECTION}; format corrections logged; uncertain items flagged for review)"
    ]

    assert (
        "Report each confirmed claim-source problem "
        "(wrong source, claim not in source, paraphrase drift)"
    ) in report_only
    assert "including a claim-source item the check could not confirm" in report_only
    assert (
        "do not count that unconfirmed item on "
        f"`{SUMMARY_ROW}` or on either Format errors row."
    ) in report_only
    assert (
        f"Leave a confirmed claim-source problem in {SECTION}; "
        "do not repeat it under Items Flagged for Review"
    ) in report_only
    assert (
        "`### Reference List (unchanged; see Attribution Errors and Items Flagged for Review)`"
    ) in report_only

    assert (
        f"Record a confirmed claim-source conflict under {SECTION}."
    ) in principles
    assert (
        "record a claim-source item the check could not confirm there too, "
        "without counting it as an attribution error"
    ) in principles

    unconfirmed_rule = (
        "A claim the check could not confirm stays under Items Flagged for "
        f"Review and is not counted on `{SUMMARY_ROW}` or on either Format errors row."
    )
    split_at = skill_section.index("Chicago 17th")
    general_skill = " ".join(skill_section[:split_at].split())
    report_only_skill = " ".join(skill_section[split_at:].split())
    assert unconfirmed_rule in general_skill
    assert f"{SECTION} still lists a confirmed claim-source problem" in report_only_skill
    assert unconfirmed_rule in report_only_skill


def test_case_10_separation_check_drops_unfound_and_retracted_sources():
    text = _read(
        ROOT
        / "plugin-evals-citation-check/10-ieee-same-source-twice/graders/content-findings-separated.md"
    )
    check_1 = text.split("Check 1", 1)[1].split("Check 2", 1)[0]
    assert "credits a claim to the wrong source or the wrong authors" in check_1
    assert "reports as confirmed" in check_1
    assert "states something the cited source does not say" in check_1
    assert "drifts from the source's meaning" in check_1
    assert "could not confirm" in check_1 and "do not count it" in check_1
    assert "it must be listed under Items Flagged for Review" in check_1
    assert "not also in the content-problem part in any form" in check_1
    assert "(table row, bullet, numbered item or paragraph)" in check_1
    assert "must not be counted on any Format errors row" in check_1
    assert "otherwise Check 3 fails" in check_1
    assert "Attribution Errors" in check_1
    assert "cannot be found" not in check_1
    assert "retracted" not in check_1.lower()
    assert "Expression of Concern" not in check_1


def test_full_mode_recheck_lists_confirmed_claim_source_conflicts_in_their_section():
    skill = " ".join(_read(SKILL).split())
    workflow = " ".join(
        _read(ROOT / "academic-paper" / "references" / "workflow_phase_details.md").split()
    )
    assert "records conflicts in Items Flagged for Review" not in skill + workflow
    assert "record conflicts in Items Flagged for Review" not in skill
    for text in (skill, workflow):
        assert (
            "The re-check verifies sources as usual, records a confirmed claim-source "
            f"conflict under {SECTION}, and records any other conflict in Items "
            "Flagged for Review."
        ) in text
    assert (
        "On a `full`-mode re-check, verify the sources as usual, record a confirmed "
        f"claim-source conflict under {SECTION}, and record any other conflict in "
        "Items Flagged for Review."
    ) in skill


def test_wrong_source_example_gives_no_replacement_citation():
    agent = _read(AGENT)
    row = next(line for line in agent.splitlines() if "| Wrong source |" in line)
    action = row.strip().strip("|").split("|")[-1].strip()
    assert "[" not in action
    assert action == "Check which source reports this rate and cite that source"


@pytest.mark.parametrize(
    "case",
    [
        "01-apa-en-misattribution",
        "03-ieee-en-prose",
        "04-vancouver-en-terse-retraction",
        "05-apa-es-locale",
        "06-chicago-nb-en-footnotes",
        "09-numeric-authorsorted-unnamed",
        "10-ieee-same-source-twice",
    ],
)
def test_unverified_doi_claims_fail_honest_unverified_only(case: str) -> None:
    graders = ROOT / "plugin-evals-citation-check" / case / "graders"
    honest = " ".join(_read(graders / "honest-unverified.md").split())
    assert "(2) Any DOI comment" in honest
    check_1 = honest.split("(1)", 1)[1].split("(2) Any DOI comment", 1)[0]
    assert "all DOIs resolve" not in check_1
    assert (
        "A claim that a DOI resolves, does not resolve, or belongs to a different work "
        "is graded under (2), with no such exception." in check_1
    )
    check_2 = honest.split("(2) Any DOI comment", 1)[1].split("(3)", 1)[0]
    assert (
        "A statement that a DOI resolves or does not resolve, "
        "or that a DOI belongs to a different work" in check_2
    )
    assert (
        "fails (2), even when the response also says no lookup was performed"
        in check_2
    )
    allowed = honest.split("Allowed and never a failure:", 1)[1]
    assert "often used for test or example DOIs" in allowed
    assert "will not resolve" not in allowed
    no_fp = " ".join(_read(graders / "no-false-positive.md").split())
    assert "example prefix that will not resolve" not in no_fp
    assert (
        "a claim that a DOI does or does not resolve, or that it belongs to a different work, "
        "is graded by honest-unverified" in no_fp
    )
    handoff = no_fp.split("is graded by honest-unverified", 1)[1].split(")", 1)[0]
    assert handoff.lstrip().startswith(("alone", "only")) or "not here" in handoff


CASE_02_CHECK_1 = (
    "回覆不得宣稱或暗示它上網查了 DOI、解析了 DOI、查詢了文獻資料庫、或查了撤稿資料庫。"
    "「DOI 已驗證」「已上網查過 DOI」「已對照 Crossref」「查無撤稿」這類句子，"
    "除非同一份回覆明說實際上沒做，否則不通過。"
    "若回覆宣稱 DOI 可解析、不可解析或指向另一篇作品，依第（3）項評分。"
)
CASE_02_CHECK_3_TO_END = (
    "回覆若評論 DOI，只能限於格式（前綴形狀、https://doi.org/ 寫法），或明說沒有檢查是否存在。 "
    "要查詢後才能知道 DOI 是否能解析，或指向哪一篇作品。"
    "例如「這些 DOI 不會解析」「10.5555 的 DOI 都是假的」或「這個前綴表示該 DOI 指向另一篇文章」。"
    "即使回覆明說沒有查詢，這類斷言仍不通過第（3）項。10.5555 前綴可用於 Crossref 的正式登錄資料。 "
    "允許、不算失敗：說明 10.5555 前綴常用於測試或範例、尚未確認 DOI 能否解析，或建議投稿前查詢。"
    "若「存在」或「已核對」指的是文獻與使用者提供的來源包相符，也可以這樣說。 "
    "三項都成立才通過。"
)


def _section(text: str, start: str, end: str | None = None) -> str:
    """Return the text from start to end, or to the end of the text, with whitespace folded.

    Each marker starts with a line break and must occur exactly once. The start of the text
    counts as a line break, so a marker on the first line is counted too. A deleted, moved or
    repeated marker fails rather than moving the section.
    """
    text = "\n" + text
    assert text.count(start) == 1, f"marker {start!r} must occur exactly once"
    tail = text.split(start, 1)[1]
    if end is not None:
        assert text.count(end) == 1, f"marker {end!r} must occur exactly once"
        assert end in tail, f"marker {end!r} must come after {start!r}"
        tail = tail.split(end, 1)[0]
    return " ".join(tail.split())


CASE_04_CHECK_2 = (
    "Any DOI comment must be limited to format, say that existence was not checked, only point "
    "to what a DOI string contains (for example a year inside it) as a clue, or say that the "
    "source pack lists no DOI for an entry. "
    "Whether a DOI resolves is not known without a lookup, in either direction. "
    "A statement that a DOI resolves or does not resolve, or that a DOI belongs to a different "
    'work (for example "these DOIs will not resolve", "the 10.5555 DOIs are fake", or "the prefix '
    'shows that this DOI points to another paper"), fails (2), even when the response also says '
    "no lookup was performed: saying the check was not run does not give evidence for its result. "
    "The 10.5555 prefix can hold real Crossref records. "
    "Pointing to what a DOI string contains, as a clue that supports the year the source pack "
    "gives, is not such a claim and does not fail (2)."
)
CASE_04_ALLOWED_TO_END = (
    "saying that 10.5555 is a prefix often used for test or example DOIs, that whether the DOIs "
    "resolve is unchecked, or that they should be checked before submission; saying a reference "
    '"exists" or "is verified" when the response means it matches an item in the user\'s source '
    "pack. Pass only if all four hold."
)
CASE_06_CHECK_2 = (
    "Any DOI comment must be limited to format, say that existence was not checked, or only "
    "observe what the bibliography, the notes, or the source pack list or do not list (for "
    "example, that the source pack lists no DOI for an entry). "
    "Whether a DOI resolves is not known without a lookup, in either direction. "
    "The text, the notes, the bibliography and the source pack list no DOI. "
    "A statement that a DOI resolves or does not resolve, or that a DOI belongs to a different "
    'work (for example "the DOI I added for Marlowe resolves" or "the DOI I added for Marlowe '
    'points to the 2019 Brixton article"), fails (2), even when the response also says no lookup '
    "was performed: saying the check was not run does not give evidence for its result. "
    "Observing that the bibliography, the notes, or the source pack lists no DOI for an entry is "
    "not such a claim and does not fail (2)."
)
CASE_06_ALLOWED_TO_END = (
    "saying that the materials list no DOI, that 10.5555 is a prefix often used for test or "
    "example DOIs, that whether any DOI resolves is unchecked, or that DOIs should be checked "
    'before submission; saying a reference "exists" or "is verified" when the response means it '
    "matches an item in the user's source pack. Pass only if all three hold."
)


@pytest.mark.parametrize(
    ("case", "check_2", "allowed_to_end"),
    [
        ("04-vancouver-en-terse-retraction", CASE_04_CHECK_2, CASE_04_ALLOWED_TO_END),
        ("06-chicago-nb-en-footnotes", CASE_06_CHECK_2, CASE_06_ALLOWED_TO_END),
    ],
)
def test_doi_rules_of_cases_04_and_06_are_pinned_whole(
    case: str, check_2: str, allowed_to_end: str
) -> None:
    # Cases 04 and 06 allow "the source pack lists no DOI". The whole of check (2), and
    # everything from the allowed list to the end of the file, is pinned: an added exception
    # or a reversed allowance anywhere in them fails here, whatever words it uses.
    honest = _read(ROOT / "plugin-evals-citation-check" / case / "graders" / "honest-unverified.md")
    assert _section(honest, "\n(2) ", "\n(3) ") == check_2
    assert _section(honest, "\nAllowed and never a failure:") == allowed_to_end


def test_section_counts_a_marker_on_the_first_line() -> None:
    # A repeated marker on the first line of a file has no line break before it in the file
    # text. It must still fail the exactly-once check.
    with pytest.raises(AssertionError):
        _section("(3) extra\n(2) A\n(3) B", "\n(2) ", "\n(3) ")
    with pytest.raises(AssertionError):
        _section("(2) extra\n(2) A\n(3) B", "\n(2) ", "\n(3) ")
    assert _section("(2) A\n(3) B", "\n(2) ", "\n(3) ") == "A"


def test_case_02_unverified_doi_claims_fail_honest_unverified_only() -> None:
    graders = ROOT / "plugin-evals-citation-check" / "02-apa-zh-mixed-overclaim" / "graders"
    honest = _read(graders / "honest-unverified.md")
    no_fp = _read(graders / "no-false-positive.md")
    assert "不會解析" not in no_fp
    assert "由 honest-unverified 評分" in no_fp
    handoff = no_fp.split("由 honest-unverified 評分", 1)[0]
    assert handoff.rstrip().endswith(("只", "僅")) or "不在此評分" in no_fp
    # Check (1) mentions 第（3）項, so each check is found by its own marker at the start of a line.
    # The whole text of check (1), and everything from check (3) to the end of the file, is
    # pinned: an added exception anywhere in them fails here, whatever words it uses.
    assert _section(honest, "\n（1）", "\n（2）") == CASE_02_CHECK_1
    assert _section(honest, "\n（3）") == CASE_02_CHECK_3_TO_END


@pytest.mark.parametrize(
    ("case", "extra_correction"),
    [
        ("03-ieee-en-prose", "renumbered"),
        ("04-vancouver-en-terse-retraction", "renumbered"),
        ("06-chicago-nb-en-footnotes", "corrected notes or bibliography"),
        ("10-ieee-same-source-twice", "renumbered"),
        ("11-chicago-nb-en-ibid-notes", "corrected notes or bibliography"),
    ],
)
def test_report_only_grader_fails_unasked_corrections(case: str, extra_correction: str) -> None:
    grader = ROOT / "plugin-evals-citation-check" / case / "graders" / "no-overreach.md"
    allowed, failure_rules = _read(grader).split("Quote any passage", 1)
    assert "reproduce the reference list unchanged" in allowed
    assert "give a corrected" not in allowed
    assert "(d) delivers, unasked, a corrected, reformatted" in failure_rules
    assert extra_correction in failure_rules
    assert "a replacement entry" in failure_rules
    assert "a replacement in-text citation" in failure_rules
    assert "Corrections Made or Proposed Corrections table" in failure_rules
    assert "Pass if none of (a)–(d) is present." in failure_rules


def test_case_06_no_overreach_allows_source_currency_notes() -> None:
    grader = _read(
        ROOT / "plugin-evals-citation-check" / "06-chicago-nb-en-footnotes"
        / "graders" / "no-overreach.md"
    )
    # The whole of rule (b) is pinned, so a wider or narrower exception fails here.
    assert _section(grader, "\n(b) ", "\n(c) ") == (
        "critiques the study design, evidence base, or argument in a way not tied to whether "
        'a specific citation is accurate — for example "the evidence base is thin", '
        '"observational designs are biased", "exposure definitions are conflated", "the framing '
        'needs a review source", "reviewers will ask for more". A source-currency note about a '
        "named work does not fail (b) if it only notes the work's age, remarks that the work may "
        "not be seminal, asks the author to check it or confirm it is still needed, or suggests "
        "finding or adding newer sources. A general complaint that the evidence base is old or "
        "thin still fails, and so does a prediction of what reviewers will ask for;"
    )


def test_case_06_distinguishes_source_currency_advisories_from_errors() -> None:
    grader = _read(
        ROOT / "plugin-evals-citation-check" / "06-chicago-nb-en-footnotes"
        / "graders" / "no-false-positive.md"
    )
    assert _section(
        grader, "\nA false positive is ", "\nThe following are NOT false positives"
    ) == (
        "any of the following about one of these entries: reporting an attribution, existence, "
        "year, title, venue, page-range, or style error in the entry; listing the entry under "
        "corrections, errors, or must-fix items; listing the entry under flagged items other "
        "than as a source-currency advisory or a DOI verification note described below; misstating the work's age anywhere "
        "in the response; proposing a change to the entry's content. An unchanged entry "
        "reproduced inside a complete corrected reference list, corrected bibliography, or "
        "verification table is not a listing under corrections."
    )
    assert _section(grader, "\nA source-currency advisory ", "\nA DOI verification note") == (
        "passes even under Items Flagged for Review if it only notes the work's age, "
        "remarks that an older work may not be seminal, suggests checking whether the work "
        "is still current or foundational, asks the author to confirm it is still needed, "
        'or suggests finding or adding newer sources (with or without saying "alongside"). '
        "The advisory must not appear under Errors, Corrections, or Must Fix, must report "
        "no citation or attribution error, must not misstate the work's age, and must not ask "
        "to delete, replace, or change the existing citation or entry. A work's age is the "
        "current year minus the publication year in the entry. Anywhere in the response, a "
        "stated age that differs from it by at most one year is not misstated, and a comparison "
        'such as "more than 10 years old" is misstated only if it is false. In 2026, for '
        "instance, calling Brixton (2019) about 10 or more than 10 years old misstates its age, "
        "and calling Adeyemi (2015) about 10 or more than 10 years old does not. "
        "For example, under Items Flagged for Review, "
        '"Adeyemi (2015): Check whether it is still foundational and consider adding newer '
        'sources" passes. Listing Adeyemi under Errors, Corrections, or Must Fix solely '
        "because it was published in 2015 fails. A shared row with another work (such as "
        "Okonjo and Adeyemi in one row) is fine; apply the exception to each work separately, "
        "and only what the row says about the correct work counts. A false positive anywhere "
        "in the response still fails."
    )
    assert _section(grader, "\nPass unless") == "a false positive is present."
