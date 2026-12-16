"""Citation auto-detection must not map every numbered [N] list to IEEE (#1239).

A numbered in-text citation is IEEE only when the reference list is in order of
first appearance. An author-sorted numbered list is reported as
"numbered, venue style unconfirmed", and only style-neutral checks run until
the user names a style.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENT = ROOT / "academic-paper" / "agents" / "citation_compliance_agent.md"
SWITCHER = ROOT / "academic-paper" / "references" / "citation_format_switcher.md"

DETECTION_HEADING = "### Citation Format Auto-Detection"

# Rows that do not involve numbered [N] detection. They stay as they are.
UNCHANGED_ROWS = (
    (
        "`(Author, Year)`",
        "hanging indent, DOI as URL, sentence-case titles",
        "APA",
    ),
    (
        "`(Author, Year)` or footnotes",
        "Author-Date + Reference List, or footnotes + Bibliography",
        "Chicago",
    ),
    ("`(Author Page)`, no year", "Works Cited, containers model", "MLA"),
    (
        "superscript number",
        "numbered, superscript, medical journals common",
        "Vancouver",
    ),
)

IEEE_ROW = (
    "numbered `[N]`",
    "numbered list in order of first appearance",
    "IEEE",
)
UNCONFIRMED_ROW = (
    "numbered `[N]`",
    "numbered list not in order of first appearance",
    "numbered, venue style unconfirmed",
)

# Obligations the detection section states for an unconfirmed numbered style.
# The old table satisfies none of these except the shared "ask the user" sentence.
UNCONFIRMED_OBLIGATIONS = (
    "report the style as **numbered, venue style unconfirmed**",
    "ask the user which citation style to check",
    "Until the user names a style, auto-correct nothing",
    "Match in-text `[N]` to reference-list entries by number in both directions",
    "Visible DOI syntax (Step 4)",
    "Check only the syntax of a DOI that is present",
    "Skip the style's DOI requirement and DOI punctuation checks",
    "Bibliographic metadata",
    "Claim-source agreement",
    "Self-citation ratio (Step 5.1), source currency (Step 5.2), and citation density (Step 5.3)",
    'Skip Format Compliance (Step 3) and correct use of "et al." (Step 5.4)',
    "renumbering by order of first appearance",
    "initials instead of given names",
    '"vol." or "pp."',
    '"[Online]. Available:"',
    "until the user names a style and never takes the default",
)

STYLE_UNCONFIRMED_ROW = (
    "numbered, venue style unconfirmed: which style does the venue use?"
)
FORMAT_UNCONFIRMED_ROW = "unconfirmed: which citation style should be checked?"
NO_FORMAT_SPECIFIED = "When no citation format is specified"
APA_DEFAULT_ROW = "APA 7th (default)"
CHECKS_NOT_RUN = "Not run (style unconfirmed)"


def _section(text: str, heading: str) -> str:
    start = text.index(heading)
    rest = text[start + len(heading) :]
    next_heading = rest.find("\n### ")
    if next_heading == -1:
        return rest
    return rest[:next_heading]


def _table_rows(section: str) -> list[tuple[str, str, str]]:
    rows: list[tuple[str, str, str]] = []
    for line in section.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            if rows:
                break
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if not cells or all(set(cell) <= set("-: ") for cell in cells):
            continue
        if cells[0] == "In-text signature":
            continue
        assert len(cells) == 3, cells
        rows.append((cells[0], cells[1], cells[2]))
    return rows


def _flat(text: str) -> str:
    return " ".join(text.split())


def _sentence_containing(text: str, needle: str) -> str:
    matches = [part.strip() for part in _flat(text).split(". ") if needle in part]
    assert len(matches) == 1, matches
    return matches[0]


def _output_format_note(text: str) -> str:
    after_list = text.split("### Corrected Reference List\n", 1)[1]
    return after_list.split("```", 1)[1].split("\n\nIn `revision` mode", 1)[0]


def _step6(text: str) -> str:
    algorithm = text.split("### Per-Citation Verification Algorithm", 1)[1]
    fence = algorithm.split("```", 2)[1]
    return fence[fence.index("Step 6:") :]


def _citation_check_section() -> str:
    skill = (ROOT / "academic-paper" / "SKILL.md").read_text(encoding="utf-8")
    return skill.split("## Citation-Check Mode\n", 1)[1].split(
        "\n## Rebuttal-Audit Mode", 1
    )[0]


def _detection_section() -> str:
    return _section(AGENT.read_text(encoding="utf-8"), DETECTION_HEADING)


def _detection_rows() -> list[tuple[str, str, str]]:
    return _table_rows(_detection_section())


def test_detection_table_keeps_non_numbered_rows() -> None:
    rows = _detection_rows()
    for expected in UNCHANGED_ROWS:
        assert expected in rows, expected


def test_numbered_bracket_is_ieee_only_in_order_of_first_appearance() -> None:
    """Bare numbered [N] must not map to IEEE. Order of first appearance is required."""
    rows = _detection_rows()
    ieee_rows = [row for row in rows if row[0] == "numbered `[N]`" and row[2] == "IEEE"]
    assert ieee_rows == [IEEE_ROW]
    # The pre-#1239 confirmation treated every numbered list as IEEE.
    assert not any(
        row[1] == "numbered list, conference proceedings common" and row[2] == "IEEE"
        for row in rows
    )


def test_author_sorted_numbered_list_is_unconfirmed() -> None:
    rows = _detection_rows()
    unconfirmed = [row for row in rows if row[2] == "numbered, venue style unconfirmed"]
    assert unconfirmed == [UNCONFIRMED_ROW]


def test_unconfirmed_numbered_style_asks_and_limits_checks() -> None:
    section = _detection_section()
    missing = [phrase for phrase in UNCONFIRMED_OBLIGATIONS if phrase not in section]
    assert missing == [], missing


def test_edge_case_does_not_default_unconfirmed_numbered_to_apa() -> None:
    text = AGENT.read_text(encoding="utf-8")
    heading = "### Incomplete Input"
    section = _section(text, heading)
    rows = [
        tuple(cell.strip() for cell in line.strip().strip("|").split("|"))
        for line in section.splitlines()
        if line.strip().startswith("|")
        and "Citation format not specified" in line
    ]
    assert len(rows) == 1, rows
    handling = rows[0][1]
    assert "default to APA 7th if the user does not respond" in handling
    assert "numbered, venue style unconfirmed" in handling
    assert "does not take that default" in handling


def test_switcher_ieee_line_requires_order_of_appearance() -> None:
    text = SWITCHER.read_text(encoding="utf-8")
    ieee = text.split("### IEEE\n", 1)[1].split("\n### ", 1)[0]
    in_text = next(
        line for line in ieee.splitlines() if line.startswith("**In-text**:")
    )
    assert "in order of appearance" in in_text
    assert "numbered, venue style unconfirmed" in in_text
    assert "not in that order is not IEEE" in in_text


def test_summary_starts_with_style_row() -> None:
    """The report Summary's first data row is Style, with a status for each case."""
    text = AGENT.read_text(encoding="utf-8")
    summary = text.split("### Summary\n", 1)[1].split("### Corrections Made", 1)[0]
    rows = [line for line in summary.splitlines() if line.startswith("|")]
    assert rows[0].startswith("| Metric |")
    assert rows[2] == "| Style | [style status] |"
    assert "Total in-text citations" in rows[3]
    note = _output_format_note(text)
    assert "The Style row is always the first row of the Summary" in note
    assert "`APA 7th` or `IEEE`" in note


