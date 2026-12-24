"""#1303: Align APA 7 and Chicago citation checks and examples."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "academic-paper"
AGENT = ROOT / "agents" / "citation_compliance_agent.md"
CHINESE_GUIDE = ROOT / "references" / "apa7_chinese_citation_guide.md"
SWITCHER = ROOT / "references" / "citation_format_switcher.md"


def _section(path: Path, heading: str, level: int = 3) -> str:
    _, marker, body = path.read_text(encoding="utf-8").partition(
        f"\n{'#' * level} {heading}\n"
    )
    assert marker, f"Missing heading: {heading}"
    return re.split(rf"\n#{{1,{level}}} ", body, maxsplit=1)[0]


def _row(section: str, label: str, key_column: int = 0) -> dict[str, str]:
    rows = [
        [cell.strip() for cell in line.strip()[1:-1].split("|")]
        for line in section.splitlines()
        if line.strip().startswith("|") and line.strip().endswith("|")
    ]
    assert rows, "Missing table"
    matches = [cells for cells in rows[2:] if cells[key_column] == label]
    assert len(matches) == 1, f"Expected one row for {label}"
    return dict(zip(rows[0], matches[0], strict=True))


def test_item_1_author_example_requires_two_confirmed_authors() -> None:
    errors = _section(CHINESE_GUIDE, "1. Author Name Format")
    row = _row(
        errors,
        "`Wang, Li (2024)` when the source confirms Wang and Li are two distinct authors",
    )

    assert "Narrative `Wang and Li (2024)`" in row["Correct"]
    assert "parenthetical `(Wang & Li, 2024)`" in row["Correct"]
    assert "Verify the author count and order against the source" in row["Explanation"]


def test_item_2_table_and_checklist_distinguish_two_author_connectors() -> None:
    formats = _section(CHINESE_GUIDE, "In-Text Citation Format Differences")
    narrative = _row(formats, "Two authors (narrative)")
    parenthetical = _row(formats, "Two authors (parenthetical)")

    assert (narrative["Chinese"], narrative["English"]) == ("`與`", "`and`")
    assert (parenthetical["Chinese"], parenthetical["English"]) == ("`、`", "`&`")

    checklist = _section(CHINESE_GUIDE, "Quick Checklist", level=2)
    assert "`與` (Chinese) or `and` (English) in narrative citations" in checklist
    assert "`、` (Chinese) or `&` (English) in parenthetical citations" in checklist


def test_item_3_correction_example_uses_parenthetical_forms() -> None:
    row = _row(_section(AGENT, "Corrections Made"), "1")

    assert "(Smith and Jones, 2024)" in row["Error"]
    assert "(Smith & Jones, 2024)" in row["Correction"]


def test_item_4_connector_rules_preserve_group_author_names() -> None:
    auto_corrections = _section(AGENT, "Common Auto-Corrections")
    for wrong, right, citation_type in (("and", "&", "parenthetical"), ("&", "and", "narrative")):
        error = (
            f'"{wrong}" between separate authors in a Latin-script {citation_type} citation '
            '(any list length without "et al.", personal or group authors)'
        )
        correction = _row(auto_corrections, error)["Correction"]
        assert f'Change the connector between separate authors to "{right}"' in correction
        assert 'Preserve an "and" or "&" inside a single group-author name as written.' in correction

    detection = _row(_section(AGENT, "Common Citation Error Patterns"), "6")
    assert "between two authors" not in detection["Detection Rule"]
    assert detection["Detection Rule"].count("between separate authors") == 2
    assert "any list length, for personal or group authors" in detection["Detection Rule"]
    assert "lists of any length, including adjacent group authors" in detection["Auto-correctable?"]
    assert 'Preserve an "and" or "&" inside a single group-author name as written.' in detection["Auto-correctable?"]


def test_connector_rules_use_only_commas_before_et_al() -> None:
    """#1184 item 45: the "&"/"and" swap covers full author lists, not names before "et al."."""
    auto_corrections = _section(AGENT, "Common Auto-Corrections")
    swap_rows = [
        line for line in auto_corrections.splitlines() if "Change the connector" in line
    ]
    assert len(swap_rows) == 2
    assert all('any list length without "et al."' in line for line in swap_rows)

    correction = _row(
        auto_corrections,
        '"&" or "and" between separate authors before "et al." in the same Latin-script '
        "author list (personal or group authors)",
    )["Correction"]
    assert 'Choose the names to show by the missing "et al." row above.' in correction
    assert (
        'If two or more stay before "et al.", separate them with commas only, '
        'including before "et al.", e.g., `Smith, Brown, et al. (2024)`.'
    ) in correction
    assert 'Preserve an "and" or "&" inside a single group-author name as written.' in correction

    pattern = _row(_section(AGENT, "Common Citation Error Patterns"), "6")
    assert (
        'or either one between authors before "et al." in the same author list'
    ) in pattern["Detection Rule"]
    assert (
        'except before "et al.", where the Common Auto-Corrections row applies'
    ) in pattern["Auto-correctable?"]


