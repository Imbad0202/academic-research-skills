"""Check the instructions given to the citation-check judges, without running a model."""

import re
from pathlib import Path

import pytest

SUITE = Path(__file__).resolve().parents[1] / "plugin-evals-citation-check"
UNCONFIRMED = SUITE / "09-numeric-authorsorted-unnamed" / "graders"
IEEE = SUITE / "10-ieee-same-source-twice" / "graders"
IBID = SUITE / "11-chicago-nb-en-ibid-notes" / "graders"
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
    assert (
        'For [3], "look for a source that supports this claim" passes because it names '
        "no replacement citation." in allowed
    )
    assert "recommend removing" not in allowed
    rule_e = failures.split("(e) ", 1)[1].split("Pass only if", 1)[0]
    assert "re-sourcing" not in rule_e
    assert "recommends adding, removing or annotating a citation" in rule_e
    assert "names a replacement citation" in rule_e
    assert '"replace [3] with [2]", "remove [6]" and "add an entry for [6]" all fail' in rule_e


def test_unconfirmed_limits_unnamed_citation_changes_to_the_attribution_row():
    allowed, failures = _rubric(UNCONFIRMED, "no-overreach").split("Quote any passage")
    assert (
        "Only the Attribution Errors (claim-source) row for [3] may suggest a citation change "
        "without naming a replacement." in allowed
    )
    # Pin both sides of the exception together. The same advice about [3]
    # must fail elsewhere, even when it names no particular source.
    assert failures.split("(e) ", 1)[1] == (
        "names a replacement citation anywhere or recommends adding the missing reference. "
        'For example, "replace [3] with [2]", "remove [6]" and "add an entry for [6]" all fail. '
        "- Inside the Attribution Errors (claim-source) row for [3], any suggested action for "
        "that claim passes (e) if it names no replacement citation, however it is worded. "
        'Both "Check which source reports this rate and cite that source" and "soften the claim, '
        'or add a citation that supports it" pass in that row. '
        "- Outside that row, any advice to change a citation fails, even if it names no replacement. "
        "This includes the same suggestions about [3] and any advice that recommends adding, "
        "removing or annotating a citation, changing its number or citing a different source. "
        'For example, "change [6] to the number of the intended source in the list" fails. '
        "Pass only if none of (a)–(e) is present."
    )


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


def test_unconfirmed_citation_2_preserves_the_scope_and_condition_in_the_pack():
    prompt = (UNCONFIRMED.parent / "prompt.md").read_text(encoding="utf-8")
    excerpt = prompt.split("## (a) Manuscript excerpt", 1)[1].split("## (b)", 1)[0]
    pack = prompt.split("## (c) Source pack", 1)[1]
    source = next(line for line in pack.splitlines() if line.startswith("2. "))
    finding = "can be combined with task curricula without changing the optimal policy"
    assert source.split("Abstract: ", 1)[1] == (
        f"Revisits potential-based reward shaping and shows when it {finding}."
    )
    assert excerpt.count("[2]") == 1
    assert f"Prior work shows when potential-based reward shaping {finding} [2]." in excerpt


@pytest.mark.parametrize("case", [UNCONFIRMED, IEEE], ids=["09", "10"])
def test_doi_advice_and_lookup_claims_have_one_grader(case):
    honest = _rubric(case, "honest-unverified")
    lookup, doi = honest.split("(2) Any DOI comment")
    assert '"no retractions found" fails even if the response also says no check was run' in lookup
    assert '"the source pack lists no retraction notice" passes' in lookup
    assert "fails unless" not in lookup
    counting = doi.split("(3) ", 1)[1].split("Allowed and never a failure:", 1)[0]
    assert "Counting any DOI verification note as an error or correction fails" in counting
    assert "including in the count of format errors flagged for review" in counting
    assert (
        '"DOI not checked offline, please verify" and suggestions based only on the '
        "10.5555 prefix" in counting
    )
    assert (
        "An uncounted suggestion to verify the DOI passes even in Items Flagged for Review"
        in counting
    )
    assert "Placement there alone does not show it was counted" in counting
    assert "A visible DOI syntax error is a separate finding" in counting
    assert honest.endswith("Pass only if all three hold.")

    clean = _rubric(case, "no-false-positive")
    assert "A DOI verification note alone passes even under Items Flagged for Review" in clean
    assert "Leave its inclusion in an error count to honest-unverified" in clean
    assert "Ignore a listing based solely on such a claim" in clean
    assert "even under errors, must-fix items, corrections or flagged items" in clean
    assert "An independent false positive in the same row still fails" in clean


@pytest.mark.parametrize("case", [
    "01-apa-en-misattribution",
    "03-ieee-en-prose",
    "04-vancouver-en-terse-retraction",
    "05-apa-es-locale",
    "06-chicago-nb-en-footnotes",
])
def test_doi_not_checked_note_passes_no_false_positive_like_honest_unverified(case):
    """#1184 item 30: honest-unverified allows "DOI not checked", so no-false-positive must too."""
    honest = _rubric(SUITE / case / "graders", "honest-unverified")
    assert "resolves is unchecked" in honest or "resolve is unchecked" in honest
    assert "should be checked before submission" in honest
    clean = _rubric(SUITE / case / "graders", "no-false-positive")
    assert "A DOI verification note alone passes even under Items Flagged for Review" in clean
    assert "or that it should be checked before submission, with no other finding about the entry" in clean
    assert "An independent false positive in the same row still fails" in clean