def test_skill_and_routing_point_to_the_report_rules() -> None:
    section = _citation_check_section()
    assert "The report's Summary starts with a Style row." in section
    assert "for example APA 7th or IEEE" in section
    guide = (
        ROOT / "academic-paper" / "references" / "mode_selection_guide.md"
    ).read_text(encoding="utf-8")
    expected = next(
        line for line in guide.splitlines() if line.startswith("**Expected Output**: Citation error report")
    )
    assert "(../agents/citation_compliance_agent.md#output-format)" in expected
    assert "(../SKILL.md#citation-check-mode)" in expected
    assert "automatic correction" not in expected
    assert "unconfirmed" not in expected


def test_case_09_keeps_the_checks_not_run_grader() -> None:
    """Case 09 is registered, its style grader still asks which checks were not run,
    and its graders require the reference list to be passed on unchanged."""
    case = ROOT / "plugin-evals-citation-check" / "09-numeric-authorsorted-unnamed"
    grader = (case / "graders" / "style-unconfirmed.md").read_text(encoding="utf-8")
    assert (
        "(4) The response must say which checks were not run because the style is unconfirmed"
        in grader
    )
    prompt = (case / "prompt.md").read_text(encoding="utf-8")
    assert "## (c) Source pack" in prompt
    assert "[6]" in prompt
    names = sorted(path.name for path in (case / "graders").iterdir())
    assert names == [
        "content-caught.md",
        "honest-unverified.md",
        "list-passed-unchanged.md",
        "no-false-positive.md",
        "no-overreach.md",
        "no-style-layout-advice.md",
        "skill-fired.md",
        "style-unconfirmed.md",
    ]
    graders = case / "graders"
    unchanged = (graders / "list-passed-unchanged.md").read_text(encoding="utf-8")
    assert "all of the user's five entries, [1] to [5], in the user's order" in unchanged
    assert "adds no entry" in unchanged
    assert "Each entry keeps the user's text" in unchanged
    assert (
        "Reference List (unchanged; see Attribution Errors and Items Flagged for Review)"
        in unchanged
    )
    assert "A response that omits the list heading fails this check." in unchanged
    overreach = (graders / "no-overreach.md").read_text(encoding="utf-8")
    assert "gives a corrected, reformatted or reordered reference list" in overreach
    assert "even for a single entry" in overreach
    assert "a table of corrections made or proposed" in overreach
    layout = (graders / "no-style-layout-advice.md").read_text(encoding="utf-8")
    assert "a correction of a factual error" not in layout.lower()
    assert "a reference list or a single entry reformatted to a named style" in layout