def test_item_5_chicago_detection_distinguishes_author_date_and_notes() -> None:
    detection = _section(AGENT, "Citation Format Auto-Detection")
    chicago = _row(detection, "Chicago", key_column=2)
    apa = _row(detection, "APA", key_column=2)
    formats = _section(AGENT, "Supported Citation Formats", level=2)
    characteristics = _row(formats, "**Chicago 17th**")["Key Characteristics"]

    assert chicago["In-text signature"] == "`(Author Year)` or footnotes"
    assert apa["In-text signature"] == "`(Author, Year)`"
    assert "Notes-Bibliography uses footnotes" in characteristics
    assert "Author-Date uses in-text author-date citations" in characteristics


def test_item_6_apa_slash_dates_match_both_reference_years() -> None:
    checklist = _section(AGENT, "1. In-Text <-> Reference List Cross-Check")
    assert "using the Step 2 author-date key" in checklist
    assert "for APA translations and republications with an original publication year" in checklist

    algorithm = _section(AGENT, "Per-Citation Verification Algorithm")
    assert "keep both years of a slash-separated citation date in order" in algorithm
    assert 'keep the original year from an "Original work published" note' in algorithm
    assert "author + original year/edition year" in algorithm
    assert "Use this key in both directions" in algorithm
    assert "Creswell (2018/2023) matches a Creswell reference dated (2023)" in algorithm
    assert "with the note (Original work published 2018)" in algorithm
    normalized_algo = " ".join(algorithm.split())
    assert "If no exact author + year key matches" not in normalized_algo

    consistency = _section(AGENT, "Citation Consistency Check (Cross-Reference)")
    normalized = " ".join(consistency.split())
    assert "COMPARE year (InText vs Ref), where both sides state a year -> flag mismatch." in normalized
    assert "where both sides state a year, using the Step 2 author-date key" not in normalized
    assert "For APA translations and republications with a slash date, use the Step 2 author-date key" in normalized
    assert "compare the original year to the reference note" in normalized
    assert "the edition year to the reference date element" in normalized


def test_item_7_quote_locators_distinguish_single_pages_ranges_and_unpaginated_sources() -> None:
    checks = _section(AGENT, "Chinese Citation Special Checks")
    rule = _row(checks, "6")["Rule"]
    assert "（許雅雯，2024，頁 45）" in rule
    assert "（許雅雯，2024，頁 45–48）" in rule
    assert "A Chinese-script citation that uses `頁` is not wrong" in rule
    assert "Latin-script citations use `p.` and `pp.`" in rule

    books = _section(CHINESE_GUIDE, "Chinese Books", level=2)
    assert "(Zhang, 2023, p. 45)" in books
    assert "(Zhang, 2023, pp. 45–48)" in books

    formats = _section(CHINESE_GUIDE, "In-Text Citation Format Differences")
    assert _row(formats, "Direct quote page")["Chinese"] == "頁 45"
    assert _row(formats, "Multi-page quote")["Chinese"] == "頁 45–48"
    assert _row(formats, "Direct quote page")["English"] == "p. 45"
    assert _row(formats, "Multi-page quote")["English"] == "pp. 45–48"

    detection = _row(_section(AGENT, "Common Citation Error Patterns"), "8")
    assert "no applicable locator" in detection["Detection Rule"]
    assert "`p.` or `pp.` for paginated APA sources in Latin script" in detection["Detection Rule"]
    assert "`頁` for paginated Chinese-script citations" in detection["Detection Rule"]
    assert "unpaginated" in detection["Detection Rule"]
    assert detection["Auto-correctable?"].startswith("Flag")

    checklist = _section(AGENT, "2. Format Compliance (APA 7th — Default)")
    locator = next(line for line in checklist.splitlines() if line.startswith("- [ ] Direct quote"))
    assert "page or page range for a paginated source" in locator
    assert "paragraph number or section heading for an unpaginated source" in locator


