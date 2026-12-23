"""Pin year placement, IEEE/Vancouver conversion, APA template notes, the
element check, and blind-review section completeness (#1187), and the CRediT and
DOI checklist items (#1184 items 9 and 12)."""

from __future__ import annotations

import pytest

from tests.test_formatter_1071 import FORMATTER, _rows_with_first_cell

YEAR_POSITION_CELLS = (
    (
        "Chicago (Notes-Bib)",
        "After publisher (book); after volume and issue (journal article)",
    ),
    (
        "IEEE",
        "After pages, before DOI (journal); after publisher (book)",
    ),
    (
        "Vancouver",
        "After journal title (journal article); after publisher (book)",
    ),
)

DOI_EXCEPTION = (
    "except where the target style or journal leaves the DOI out of the reference list"
)
IEEE_VANCOUVER_PARAGRAPH = (
    "When converting between IEEE and Vancouver in either direction, keep "
    "the existing reference numbers and list the entries in numeric order. "
    "Format the in-text citations and reference-list entries in the target "
    "style. "
    "Use [Number] for IEEE, with grouped forms [1], [2] and [1]–[3], and "
    "(Number) for Vancouver, with grouped forms (1, 2) and (1–3). In `full` "
    "mode, keep a citation verbatim when a reported incoming mismatch "
    "requires it, and keep any reported uncited-entry warning in the Output "
    "Package. If the incoming numbers do not follow the order of first "
    "appearance, renumber by first appearance (in `full` mode, uncited "
    "entries after cited ones), never give a different work a number that a "
    "citation kept verbatim shows or covers in a range (where LaTeX numbers "
    "the list, report each such clash instead), and keep every citation linked "
    "to the same entry."
)

SCOPED_NUMBERED_HEADINGS = (
    "When converting from APA 7, Chicago, or MLA 9 **to** numbered formats:",
    "When converting **from** numbered formats to APA 7, Chicago, or MLA 9:",
)

OLD_UNSCOPED_NUMBERED_HEADINGS = (
    "When converting **to** numbered formats:",
    "When converting **from** numbered formats:",
)

SCOPED_CONVERSION_BULLETS = (
    "- Replace author-year citations, MLA 9 author-page citations, and "
    "the citations in Chicago Notes-Bibliography footnotes with [Number] "
    "for IEEE and (Number) for Vancouver. Keep a page number or other "
    "locator with the number in the target style's form (IEEE `[1, p. 47]`). "
    "In `full` mode, retain verbatim a citation that a reported incoming "
    "mismatch names and that cannot be numbered without changing its "
    "content. If the footnote retains other text or a verbatim citation, "
    "convert the citations that can be numbered inside the note and keep "
    "the note and its marker. Only when the note held nothing but citations "
    "that were converted, move those citations into the text and remove the "
    "note and its marker.",
    "- Convert to author-year, MLA 9 author-page, or Chicago "
    "Notes-Bibliography footnote format as required",
)

LATEX_BIBLATEX_LINE = (
    r"\usepackage[style=apa,backend=biber,natbib=true]{biblatex} % APA example. "
    r"Keep natbib=true for \citep and \citet when selecting another "
    "biblatex style or loading a style package such as biblatex-chicago."
)

PANDOC_CSL_EXAMPLE = """\
# APA example. Set --csl to the CSL file for the target style.
pandoc paper.md -o paper.docx \\
  --reference-doc=template.docx \\
  --citeproc \\
  --bibliography=references.bib \\
  --csl=apa-7th.csl
"""

ELEMENT_CHECK = (
    "  - Element check: compare the extracted elements with the intermediate "
    "representation. Preserve every extracted value there, including all "
    "supplied author names when the target style truncates the rendered list. "
    "Verify that the rendered entry shows every element that the input "
    "supplies and that the target style, including an applicable journal "
    "requirement, shows. Allow only the omissions that rule requires (such "
    "as `et al.` past its author limit)."
)