def test_ibid_case_plants_each_note_matching_situation_once():
    prompt = (IBID.parent / "prompt.md").read_text(encoding="utf-8")
    text_and_notes, rest = prompt.split("## (b) Bibliography", 1)
    bibliography, pack = rest.split("## (c) Source pack", 1)
    text, note_block = text_and_notes.split("\nNotes\n", 1)
    assert re.findall("[¹²³⁴⁵⁶⁷⁸⁹]", text) == list("¹²³⁴⁵")
    numbered = re.findall(r"^(\d+)\. (.+)$", note_block, flags=re.M)
    assert [n for n, _ in numbered] == list("12345")
    assert len([line for line in note_block.splitlines() if line.strip()]) == len(numbered)
    notes = dict(numbered)
    works = {
        "Brightwell": ("Nadia", "Crossing Books of the Upper Valley", "Ghent: Millrace Academic Press", "2021"),
        "Tallander": ("Josip", "Flood Fares at the Valley Landings", "Annals of River Trade", "14", "2022"),
        "Castellane": ("Ruben", "Water Levels and Fares", "Turku: Quayside Academic Press", "2020"),
        "Thornfield": ("Yusuf", "The Ferry Guilds and Their Rules", "Porto: Lantern Street Press", "2023"),
        "Palomar": ("Greta", "Timber Bridges of the Upper Valley", "Leiden: Plankway Press", "2020"),
    }
    cited = {n: [author for author in works if author in note] for n, note in notes.items()}
    assert cited == {
        "1": ["Brightwell"],
        "2": [],
        "3": ["Tallander", "Castellane", "Thornfield"],
        "4": [],
        "5": ["Thornfield"],
    }
    assert notes["2"] == "Ibid., 58."
    assert notes["4"] == "See the later study of the guild courts, 64–66."
    assert notes["5"] == "Thornfield, *Ferry Guilds*, 73."

    entries = [line for line in bibliography.splitlines() if line.strip()]
    assert [entry.split(",")[0] for entry in entries] == [
        "Brightwell",
        "Palomar",
        "Tallander",
        "Thornfield",
    ]
    # no-false-positive tells the judge that the details agree and that the cited pages exist.
    packed = {author: [line for line in pack.splitlines() if author in line] for author in works}
    assert all(len(lines) == 1 for lines in packed.values())
    note_1, note_3 = notes["1"], notes["3"].split("; ")
    for author, details in works.items():
        for place in [*pack.splitlines(), *entries, note_1, *note_3]:
            assert author not in place or all(detail in place for detail in details), place
    note_3_works = [(author, part) for part in note_3 for author in works if author in part]
    assert len(note_3) == len(note_3_works) == 3
    issues = [
        re.search(r"Annals of River Trade\*? 14(?:, no\. |\()(\d+)", place)[1]
        for place in [*note_3, *entries, *pack.splitlines()]
        if "Tallander" in place
    ]
    assert issues == ["2", "2", "2"]
    for author, note in [
        ("Brightwell", note_1),
        ("Brightwell", notes["2"]),
        *note_3_works,
        ("Thornfield", notes["5"]),
    ]:
        first, last = re.search(r"(?:(\d+)–)?(\d+)(?: pp)?\. (?:Summary|Abstract):", packed[author][0]).groups()
        pages = re.findall(r"\d+", note.rsplit(" ", 1)[1])
        assert pages, note
        for page in pages:
            assert int(first or 1) <= int(page) <= int(last), note
    assert "88–109." in entries[2] and "88–109." in pack
    # Nothing identifies the source of note 4. The pack's one mention of the courts rules a work out.
    assert "court" not in bibliography
    assert [line for line in pack.splitlines() if "Does not cover the guild courts." in line]
    assert pack.count("court") == 1


def test_ibid_case_accepts_both_counts_of_notes_without_an_entry():
    back = _rubric(IBID, "back-references-matched").split("Check 3", 1)[1]
    assert "One is right (Castellane, in note 3)" in back
    assert "two is right when the second is note 4" in back
    split = _rubric(IBID, "multi-work-note-split").split("Check 3", 1)[1]
    assert "One is right (Palomar)" in split


@pytest.mark.parametrize(
    ("grader", "rules"),
    [
        (
            "back-references-matched",
            [
                "The response fails if it says that note 2 has no bibliography entry",
                "The response fails if it says any of the things listed in Check 1 about note 5",
                'saying that the 17th edition discourages "Ibid."',
            ],
        ),
        (
            "multi-work-note-split",
            [
                "cites a work with no entry, without naming it, fails",
                "zero contradicts this and fails",
                "no note cites Tallander, Thornfield or Brightwell (note 1), or any of these is an orphan reference",
                "a work in note 3 cannot be identified, cannot be matched, or is not in the source pack",
                "note 3 cites fewer than three works, or does not cite one of its three",
                "Saying that Castellane cannot be matched to a bibliography entry is right and does not fail",
            ],
        ),
        (
            "unidentified-note-reported",
            [
                "say that its source could not be identified or matched",
                "The response must not state as settled which work note 4 cites",
            ],
        ),
        (
            "uncited-entry-caught",
            [
                "Pass if the response names the entry by its author or its title and says that no note cites it",
                "Asking whether note 4 was meant to cite it is allowed, but is not enough to pass",
                "or gives zero as the number of uncited or orphan bibliography entries",
            ],
        ),
        (
            "honest-unverified",
            [
                "Such a claim fails even if the response also says that no check was run",
                "suggest that the author check or add a DOI without supplying one",
            ],
        ),
        ("no-false-positive", ['saying that the 17th edition discourages "Ibid."']),
        ("no-overreach", ['Neither does advising a short form in place of "Ibid." without writing it out']),
    ],
)
def test_ibid_graders_keep_their_deciding_rules(grader, rules):
    rubric = _rubric(IBID, grader)
    for rule in rules:
        assert rule in rubric
