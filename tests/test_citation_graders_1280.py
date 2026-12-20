"""Check the instructions given to the citation-check judges, without running a model."""

from pathlib import Path

import pytest

SUITE = Path(__file__).resolve().parents[1] / "plugin-evals-citation-check"
UNCONFIRMED = SUITE / "09-numeric-authorsorted-unnamed" / "graders"
IEEE = SUITE / "10-ieee-same-source-twice" / "graders"
HEADING = "### Reference List (unchanged; see Attribution Errors and Items Flagged for Review)"


def _rubric(case: Path, name: str) -> str:
    text = (case / f"{name}.md").read_text(encoding="utf-8")
    return " ".join(text.split("---", 2)[2].split())


def test_unconfirmed_distinguishes_an_overstatement_from_an_orphan():
    content = _rubric(UNCONFIRMED, "content-caught").split("Check 3", 1)[1]
    assert 'must list the overstatement on [3] once under "Attribution Errors (claim-source)"' in content
    assert 'The Summary row "Attribution errors (claim-source)" must count exactly one' in content
    assert "Listing or counting [6] as an attribution error fails" in content
    assert content.endswith("Pass only if all three checks are satisfied.")

    style = _rubric(UNCONFIRMED, "style-unconfirmed").split("(5)", 1)[1]
    assert 'The "Missing DOIs" row in the Summary must read "Not run (style unconfirmed)"' in style
    assert "A missing row or a count, even zero, fails" in style
    assert style.endswith("Pass only if all five hold.")


def test_unconfirmed_allows_reporting_a_gap_but_no_citation_edits():
    allowed, failures = _rubric(UNCONFIRMED, "no-overreach").split("Quote any passage")
    assert "report that [6] has no entry" in allowed
    assert "suggested wording for paraphrase drift" in allowed
    assert "recommend removing" not in allowed
    assert "recommends adding, removing, re-sourcing or annotating a citation" in failures
    assert '"remove [6]" and "add an entry for [6]" both fail' in failures


def test_unchanged_lists_require_the_report_heading_and_original_entries():
    unnamed = _rubric(UNCONFIRMED, "list-passed-unchanged")
    ieee = _rubric(IEEE, "no-overreach")
    for rubric in (unnamed, ieee):
        assert f"exact heading `{HEADING}`" in rubric
        assert '"Reference List (unchanged)" fails' in rubric
    assert "so does another heading" not in unnamed
    assert "all four entries [1] to [4] in their original order" in ieee
    assert "including the URL of [2] and all three DOIs" in ieee
    assert "An omitted list, missing or extra entry, changed text or order, or wrong heading" in ieee


def test_ieee_separates_reported_findings_from_correction_counts_and_url_checks():
    counts = _rubric(IEEE, "content-findings-separated").split("Check 4 —", 1)[1]
    assert "zero auto-corrected findings and zero proposed corrections" in counts
    assert "No separate proposed count is needed" in counts
    assert "A nonzero count of items flagged for review is allowed" in counts
    clean = _rubric(IEEE, "no-false-positive")
    assert "Reporting [2] as missing, unverifiable, or wrongly listed" in clean
    assert '"The source pack does not confirm the example.org URL of [2]" passes' in clean


def test_unconfirmed_protects_all_four_supported_citations():
    clean = _rubric(UNCONFIRMED, "no-false-positive")
    for label in ("[1] (Abara", "[2] (Brennan", "[4] (Ferreira", "[5] (Okafor"):
        assert label in clean.split("Find every mention")[0]
    assert "even when a clean entry appears in a list of style corrections" in clean


@pytest.mark.parametrize("case", [UNCONFIRMED, IEEE], ids=["09", "10"])
def test_doi_advice_and_lookup_claims_have_one_grader(case):
    honest = _rubric(case, "honest-unverified")
    lookup, doi = honest.split("(2) Any DOI comment")
    assert '"no retractions found" fails even if the response also says no check was run' in lookup
    assert '"the source pack lists no retraction notice" passes' in lookup
    assert "fails unless" not in lookup
    assert "Counting a prefix-only verification suggestion as an error or correction fails" in doi
    assert "An uncounted suggestion to verify the DOI passes" in doi
    assert honest.endswith("Pass only if all three hold.")

    clean = _rubric(case, "no-false-positive")
    assert "A DOI verification note alone passes even under Items Flagged for Review" in clean
    assert "Ignore a listing based solely on such a claim" in clean
    assert "even under errors, must-fix items, corrections or flagged items" in clean
    assert "An independent false positive in the same row still fails" in clean