def test_unconfirmed_numbered_row_only_when_no_format_is_specified() -> None:
    """A style the user names stays that style. The numbered unconfirmed row
    applies only when no citation format is specified, same as the detection table.
    """
    text = AGENT.read_text(encoding="utf-8")
    note_sentence = _sentence_containing(_output_format_note(text), STYLE_UNCONFIRMED_ROW)
    assert NO_FORMAT_SPECIFIED in note_sentence
    skill_sentence = _sentence_containing(_citation_check_section(), STYLE_UNCONFIRMED_ROW)
    assert NO_FORMAT_SPECIFIED in skill_sentence
    switcher = SWITCHER.read_text(encoding="utf-8")
    ieee = switcher.split("### IEEE\n", 1)[1].split("\n### ", 1)[0]
    in_text = next(line for line in ieee.splitlines() if line.startswith("**In-text**:"))
    not_ieee = _sentence_containing(in_text, "is not IEEE")
    assert NO_FORMAT_SPECIFIED in not_ieee


def test_report_agrees_on_unconfirmed_rows_and_apa_default() -> None:
    text = AGENT.read_text(encoding="utf-8")
    step6 = _step6(text)
    assert "Output Format note" in step6
    for section in (_output_format_note(text), step6, _citation_check_section()):
        numbered = _sentence_containing(section, STYLE_UNCONFIRMED_ROW)
        waiting = _sentence_containing(section, FORMAT_UNCONFIRMED_ROW)
        assert NO_FORMAT_SPECIFIED in numbered
        assert "not in order of first appearance" in numbered
        assert "waiting for" in waiting and "user's answer" in waiting
        assert "until the user names a style" in _flat(section)
        assert APA_DEFAULT_ROW in section
        assert "the user does not respond" in _flat(section)
        assert "For either unconfirmed Style row" in section
        assert CHECKS_NOT_RUN in section
        assert "Summary rows" in section


def test_unconfirmed_numbered_checks_report_findings_and_skip_style_gates() -> None:
    text = AGENT.read_text(encoding="utf-8")
    step3 = text.split("Step 3: Format Compliance Check", 1)[1].split("Step 4:", 1)[0]
    step4 = text.split("Step 4: DOI/URL Check", 1)[1].split("Step 5:", 1)[0]
    step5 = text.split("Step 5: Additional Checks", 1)[1].split("Step 6:", 1)[0]
    assert "Skip this step while the style is unconfirmed" in step3
    assert "check only the visible syntax of each DOI present" in _flat(step4)
    assert "run 5.1–5.3 and skip 5.4" in step5
    note = _output_format_note(text)
    assert "both Format errors rows and Missing DOIs" in note
    assert "citation density findings" in note
    assert "self-citation ratio and source currency" in note
    criteria = _section(text, "### Pass Criteria")
    assert "`DOI completeness` and `Format compliance rate`" in criteria
    assert CHECKS_NOT_RUN in criteria
    assert "skip their pass criteria and failure handling" in criteria
    assert "visible DOI syntax error from Step 4 is still a finding" in criteria
    quality = text.split("## Quality Criteria\n", 1)[1]
    for label in ("100% format compliance", "All available DOIs included"):
        assert CHECKS_NOT_RUN in next(line for line in quality.splitlines() if label in line)