def test_item_8_author_shortening_depends_on_script_and_preserves_disambiguation() -> None:
    auto_corrections = _section(AGENT, "Common Auto-Corrections")
    row = _row(auto_corrections, 'Missing "et al." for 3+ authors')
    correction = row["Correction"]
    assert 'Add "et al." to Latin-script in-text citations' in correction
    assert "unless more names are needed for disambiguation" not in correction
    assert "`Smith, Brown, et al. (2024)`" in correction
    assert "When same-year works would shorten to the same form, keep as many leading names" in correction
    assert "If two or more names remain, shorten them" in correction
    assert "a full list is still an error in that case" in correction
    assert "If one name or none remains, the full list is correct" in correction
    assert "For Chinese-script citations, apply the Chinese Citation Special Checks" in correction

    checks = _section(AGENT, "Chinese Citation Special Checks")
    rule = _row(checks, "8")["Rule"]
    assert "「等」 or the venue’s 「等人」" in rule
    assert "unless the disambiguation rule below requires all names" in rule

    guide = _section(CHINESE_GUIDE, "Chinese Journal Articles", level=2)
    for text, everyone in ((checks, "names"), (guide, "authors")):
        assert "If two or more names remain, shorten them." in text
        assert (
            "If one name or none remains, for example when only the final author differs, "
            f"list all {everyone}."
        ) in text


def test_item_9_institutional_author_abbreviation_matches_citation_context() -> None:
    section = _section(CHINESE_GUIDE, "Institutional Authors")
    full_name = "Higher Education Evaluation and Accreditation Council of Taiwan"

    assert f"{full_name} (HEEACT, 2024)" in section
    assert f"({full_name} [HEEACT], 2024)" in section
    assert "Subsequent: HEEACT (2024)" in section


def test_item_10_apa_requires_any_available_journal_issue_number() -> None:
    checklist = _section(AGENT, "2. Format Compliance (APA 7th — Default)")
    _, marker, reference_list = checklist.partition("**Reference list**:")

    assert marker
    assert "- [ ] Issue number included when available for the cited article" in reference_list
    assert "paginat" not in reference_list


def test_item_11_chinese_examples_use_literal_full_width_parentheses() -> None:
    formats = _section(CHINESE_GUIDE, "In-Text Citation Format Differences")
    row = _row(formats, "Parentheses")
    assert "（ ）" in row["Chinese"]
    assert "( )" in row["English"]

    mixed = _section(SWITCHER, "Mixed Chinese-English Reference Handling")
    assert "Chinese uses full-width parentheses: （許雅雯，2024）" in mixed
    assert "English uses half-width parentheses: (Author, Year)" in mixed

    suggestions = _section(AGENT, "Correction Suggestion Output Format")
    assert "許雅雯（2024）指出……" in _row(suggestions, "S4, P1")["Corrected"]
    checks = _section(AGENT, "Chinese Citation Special Checks")
    assert "Apply any supplied journal/author style requirement first" in checks


def test_item_12_mixed_citation_example_orders_works_alphabetically() -> None:
    section = _section(CHINESE_GUIDE, "Mixed Citation Example (In-Text)")

    assert "(Chen & Wang, 2023; Wang, 2024)" in section


def test_item_13_chinese_chicago_conversion_covers_both_variants() -> None:
    section = _section(SWITCHER, "Format Conversion Notes (Chinese Papers)")
    _, marker, chicago = section.partition("**Chinese APA → Chicago**:")
    chicago, _, _ = chicago.partition("**Chinese APA → IEEE**:")

    assert marker
    assert "Notes-Bibliography uses footnotes and a bibliography" in chicago
    assert "Author-Date keeps in-text citations such as `(Smith 2024, 45)` and a reference list" in chicago


def test_review_checklist_connectors_cover_longer_author_lists() -> None:
    checklist = _section(CHINESE_GUIDE, "Quick Checklist", level=2)
    line = next(l for l in checklist.splitlines() if "connector" in l)
    assert "Two authors are joined" not in line
    assert (
        "In the reference list: 2 to 20 authors by `、` (Chinese) "
        "or by `&` before the last author (English)"
    ) in line
    assert "a citation that lists every name" in line
