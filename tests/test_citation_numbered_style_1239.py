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


def test_supported_formats_ieee_row_still_says_order_of_appearance() -> None:
    text = AGENT.read_text(encoding="utf-8")
    row = next(
        line
        for line in text.splitlines()
        if line.startswith("| **IEEE** |")
    )
    assert row == "| **IEEE** | Numbered brackets [1], in order of appearance |"
