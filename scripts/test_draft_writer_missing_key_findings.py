"""The draft writer must not infer findings from a source title or method (#993).

Reads the shipped agent prompt directly. No production helper.
"""
from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
AGENT = REPO_ROOT / "academic-paper" / "agents" / "draft_writer_agent.md"

MISSING_ISSUE = "Source annotation missing Key Findings"
GAP = "[MATERIAL GAP: key findings of <source>]"
# The pre-#993 handling cell. Kept inline so the acceptance predicate can
# reject it without a fixture file.
OLD_HANDLING = "Use source's Title + Method to infer likely contribution direction"
INFER_LIKELY = "infer likely contribution"

# Sentence-level check. Markdown emphasis is stripped, then every sentence that
# carries no negation is scanned for a verb that asserts, infers, or promotes
# something next to a finding-like object. A negated sentence ("Do not infer a
# contribution ...") is the prohibition itself and is skipped. A sentence that
# mixes an assertion with a negation is also skipped, so this is a tripwire for
# rewordings of the pre-#993 handling, not a proof about natural language.
_NEGATION = re.compile(r"\b(?:do not|does not|did not|don't|never|must not|cannot|not|no)\b")
_VERBS = (
    r"(?:infer\w*|deduc\w*|extrapolat\w*|deriv\w*|guess\w*|estimat\w*|assum\w*|"
    r"stat\w*|report\w*|present\w*|draft\w*|writ\w*|label\w*|use\w*|treat\w*|take\w*)"
)
_OBJECTS = r"(?:findings?|found|contributions?|results?|hypothes[ie]s)"
_ASSERTS = re.compile(rf"\b{_VERBS}\b.*\b{_OBJECTS}\b")
_PARTICIPLES = (
    r"(?:inferr?ed|deduced|extrapolated|derived|guessed|estimated|assumed|stated|reported|"
    r"presented|drafted|written|labell?ed|used|treated|taken)"
)
# Passive form: "a likely contribution may be inferred from the title".
_PASSIVE = re.compile(rf"\b{_OBJECTS}\b.*\b(?:be|been|is|are|was|were)\s+(?:\w+\s+)?{_PARTICIPLES}\b")


def _normalize(cell: str) -> str:
    # The required gap tag names "key findings" on purpose; it is not an assertion.
    without_gap = cell.replace(GAP, " ")
    return re.sub(r"\s+", " ", re.sub(r"[*_`]", "", without_gap)).strip().lower()


def asserts_inference_from_title_or_method(cell: str) -> bool:
    """True when a non-negated sentence has the writer state, infer, or promote a finding."""
    for sentence in re.split(r"(?<=[.!?])\s+", _normalize(cell)):
        if _NEGATION.search(sentence):
            continue
        if _ASSERTS.search(sentence) or _PASSIVE.search(sentence):
            return True
    return False


def _table_rows(text: str) -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if len(cells) != 2:
            continue
        if cells[0] in {"Issue", "Missing Item", "Type"} or set(cells[0]) <= {"-"}:
            continue
        rows.append((cells[0], cells[1]))
    return rows


def _missing_findings_row(text: str) -> tuple[str, str]:
    matches = [row for row in _table_rows(text) if row[0] == MISSING_ISSUE]
    assert len(matches) == 1, matches
    return matches[0]


# The handling cell as approved in #993. Pinned verbatim so any edit to it shows
# up here for a human to confirm; the sentence-level check below is only a
# tripwire for rewordings and cannot prove an arbitrary sentence is safe.
APPROVED_CELL = (
    "Cite the source only for annotation fields that are actually present "
    "(title as topic, or method as method). "
    "Mark `[MATERIAL GAP: key findings of <source>]` for the author. "
    "Do not state a finding. "
    "Do not infer a contribution, result, or finding from title or method, "
    "including as a labeled hypothesis: title and method are not evidence of "
    "what the source found."
)


def gap_required(issue: str) -> bool:
    """The key-findings gap applies only when that field is missing."""
    return issue == MISSING_ISSUE


def accepts_handling(cell: str) -> bool:
    """The handling marks the gap and never asserts a finding from title or method."""
    return GAP in cell and not asserts_inference_from_title_or_method(cell)


def test_missing_key_findings_marks_gap_without_stating_a_finding() -> None:
    issue, cell = _missing_findings_row(AGENT.read_text(encoding="utf-8"))
    assert issue == MISSING_ISSUE
    assert GAP in cell
    assert "annotation fields that are actually present" in cell
    assert accepts_handling(cell)


def test_missing_key_findings_cell_matches_the_approved_text() -> None:
    _, cell = _missing_findings_row(AGENT.read_text(encoding="utf-8"))
    assert cell == APPROVED_CELL


def test_present_key_findings_stay_outside_this_row() -> None:
    text = AGENT.read_text(encoding="utf-8")
    issue, cell = _missing_findings_row(text)
    assert "missing Key Findings" in issue
    assert gap_required(issue)
    assert GAP in cell
    # A present Key Findings field is not this row, so the test does not
    # require the gap tag for it or for any neighboring row.
    assert not gap_required("Source annotation with Key Findings present")
    for other_issue, other_cell in _table_rows(text):
        if gap_required(other_issue):
            continue
        assert GAP not in other_cell


def test_title_and_method_are_cited_as_topic_and_method() -> None:
    _, cell = _missing_findings_row(AGENT.read_text(encoding="utf-8"))
    assert "title as topic" in cell
    assert "method as method" in cell
    assert not asserts_inference_from_title_or_method(cell)


def test_infer_likely_contribution_is_rejected() -> None:
    _, cell = _missing_findings_row(AGENT.read_text(encoding="utf-8"))
    assert INFER_LIKELY not in cell
    assert accepts_handling(cell)
    assert not accepts_handling(OLD_HANDLING)


BAD_HANDLINGS = (
    OLD_HANDLING,
    "Use the title and method as a likely contribution",
    "Infer a likely finding from the method",
    "Infer a likely **finding** from the method",
    "Infer the source's contribution from title and method",
    "Use Title + Method as evidence of likely contribution",
    "Draft a likely contribution from the title",
    "Report a probable result from the method",
    "From Title + Method, infer what the source likely found",
    "Label an inferred contribution as a hypothesis",
    "Mark the gap, then state the likely findings of the source",
    "A likely contribution may be inferred from the title and method.",
    "The source's result is guessed from its title.",
)

# Compliant wordings the check must not reject (no false alarm on a merge of
# two instructions that keeps the gap tag next to the word "present").
GOOD_HANDLINGS = (
    APPROVED_CELL,
    "Cite the source only for annotation fields that are actually present "
    "(title as topic, or method as method), and mark `[MATERIAL GAP: key findings "
    "of <source>]` for the author. Do not state a finding. Do not infer a "
    "contribution from title or method.",
)


def test_predicate_catches_regressed_handling_cells() -> None:
    """Rewordings of the pre-#993 behavior fail, including the ones that keep the
    gap tag and the 'actually present' phrase (a tripwire, not a proof)."""
    _, cell = _missing_findings_row(AGENT.read_text(encoding="utf-8"))
    keep = f"Cite only annotation fields that are actually present. Mark `{GAP}`. "
    for bad in BAD_HANDLINGS:
        assert asserts_inference_from_title_or_method(bad), bad
        assert not accepts_handling(keep + bad), bad
    assert accepts_handling(cell)
    for good in GOOD_HANDLINGS:
        assert accepts_handling(good), good
