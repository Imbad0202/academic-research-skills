"""Regression tests for the mandatory pre-review integrity gate (#1364)."""

from pathlib import Path


PIPELINE = Path(__file__).resolve().parent.parent / "academic-pipeline"


def _section(path: str, start: str, end: str) -> str:
    markdown = (PIPELINE / path).read_text(encoding="utf-8")
    return markdown.split(start + "\n", 1)[1].split("\n" + end, 1)[0]


def _table_rows(section: str) -> list[list[str]]:
    return [
        [cell.strip() for cell in line.strip().strip("|").split("|")]
        for line in section.splitlines()
        if line.lstrip().startswith("|")
    ]


def test_intake_routes_paper_with_prior_report_to_stage_2_5() -> None:
    intake = _section(
        "SKILL.md", "### Step 1: INTAKE & DETECTION", "### Step 2:"
    )
    routes = [
        line.strip().split("-->", 1)
        for line in intake.splitlines()
        if line.lstrip().startswith("- ") and "-->" in line
    ]
    assert all(
        destination.strip().split(" (", 1)[0] != "Stage 3"
        for _, destination in routes
    ), "Fresh intake must not route directly to Stage 3"
    draft_routes = [
        (condition, destination)
        for condition, destination in routes
        if condition.startswith("- Has paper draft")
    ]
    assert len(draft_routes) == 1
    condition, destination = draft_routes[0]
    assert "with or without a prior integrity report" in condition
    assert destination.strip() == "Stage 2.5 (INTEGRITY)"


def test_legal_transitions_require_stage_2_5_at_intake() -> None:
    normal_flow = _section(
        "references/pipeline_state_machine.md",
        "### Normal Flow Transitions",
        "### Special Flow Transitions",
    )
    rows = _table_rows(normal_flow)
    assert not any(
        row[:2] == ["INIT", "Stage 3"] for row in rows
    ), "INIT must not transition directly to Stage 3"
    integrity_entries = [row for row in rows if row[:2] == ["INIT", "Stage 2.5"]]
    assert len(integrity_entries) == 1
    _, _, precondition, _ = integrity_entries[0]
    assert "complete paper draft" in precondition
    assert "with or without a prior integrity report" in precondition
    assert "confirms Stage 2.5 entry" in precondition
    assert "`experiment_intake_declaration` is recorded" in precondition
    assert "required experiment provenance is supplied" in precondition

    [stage_3] = [row for row in rows if row[:2] == ["checkpoint", "Stage 3"]]
    assert "User confirms" in stage_3[2]
    assert "PASS" in stage_3[2]
    assert "recorded decision to continue after three failed integrity rounds" in stage_3[2]
    assert '"partially unverified" warning' in stage_3[3]


def test_stage_1_cannot_bypass_stage_2_5() -> None:
    prohibited = _section(
        "references/pipeline_state_machine.md",
        "### Prohibited Transitions (Illegal)",
        "## Stage 5 and Stage 6 Boundary Semantics",
    )
    reasons = [
        row[2]
        for row in _table_rows(prohibited)
        if row[:2] == ["Stage 1", "Stage 3"]
    ]
    assert len(reasons) == 1
    assert "Stage 3 requires the Stage 2.5 checkpoint." in reasons[0]


def test_mid_entry_example_runs_integrity_before_review() -> None:
    before_review = _section(
        "examples/mid_entry_example.md",
        "## Pipeline Execution Log",
        "### Stage 3: REVIEW",
    )
    assert "- Entry point: Stage 2.5 (INTEGRITY)" in before_review
    _, heading, integrity = before_review.partition("\n### Stage 2.5: INTEGRITY\n")
    assert heading, "The example must run Stage 2.5 before Stage 3"
    assert "Integrity Report (Pre): PASS" in integrity


def test_mid_entry_example_waits_for_card_acceptance_before_dispatch() -> None:
    quick_review = _section(
        "examples/mid_entry_example.md",
        "### Stage 3: REVIEW (quick mode)",
        "**Journal-Fit Reviewer Quick Assessment:**",
    )
    before_dispatch, dispatch, _ = quick_review.partition(
        "eic_agent executing quick assessment"
    )
    assert dispatch, "The example must dispatch the quick reviewer"
    assert "Reviewer Configuration Cards" in before_dispatch
    assert "**User**: I accept the cards as shown." in before_dispatch
    assert (
        before_dispatch.index("**Field Analysis (quick version):**")
        < before_dispatch.index("Reviewer Configuration Cards")
        < before_dispatch.index("**User**: I accept the cards as shown.")
    )
