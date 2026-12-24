"""#1295: Citation checks agree with the APA guide and Chicago 17th."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "academic-paper"
AGENT = ROOT / "agents" / "citation_compliance_agent.md"
CHINESE_GUIDE = ROOT / "references" / "apa7_chinese_citation_guide.md"
SWITCHER = ROOT / "references" / "citation_format_switcher.md"


def _section(path: Path, heading: str) -> str:
    _, marker, body = path.read_text(encoding="utf-8").partition(f"\n### {heading}\n")
    assert marker, f"Missing heading: {heading}"
    return re.split(r"\n#{1,6} ", body, maxsplit=1)[0]


def _row(section: str, label: str) -> dict[str, str]:
    rows = [
        [cell.strip() for cell in line.strip()[1:-1].split("|")]
        for line in section.splitlines()
        if line.strip().startswith("|") and line.strip().endswith("|")
    ]
    assert rows, "Missing table"
    matches = [cells for cells in rows[2:] if cells[0] == label]
    assert len(matches) == 1, f"Expected one row for {label}"
    return dict(zip(rows[0], matches[0], strict=True))


def test_mla_9th_requires_the_doi_when_the_source_has_one() -> None:
    rules = _section(AGENT, "Core Verification Rules by Format")
    assert _row(rules, "DOI format")["MLA 9th"] == (
        "Required when the source has one, as https://doi.org/"
    )


def test_apa_author_errors_distinguish_romanized_and_chinese_script_references() -> None:
    section = _section(AGENT, "Common Citation Error Patterns")
    row = _row(section, "2")
    detection = row["Detection Rule"]
    correction = row["Auto-correctable?"]

    assert "given-name-first `Da-Ming Wang` in a romanized Chinese reference" in detection
    assert "`許，雅雯` in a Chinese-script reference" in detection
    assert "When the surname is certain, correct `Da-Ming Wang` to `Wang, Da-Ming` only for a romanized name in a Chinese reference" in correction
    assert "in an English-language reference, use APA 7 surname and initials such as `Wang, D.-M.` rather than a spelled-out given name unless the venue's own rules ask for one" in correction
    assert "`許，雅雯` to `許雅雯` in a Chinese-script reference" in correction
    assert "flag uncertain surnames" in correction
    assert "preserve the supplied script" in correction
    assert "Apply any supplied venue override first" in correction
    assert "Rows 2, 5, 6, 7, 9, and 10 are APA 7th rules." in section

    guide = _section(CHINESE_GUIDE, "1. Author Name Format")
    assert (
        "If only a romanized name is available, retain the supplied romanization "
        "(e.g., `Wang, Da-Ming (2024)` in a Chinese reference)."
    ) in guide
    assert "If the venue requires Chinese characters, flag the name for verification." in guide
    assert "\n| Wang, Da-Ming (2024)" not in guide


def test_translated_book_places_year_after_author_and_translator_after_title() -> None:
    section = _section(AGENT, "Chinese Citation Special Checks")
    rule = _row(section, "4")["Rule"]

    assert (
        "Original Author (Publication Year). *Book title* (Translator, Trans.). "
        "Publisher. (Original work published YYYY)"
    ) in rule
    assert "(Translator, Trans.; 5th ed.)" in rule
    assert "(Trans. Translator, Publication Year)" not in rule


def test_apa_two_author_connectors_agree_across_citation_checks() -> None:
    section = _section(AGENT, "Chinese Citation Special Checks")
    rule = _row(section, "7")["Rule"]

    assert "（許雅雯、周怡君，2024）" in rule
    assert "two-author Chinese-script parenthetical citation" in rule
    assert "Use `與` in a two-author Chinese-script narrative citation" in rule
    assert "許雅雯與周怡君（2024）" in rule

    auto_corrections = _section(AGENT, "Common Auto-Corrections")
    assert _row(
        auto_corrections,
        '"&" between separate authors in a Latin-script narrative citation (any list length without "et al.", personal or group authors)',
    )["Correction"] == (
        'Change the connector between separate authors to "and". '
        'Preserve an "and" or "&" inside a single group-author name as written.'
    )
    assert _row(
        auto_corrections,
        '"and" between separate authors in a Latin-script parenthetical citation (any list length without "et al.", personal or group authors)',
    )["Correction"] == (
        'Change the connector between separate authors to "&". '
        'Preserve an "and" or "&" inside a single group-author name as written.'
    )

    patterns = _section(AGENT, "Common Citation Error Patterns")
    connector_row = _row(patterns, "6")
    assert connector_row["Detection Rule"] == (
        '"and" between separate authors in a Latin-script parenthetical citation or '
        '"&" between separate authors in a Latin-script narrative citation '
        "(any list length, for personal or group authors), "
        'or either one between authors before "et al." in the same author list'
    )
    assert connector_row["Auto-correctable?"] == (
        'Yes -> use "&" in parentheses and "and" in narrative text as the connector '
        "between separate authors (in lists of any length, including adjacent group authors), "
        'except before "et al.", where the Common Auto-Corrections row applies. '
        'Preserve an "and" or "&" inside a single group-author name as written.'
    )

    checklist = _section(AGENT, "2. Format Compliance (APA 7th — Default)")
    assert (
        '- [ ] Two authors: For Latin-script citations, use "&" in parenthetical '
        'citations (Smith & Jones, 2024) and "and" in narrative citations. '
        "For Chinese-script citations, apply the Chinese Citation Special Checks below."
    ) in checklist.splitlines()

    switcher = _section(SWITCHER, "Mixed Chinese-English Reference Handling")
    assert (
        "- Use the enumeration comma `、` for two-author Chinese-script parenthetical "
        "citations and `與` for two-author Chinese-script narrative citations. "
        "For two-author Latin-script citations, including romanized names, use `&` in "
        "parenthetical citations and `and` in narrative citations."
    ) in switcher.splitlines()


def test_chicago_17th_author_date_shortens_four_or_more_authors() -> None:
    patterns = _section(SWITCHER, "In-Text Citation Patterns")
    example = _row(patterns, "3+ authors")["Chicago (Author-Date)"]
    rules = _section(AGENT, "Core Verification Rules by Format")
    threshold = _row(rules, "Multiple author threshold")["Chicago 17th"]

    assert example == "3 authors: (Smith, Jones, and Lee 2024); 4+: (Smith et al. 2024)"
    assert threshold == "4+ -> et al."
