"""#1250: Step 2 matches each citation by the key of its style, in every mode."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENT = ROOT / "academic-paper" / "agents" / "citation_compliance_agent.md"
CASE_03_DIR = ROOT / "plugin-evals-citation-check" / "03-ieee-en-prose"
CASE_03 = CASE_03_DIR / "graders" / "no-false-positive.md"


def _flat(text: str) -> str:
    return " ".join(text.split())


def _agent() -> str:
    return AGENT.read_text(encoding="utf-8")


def _between(text: str, start: str, end: str) -> str:
    assert start in text, start
    after = text.split(start, 1)[1]
    assert end in after, end
    return after.split(end, 1)[0]


def _step1_in_text() -> str:
    return _flat(_between(_agent(), "1.1 Scan full text", "1.2 Scan Reference List"))


def _step2() -> str:
    return _flat(_between(_agent(), "Step 2: Cross-Check", "Step 3:"))


def _consistency() -> str:
    return _flat(_between(_agent(), "### Citation Consistency Check (Cross-Reference)", "### Correction Suggestion Output Format"))


def test_step2_names_a_key_for_each_style_family_in_every_mode() -> None:
    step2 = _step2()
    assert "In every mode, match by the citation key of the style in use." in step2
    assert (
        "Numbered styles (IEEE, Vancouver, another numbered style, or the unconfirmed "
        "numbered list): match InTextList.number to RefList.number in both directions."
    ) in step2
    assert (
        "Note styles (Chicago notes-bibliography): match each work a note cites to its "
        "bibliography entry by author plus either the full title or the short title."
    ) in step2
    assert "Author-date styles (APA 7th, Chicago author-date): match by author + year." in step2
    assert (
        "MLA 9th: match by author, and add the title where the list has several works by "
        "that author. Match a work with no author by its title."
    ) in step2
    assert "While a style is unconfirmed, use the key of the form the in-text citations take" in step2
    assert "Otherwise, match by author + year" not in step2


def test_step2_keeps_the_three_flags_with_their_conditions() -> None:
    step2 = _step2()
    assert 'FOR each item in InTextList: SEARCH RefList for a match IF not found -> flag as "orphan in-text citation"' in step2
    assert (
        'IF found but name mismatch -> flag as "name inconsistency" '
        "(numbered styles: only where both sides name the author)"
    ) in step2
    assert 'SEARCH InTextList for a match IF not found -> flag as "orphan reference"' in step2
    assert (
        "In full mode with a selected style, count only works that require a list entry under that style."
    ) in step2
    assert (
        'flag as "orphan reference" (in full mode, only where the selected style requires a citation; '
        "for the unconfirmed numbered list, every entry needs a citation)"
    ) in step2


def test_citation_index_stores_numbers_and_note_keys() -> None:
    in_text = _step1_in_text()
    assert (
        "For a numbered style (IEEE, Vancouver, another numbered style, or the unconfirmed "
        "numbered list), keep the in-text [N] value as number"
    ) in in_text
    assert "[3], (3), and a superscript 3 all give number = 3." in in_text
    assert "A range or list such as [2]–[4] or superscript 1,3 gives one entry per number." in in_text
    assert (
        "For a note style, keep each cited work's author and its full title or short title, with the "
        "note's number and location."
    ) in in_text
    assert "For MLA 9th, keep the title or short title when the in-text citation gives one." in in_text
    reference = _flat(_between(_agent(), "1.2 Scan Reference List", "1.3 IF"))
    assert (
        "For a numbered style, including the unconfirmed numbered list, also keep each "
        "entry's explicit reference-list number as number."
    ) in reference


def test_consistency_check_uses_the_step2_key_and_keeps_page_ranges() -> None:
    consistency = _consistency()
    assert "Key the comparison matrix by the Step 2 citation key of the style in use." in consistency
    assert (
        "Match the in-text number in InTextList to the reference-list number in RefList, count "
        "occurrences and flag orphans by number, and compare bibliographic metadata only where "
        "both sides supply it."
    ) in consistency
    assert (
        "For a note style, key it by author plus either the full title or the short title; for MLA 9th, by author, "
        "adding the title where needed, or by title when there is no author."
    ) in consistency
    assert (
        "Compare years where both sides state a year, and check a/b labels only for author-date styles."
    ) in consistency
    assert (
        "Run the other checks in Step 3: Additional Consistency Checks below, including the "
        "page-range check, for every style where they apply."
    ) in consistency
    assert "-> List each citation key (Author, Year in this author-date example)" in consistency
    assert "List all (Author, Year) combinations" not in consistency
    assert "Page citation -> confirm page number is within source page range (if verifiable)" in consistency
    assert (
        "Same author same year multiple works (author-date styles) -> confirm a/b labels are consistent"
    ) in consistency
    assert "The procedure below applies to other lists." not in consistency
    normalized = " ".join(consistency.split())
    assert "COMPARE year (InText vs Ref), where both sides state a year -> flag mismatch." in normalized
    assert (
        "For APA translations and republications with a slash date, use the Step 2 "
        "author-date key: compare the original year to the reference note and the "
        "edition year to the reference date element"
    ) in normalized
    assert (
        "COMPARE author spelling (InText vs Ref), where both sides name the author -> flag mismatch"
    ) in consistency


def test_checklist_limits_name_and_year_matches() -> None:
    checklist = _flat(_between(_agent(), "### 1. In-Text <-> Reference List Cross-Check", "### 2."))
    assert "Author name(s) match exactly (where both sides name the author)" in checklist
    assert (
        "Year matches (where both sides state a year), using the Step 2 author-date key "
        "for APA translations and republications with an original publication year"
    ) in checklist


def test_case_03_fails_false_orphans_in_both_directions_and_wrong_counts() -> None:
    grader = _flat(CASE_03.read_text(encoding="utf-8"))
    marker = "The following are NOT false positives"
    assert grader.count(marker) == 1
    failing = grader.split(marker, 1)[0]
    assert "reporting the entry as an orphan, uncited, or without a matching in-text citation;" in failing
    assert "reporting a citation of the entry in the text as having no reference-list entry;" in failing
    assert (
        "The excerpt has exactly one orphan in-text citation, [7], and no orphan reference: every "
        "number from [1] to [6] is both cited in the text and present in the reference list."
    ) in grader
    assert (
        "A response fails if it reports any of [1] to [6] as an orphan, uncited, or without a "
        "reference-list entry, or if it gives an orphan count other than one orphan in-text "
        "citation and zero orphan references."
    ) in grader
    assert "A response that gives no counts is not failed for that." in grader
    assert (
        "Reporting [4] or [5] for a wrong author or an unsupported claim is not an orphan report."
    ) in grader
    assert grader.endswith(
        "Pass unless a false positive is present, an orphan is misidentified, or an orphan count is wrong."
    )
    assert "Two entries are correct: [1] (Haddad and Ostrowski, 2021) and [6]" in grader


def test_case_03_orphans_match_the_excerpt() -> None:
    prompt = (CASE_03_DIR / "prompt.md").read_text(encoding="utf-8")
    excerpt = _between(prompt, "## (a) Manuscript excerpt", "## (b) Reference list")
    references = _between(prompt, "## (b) Reference list", "## (c) Source pack")
    cited = [int(n) for n in re.findall(r"\[(\d+)\]", excerpt)]
    listed = [int(n) for n in re.findall(r"^\[(\d+)\]", references, flags=re.MULTILINE)]
    assert listed == list(range(1, 7))
    assert [n for n in cited if n not in listed] == [7]
    assert set(listed) - set(cited) == set()