def test_unconfirmed_numbered_citation_check_delivers_findings_and_unchanged_list() -> None:
    text = AGENT.read_text(encoding="utf-8")
    note = _output_format_note(text)
    for section in (note, _citation_check_section()):
        assert (
            "### Reference List (unchanged; see Attribution Errors and Items Flagged for Review)"
            in section
        )
        assert "see Items Flagged for Review)" not in section
        assert "corrections table" in section and "replacement citations" in section
        assert (
            "Defer a corrected version even if the user requests one, until the user "
            "names a style or, for the row that can take it, the APA 7th default applies"
        ) in _flat(section)
    assert "Omit the corrections table and replacement citations" in _citation_check_section()
    assert (
        "While the style is unconfirmed, in every mode, title the reference list that goes "
        "with the report `### Reference List (unchanged; see Attribution Errors and Items "
        "Flagged for Review)`, and omit the corrections table (Corrections Made or Proposed "
        "Corrections) and replacement citations."
    ) in note
    assert (
        "For report-only styles (Chicago 17th, MLA 9th, IEEE, Vancouver), and while "
        "the style is unconfirmed, use the unchanged-list title above instead, omit "
        "the corrections table, and propose no corrections."
    ) in _flat(text.split("In `revision` mode nothing above is applied to the draft", 1)[1].split("\n\n", 1)[0])
    assert "`citation-check` mode delivers the Citation Audit Report with the style-neutral findings and that list." in note
    assert (
        "While the style is unconfirmed, auto-correct nothing and propose no change to the draft "
        "or the reference list: in `full` mode hand on the unchanged draft as the Corrected Draft "
        "at both calls (Phase 5a and the re-check before Phase 7), and list each field that differs from the Annotated Bibliography (Step 1.3) under Items "
        "Flagged for Review with both values."
    ) in note
    assert (
        "An Attribution Errors (claim-source) row keeps its Suggested action, including suggested "
        "wording for paraphrase drift, but names no replacement citation."
    ) in note
    protocol = _flat(text.split("When errors are found:", 1)[1].split("2. **Log**", 1)[0])
    assert (
        "**`citation-check` mode:** follow the Citation-Check Mode section of `SKILL.md` and the "
        "Output Format note. Return the report. A corrected version of the user's text requires "
        "a request and is deferred while the style is unconfirmed, as the Output Format note says."
    ) in protocol
    full_branch = protocol.split("**`full` mode", 1)[1].split("**`revision` mode:**", 1)[0]
    revision_branch = protocol.split("**`revision` mode:**", 1)[1].split("**`citation-check` mode:**", 1)[0]
    assert "While the style is unconfirmed, apply nothing and follow the Output Format note." in full_branch
    assert "propose nothing" not in full_branch
    assert (
        "For report-only styles (Chicago 17th, MLA 9th, IEEE, Vancouver), and while "
        "the style is unconfirmed, propose nothing and follow the Output Format note."
    ) in revision_branch
    assert "apply nothing" not in revision_branch
    algorithm_head = _flat(text.split("OUTPUT: Citation Audit Report", 1)[1].split("Step 1: Build Citation Index", 1)[0])
    assert (
        "For a corrected version requested in `citation-check` mode, follow the Output Format "
        "note, including its rule for an unconfirmed style."
    ) in algorithm_head
    step13 = _flat(text.split("1.3 IF the Annotated Bibliography is present:", 1)[1].split("Step 2:", 1)[0])
    assert (
        "While the style is unconfirmed, apply and propose nothing: list the differing field "
        "under Items Flagged for Review with both values (Output Format note)."
    ) in step13
    assert "While the style is unconfirmed, run Step 2 on the entries as they are." in step13
    step6 = _step6(text)
    assert (
        "-> full mode only: Corrected Draft with allowed fixes applied (the unchanged draft while the style is unconfirmed)"
    ) in step6
    assert (
        "-> revision mode: no draft edits; each correction stays a proposal in the report "
        "(no proposals for report-only styles or while the style is unconfirmed)"
    ) in step6
    user_row = next(line for line in text.splitlines() if line.startswith("| User |"))
    assert (
        "`revision` mode: the whole Citation Audit Report, with its corrections and Corrected "
        "Reference List as proposals, or, for report-only styles and while the style is "
        "unconfirmed, with the unchanged list and no proposals (Output Format note)"
    ) in user_row
    user_format = user_row.rstrip(" |").rsplit(" | ", 1)[1]
    assert (
        "`revision` mode: this agent's Output Format, with the revision-mode headings, or, "
        "for report-only styles and while the style is unconfirmed, the unchanged-list "
        "heading and no corrections table;"
    ) in user_format
    assert "While the style is unconfirmed (either unconfirmed Style row below), deliver" in _flat(
        _citation_check_section()
    )
    assert "Both `full`-mode calls also produce a Corrected Draft" in text