CONTENT_INTEGRITY_SECTIONS = (
    "- [ ] All sections present and complete except, in the blind-review "
    "version only, author information removed as directed by the Author "
    "Information step."
)

PREOUTPUT_SECTIONS = (
    "□ All sections exist and are complete (compare with Draft section by "
    "section) except, in the blind-review version only, author information "
    "removed as directed by the Author Information step."
)


def _section(text: str, start: str, end: str) -> str:
    return text.split(start, 1)[1].split(end, 1)[0]


def _paragraphs(text: str) -> list[str]:
    return [block.strip("\n") for block in text.split("\n\n") if block.strip()]


def _markdown_cells(line: str) -> list[str]:
    cells = [cell.strip() for cell in line.split("|")]
    if cells and cells[0] == "":
        cells = cells[1:]
    if cells and cells[-1] == "":
        cells = cells[:-1]
    return cells


@pytest.mark.parametrize(("column", "expected"), YEAR_POSITION_CELLS)
def test_year_position_cell(column: str, expected: str) -> None:
    text = FORMATTER.read_text(encoding="utf-8")
    features = _section(text, "### Format-Specific Features\n", "\n### ")
    rows = _rows_with_first_cell(features, "Year position")
    assert len(rows) == 1
    header = _markdown_cells(
        next(line for line in features.splitlines() if line.startswith("|"))
    )
    cells = _markdown_cells(rows[0])
    assert cells[header.index(column)] == expected


def test_ieee_vancouver_keeps_numbers_and_order() -> None:
    text = FORMATTER.read_text(encoding="utf-8")
    section = _section(
        text,
        "### Handling Numbered References (IEEE / Vancouver)\n",
        "\n### ",
    )
    matches = [
        paragraph
        for paragraph in _paragraphs(section)
        if paragraph == IEEE_VANCOUVER_PARAGRAPH
    ]
    assert matches == [IEEE_VANCOUVER_PARAGRAPH]
    for heading in SCOPED_NUMBERED_HEADINGS:
        assert section.count(heading) == 1
    for heading in OLD_UNSCOPED_NUMBERED_HEADINGS:
        assert section.count(heading) == 0
    for bullet in SCOPED_CONVERSION_BULLETS:
        assert section.count(bullet) == 1


def test_latex_template_marks_apa_biblatex_example() -> None:
    text = FORMATTER.read_text(encoding="utf-8")
    after = text.split("**LaTeX document structure template**:\n", 1)[1]
    block = after.split("```latex\n", 1)[1].split("\n```", 1)[0]
    lines = [
        line
        for line in block.splitlines()
        if line.startswith(r"\usepackage[style=apa,backend=biber,natbib=true]{biblatex}")
    ]
    assert lines == [LATEX_BIBLATEX_LINE]


def test_pandoc_commands_mark_apa_csl_example() -> None:
    text = FORMATTER.read_text(encoding="utf-8")
    commands = _section(text, "**Pandoc conversion commands**:\n", "\n**")
    block = commands.split("```bash\n", 1)[1].split("\n```", 1)[0]
    assert PANDOC_CSL_EXAMPLE in block + "\n"
    comment = "# APA example. Set --csl to the CSL file for the target style."
    comment_at = block.index(comment)
    command_at = block.index("pandoc paper.md -o paper.docx \\\n", comment_at)
    between = block[comment_at + len(comment) : command_at]
    assert between == "\n"
    command = block[command_at:].split("\n\n", 1)[0]
    assert "--csl=apa-7th.csl" in command
    assert command.endswith("--csl=apa-7th.csl")


def test_step4_element_check_preserves_extracted_authors() -> None:
    text = FORMATTER.read_text(encoding="utf-8")
    step_4 = _section(text, "Step 4: Verification\n", "\n```")
    lines = [line for line in step_4.splitlines() if "- Element check:" in line]
    assert len(lines) == 1
    assert lines[0] == ELEMENT_CHECK


