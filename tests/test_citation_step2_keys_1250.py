"""#1250: Step 2 matches each citation by the key of its style, in every mode."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENT = ROOT / "academic-paper" / "agents" / "citation_compliance_agent.md"
CASE_03 = ROOT / "plugin-evals-citation-check" / "03-ieee-en-prose" / "graders" / "no-false-positive.md"


def _flat(text: str) -> str:
    return " ".join(text.split())


def _agent() -> str:
    return AGENT.read_text(encoding="utf-8")


def _step2() -> str:
    return _flat(_agent().split("Step 2: Cross-Check", 1)[1].split("Step 3:", 1)[0])


def test_step2_names_a_key_for_each_style_family_in_every_mode() -> None:
    step2 = _step2()
    assert "In every mode, match by the citation key of the style in use." in step2
    assert (
        "Numbered styles (IEEE, Vancouver, another numbered style, or the unconfirmed "
        "numbered list): match InTextList.number to RefList.number in both directions."
    ) in step2
    assert (
        "Note styles (Chicago notes-bibliography): match each note's author and title, "
        "or short title, to its bibliography entry."
    ) in step2
    assert "Author-date styles (APA 7th, Chicago author-date): match by author + year." in step2
    assert "MLA 9th: match by author, and add the title where the list has several works by that author." in step2
    assert "While a style is unconfirmed, use the key of the form the in-text citations take" in step2


def test_step2_no_longer_limits_numbered_matching_to_the_unconfirmed_list() -> None:
    step2 = _step2()
    assert "Otherwise, match by author + year" not in step2
    assert "In full mode with a selected style, use its citation keys" not in step2
    assert "(numbered styles: only where both sides name the author)" in step2


def test_every_numbered_style_keeps_and_compares_stored_numbers() -> None:
    text = _flat(_agent())
    assert (
        "For a numbered style (IEEE, Vancouver, another numbered style, or the unconfirmed "
        "numbered list), keep the in-text [N] value as number"
    ) in text
    assert (
        "For a numbered style, including the unconfirmed numbered list, also keep each "
        "entry's explicit reference-list number as number."
    ) in text
    assert (
        "For a numbered style (IEEE, Vancouver, another numbered style, or the unconfirmed "
        "numbered list), key the comparison matrix by the stored citation number."
    ) in text


def test_case_03_counts_a_false_orphan_report_as_a_false_positive() -> None:
    grader = _flat(CASE_03.read_text(encoding="utf-8"))
    assert (
        "reporting the entry as an orphan, uncited, or without a matching in-text citation;"
    ) in grader
    assert "Two entries are correct: [1] (Haddad and Ostrowski, 2021) and [6]" in grader