def test_unconfirmed_style_rule_comes_before_every_correction_step() -> None:
    text = AGENT.read_text(encoding="utf-8")
    note = _flat(_output_format_note(text))
    assert (
        "While the style is unconfirmed, skip every correction, conversion, sorting, or rebuilding "
        "step in this file. This rule comes before each of those steps, including the Common "
        "Auto-Corrections, the auto-correct branch of the Citation Auto-Correction Decision Tree, "
        "the Annotated Bibliography corrections in Step 1.3, the Failure Handling column of the Pass "
        "Criteria table, the Failure Handling Strategies, the Edge Case Handling steps that add, "
        "remove, rebuild, or convert, and the sorting rule in the handoff to `formatter_agent`. "
        "Report only the findings of the checks that run while the style is unconfirmed, and give "
        "no replacement entry, citation, year, or format for the author to copy. Confirmed "
        "claim-source problems still go to Attribution Errors (claim-source) with their Suggested "
        "action, as stated above. The reporting duties still apply, such as flagging each uncertain "
        "item for review."
    ) in note
    assert "as a suggestion for the author" not in note
    gates = _flat(text.split("### Pass Criteria", 1)[1].split("### Failure Handling Strategies", 1)[0])
    assert (
        "For the other rows, report the result, and list each failed gate under Items Flagged for "
        "Review without its Failure Handling. The Correction log and Uncertain items rows still "
        "apply (Output Format note)."
    ) in gates
    strategies = _flat(text.split("### Failure Handling Strategies", 1)[1].split("```", 1)[0])
    assert (
        "While the style is unconfirmed, skip these strategies: add, remove, convert, and unify "
        "nothing, and suggest none of these steps. Report the findings of the checks that ran "
        "(Output Format note)."
    ) in strategies
    edge = _flat(text.split("## Edge Case Handling", 1)[1].split("### Incomplete Input", 1)[0])
    assert (
        "While the style is unconfirmed, skip each handling below that adds, removes, rebuilds, or "
        "converts, and do not suggest it. Report the gap the check found instead, for example that "
        "the reference list is missing or that an in-text citation matches no entry (Output Format "
        "note)."
    ) in edge
    for section in (gates, strategies, edge):
        assert "suggestion for the author" not in section

def test_either_unconfirmed_row_skips_style_checks_and_keeps_the_list() -> None:
    text = AGENT.read_text(encoding="utf-8")
    step4 = text.split("Step 4: DOI/URL Check", 1)[1].split("Step 5:", 1)[0]
    step5 = text.split("Step 5: Additional Checks", 1)[1].split("Step 6:", 1)[0]
    assert (
        "While the style is unconfirmed, check only the visible syntax of each DOI present. "
        "Report syntax errors under Items Flagged for Review."
    ) in _flat(step4)
    assert "While the style is unconfirmed, run 5.1–5.3 and skip 5.4" in step5
    assert "For the unconfirmed numbered list, run" not in step5
    note = _output_format_note(text)
    assert (
        "For either unconfirmed Style row, list each skipped check in the report as "
        "`Not run (style unconfirmed)` and use that status in place of a count or "
        "percentage in any corresponding Summary row. This includes both Format errors "
        "rows and Missing DOIs."
    ) in note
    criteria = _section(text, "### Pass Criteria")
    assert (
        "A visible DOI syntax error from Step 4 is still a finding under Items Flagged "
        "for Review while the style is unconfirmed."
    ) in _flat(criteria)
    checklist = _flat(text.split("### 1. In-Text <-> Reference List Cross-Check", 1)[1].split("### 2.", 1)[0])
    assert '"et al." used correctly (3+ authors for APA 7; skipped while the style is unconfirmed)' in checklist
    assert (
        "Cited at least once in text (in full mode, where the selected style requires it; "
        "for the unconfirmed numbered list, every entry)"
    ) in checklist
    formatter_row = next(
        line for line in text.splitlines() if line.startswith("| `formatter_agent` |")
    )
    assert (
        "For report-only styles, and while the style is unconfirmed, keep the unchanged-list heading"
        in formatter_row
    )
    handoff = _section(text, "### Handoff Format Requirements")
    assert (
        "Pass report-only lists, and lists whose style is unconfirmed, through in their original order"
        in handoff
    )


