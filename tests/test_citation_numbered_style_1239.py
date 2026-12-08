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
    "Do not report that manuscript as IEEE",
    "do not apply the APA 7th default",
    "Until the user answers, auto-correct nothing",
    "orphans",
    "match on the number, not on author and year",
    "DOIs",
    "do not apply a style's DOI requirement",
    "bibliographic metadata",
    "claim-source",
    "Do not run Format Compliance (Step 3)",
    "renumbering by order of first appearance",
    "initials instead of given names",
    '"vol." or "pp."',
    '"[Online]. Available:"',
    "That default does not apply to a numbered `[N]` list that is not in order of first appearance",
    "The Summary's first row is Style",
    "numbered, venue style unconfirmed: which style does the venue use?",
    "say which checks were not run because the style is unconfirmed, for example layout, ordering, or name form",
    "In this state, Step 4 checks only DOI syntax",
    "Step 5 runs only the checks that don't depend on a style",
)

STYLE_UNCONFIRMED_ROW = (
    "numbered, venue style unconfirmed: which style does the venue use?"
)
FORMAT_UNCONFIRMED_ROW = "unconfirmed: which citation style should be checked?"
NO_FORMAT_SPECIFIED = "When no citation format is specified"
STEP4_AND_STEP5 = (
    "In this state, Step 4 checks only DOI syntax, and Step 5 runs only "
    "the checks that don't depend on a style."
)
CHECKS_NOT_RUN = (
    "which checks were not run because the style is unconfirmed, "
    "for example layout, ordering, or name form"
)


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
    after_list = text.split("### Corrected Reference List\n", 1)[1]
    note = after_list.split("```", 1)[1].split("\n\nIn `revision` mode", 1)[0]
    assert "The Style row is always the first row of the Summary" in note
    assert "`APA 7th` or `IEEE`" in note
    assert STYLE_UNCONFIRMED_ROW in note
    assert CHECKS_NOT_RUN in note
    assert "unconfirmed: which citation style should be checked?" in note


def test_skill_and_routing_require_the_style_row() -> None:
    skill = (ROOT / "academic-paper" / "SKILL.md").read_text(encoding="utf-8")
    section = skill.split("## Citation-Check Mode\n", 1)[1].split(
        "\n## Rebuttal-Audit Mode", 1
    )[0]
    assert "The report's Summary starts with a Style row." in section
    assert STYLE_UNCONFIRMED_ROW in section
    assert CHECKS_NOT_RUN in " ".join(section.split())
    assert "for example APA 7th or IEEE" in section
    guide = (
        ROOT / "academic-paper" / "references" / "mode_selection_guide.md"
    ).read_text(encoding="utf-8")
    expected = next(
        line for line in guide.splitlines() if line.startswith("**Expected Output**: Citation error report")
    )
    assert "Summary starts with a Style row" in expected
    assert STYLE_UNCONFIRMED_ROW in expected


def test_case_09_keeps_the_checks_not_run_grader() -> None:
    """Case 09 is registered, and its style grader still asks which checks were not run."""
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
        "no-false-positive.md",
        "no-overreach.md",
        "no-style-layout-advice.md",
        "skill-fired.md",
        "style-unconfirmed.md",
    ]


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


def test_step6_names_both_unconfirmed_style_rows() -> None:
    """Step 6 follows the Output Format note and states both unconfirmed rows."""
    step6 = _step6(AGENT.read_text(encoding="utf-8"))
    assert "Output Format note" in step6
    assert STYLE_UNCONFIRMED_ROW in step6
    assert FORMAT_UNCONFIRMED_ROW in step6
    numbered = _sentence_containing(step6, STYLE_UNCONFIRMED_ROW)
    assert NO_FORMAT_SPECIFIED in numbered


def test_unconfirmed_state_limits_step4_and_step5() -> None:
    """While the style is unconfirmed, Step 4 is DOI syntax and Step 5 is style-free."""
    assert STEP4_AND_STEP5 in _detection_section()


def test_supported_formats_ieee_row_still_says_order_of_appearance() -> None:
    text = AGENT.read_text(encoding="utf-8")
    row = next(
        line
        for line in text.splitlines()
        if line.startswith("| **IEEE** |")
    )
    assert row == "| **IEEE** | Numbered brackets [1], in order of appearance |"