def test_content_integrity_allows_blind_review_section_removal() -> None:
    text = FORMATTER.read_text(encoding="utf-8")
    section = _section(text, "### Content Integrity\n", "\n### ")
    lines = [
        line for line in section.splitlines() if line.startswith("- [ ] All sections")
    ]
    assert len(lines) == 1
    assert lines[0] == CONTENT_INTEGRITY_SECTIONS


def test_preoutput_checklist_allows_blind_review_section_removal() -> None:
    text = FORMATTER.read_text(encoding="utf-8")
    section = _section(text, "=== Content Integrity ===\n", "\n=== ")
    lines = [
        line for line in section.splitlines() if line.startswith("□ All sections")
    ]
    assert len(lines) == 1
    assert lines[0] == PREOUTPUT_SECTIONS


@pytest.mark.parametrize(
    ("start", "end", "item"),
    [
        pytest.param(
            "### Required Elements\n",
            "\n## ",
            "- [ ] CRediT author contribution statement included",
            id="final-quality-checklist",
        ),
        pytest.param(
            "=== Submission Package ===\n",
            "\n```",
            "□ CRediT Statement present",
            id="pre-output-checklist",
        ),
    ],
)
def test_credit_items_agree_and_leave_the_blind_version_out(
    start: str, end: str, item: str
) -> None:
    section = _section(FORMATTER.read_text(encoding="utf-8"), start, end)
    lines = [line for line in section.splitlines() if "CRediT" in line]
    assert lines == [
        item + " (if multi-author or the journal requires it); left out of the "
        "blind-review version"
    ]


@pytest.mark.parametrize(
    ("start", "end", "item"),
    [
        pytest.param(
            "### Verification Checklist\n",
            "\n---\n",
            "- [ ] All DOIs preserved",
            id="conversion-checklist",
        ),
        pytest.param(
            "### Required Elements\n",
            "\n## ",
            "- [ ] Incoming DOI values preserved and all available DOIs included",
            id="final-quality-checklist",
        ),
        pytest.param(
            "=== Required Elements ===\n",
            "\n=== ",
            "□ Incoming DOI values preserved and Reference List DOIs complete",
            id="pre-output-checklist",
        ),
    ],
)
def test_doi_items_follow_a_rule_that_omits_the_doi(
    start: str, end: str, item: str
) -> None:
    section = _section(FORMATTER.read_text(encoding="utf-8"), start, end)
    lines = [line for line in section.splitlines() if "DOI" in line]
    assert [line.replace("`", "") for line in lines] == [
        f"{item}, {DOI_EXCEPTION}; it then stays in the .bib file, if there is one"
    ]


def test_iron_rules_and_the_citation_check_have_the_same_exceptions() -> None:
    skill = (FORMATTER.parents[1] / "SKILL.md").read_text(encoding="utf-8")
    citation = (FORMATTER.parent / "citation_compliance_agent.md").read_text(encoding="utf-8")
    doi = [
        line
        for line in (skill + citation).splitlines()
        if "every source with a DOI must include it" in line
        or "All available DOIs included" in line
    ]
    assert len(doi) == 4
    assert all(DOI_EXCEPTION in line for line in doi)
    inclusions = [line for line in skill.splitlines() if "Every paper MUST include:" in line]
    assert len(inclusions) == 1
    unconditional, _, conditional = inclusions[0].partition(". ")
    assert "Contributions" not in unconditional
    assert conditional == (
        "A multi-author paper, or a paper whose journal requires it, MUST also "
        "include Author Contributions (CRediT), but not in the blind-review version."
    )


def test_credit_statement_is_written_under_the_same_condition() -> None:
    step = [
        line.strip()
        for line in FORMATTER.read_text(encoding="utf-8").splitlines()
        if "-> CRediT Author Statement" in line
    ]
    assert step == [
        "-> CRediT Author Statement (if multi-author or the journal requires it; "
        "not in the blind-review version) -> use 14 contribution role assignments"
    ]
    template = FORMATTER.parents[1] / "templates" / "credit_statement_template.md"
    assert (
        "the text statement is what appears in the manuscript, but not in the "
        "blind-review version\n"
    ) in template.read_text(encoding="utf-8")