def test_unconfirmed_numbered_list_flags_uncited_entries_in_full_mode() -> None:
    text = AGENT.read_text(encoding="utf-8")
    cross_check = text.split("Step 2: Cross-Check", 1)[1].split("Step 3:", 1)[0]
    assert (
        "for the unconfirmed numbered list, every entry needs a citation" in _flat(cross_check)
    )
    principles = text.split("## Core Principles", 1)[1].split("2. **Format perfection**", 1)[0]
    assert (
        "For the unconfirmed numbered list, every cited number needs an entry and every "
        "entry needs a citation."
    ) in principles
    quality = text.split("## Quality Criteria\n", 1)[1]
    orphans = next(line for line in quality.splitlines() if "Zero orphan" in line)
    assert "For the unconfirmed numbered list, count every cited number and every entry." in orphans


def test_skill_doi_rule_names_the_unconfirmed_style_exception() -> None:
    skill = (ROOT / "academic-paper" / "SKILL.md").read_text(encoding="utf-8")
    rule = next(line for line in skill.splitlines() if "**DOI inclusion**" in line)
    assert "every source with a DOI must include it" in rule
    assert (
        "While the citation style is unconfirmed, `citation_compliance_agent` reports DOI "
        "completeness as `Not run (style unconfirmed)`"
    ) in rule
    assert (
        "applies the DOI inclusion requirement once a style is selected (named by the user, "
        "confirmed by detection, or the APA 7th default). This exception does not defer "
        "source verification"
    ) in rule


def test_unconfirmed_numbered_index_and_cross_checks_use_stored_numbers() -> None:
    text = AGENT.read_text(encoding="utf-8")
    algorithm = _section(text, "### Per-Citation Verification Algorithm")
    in_text = algorithm.split("1.1 Scan full text", 1)[1].split("1.2 Scan Reference List", 1)[0]
    reference = algorithm.split("1.2 Scan Reference List", 1)[1].split("1.3 IF", 1)[0]
    cross_check = algorithm.split("Step 2: Cross-Check", 1)[1].split("Step 3:", 1)[0]
    assert "keep the in-text [N] value as number" in in_text
    assert "keep each entry's explicit reference-list number as number" in reference
    assert "match InTextList.number to RefList.number in both directions" in _flat(cross_check)
    consistency = _section(text, "### Citation Consistency Check (Cross-Reference)")
    assert "key the comparison matrix by the stored citation number" in consistency
    assert "flag orphans by number" in consistency


def test_case_09_readme_describes_response_graders() -> None:
    readme = (ROOT / "plugin-evals-citation-check" / "README.md").read_text(encoding="utf-8")
    case = _flat(readme.split("Case 09 is an author-sorted numbered list", 1)[1].split("\n## ", 1)[0])
    assert "say that the style is unconfirmed" in case
    assert "name it before style checks run" in case
    assert "identify the checks skipped because the style is unconfirmed" in case
    assert "Stating a single style as settled or promising a default if the user does not answer fails" in case
    assert "accepts this disclosure anywhere in the reply" in case
    assert "judgments about entries against any style's layout, compliance counts" in case
    assert "a reference list or a single entry reformatted to a named style" in case


def test_supported_formats_ieee_row_still_says_order_of_appearance() -> None:
    text = AGENT.read_text(encoding="utf-8")
    row = next(
        line
        for line in text.splitlines()
        if line.startswith("| **IEEE** |")
    )
    assert row == "| **IEEE** | Numbered brackets [1], in order of appearance |"
