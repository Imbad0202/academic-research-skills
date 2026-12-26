"""Regression tests for review routing and pipeline integrity gates (#1364)."""

from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
PIPELINE = ROOT / "academic-pipeline"
FAIL_LOOP = "`../references/pipeline_state_machine.md` § Integrity Check FAIL Loop"


def _section(path: Path, start: str, end: str) -> str:
    _, found_start, rest = path.read_text(encoding="utf-8").partition(start + "\n")
    body, found_end, _ = rest.partition("\n" + end)
    assert found_start and found_end, f"{path.name}: {start!r} to {end!r} not found"
    return body


def _table_rows(section: str) -> list[list[str]]:
    return [
        [cell.strip() for cell in line.strip().strip("|").split("|")]
        for line in section.splitlines()
        if line.lstrip().startswith("|")
    ]


def test_review_only_routes_to_paper_reviewer() -> None:
    registry = ROOT / "MODE_REGISTRY.md"
    deep_modes = _section(registry, "## deep-research (8 modes)", "## academic-paper")
    reviewer_modes = _section(
        registry, "## academic-paper-reviewer (6 modes)", "## academic-pipeline"
    )
    [deep_review] = [row for row in _table_rows(deep_modes) if row[0] == "`review`"]
    [full_review] = [row for row in _table_rows(reviewer_modes) if row[0] == "`full`"]
    assert '"review this paper"' in full_review[-1]
    assert '"review this paper"' not in deep_review[-1].lower()

    guide = ROOT / "deep-research/references/mode_selection_guide.md"
    deep_review_guide = _section(guide, "### review mode (Source Evaluation)", "### lit-review")
    assert '"review this paper"' not in deep_review_guide.lower()
    assert '"Evaluate this paper before citing it"' in deep_review_guide
    assert "even when the user names `deep-research` `review` mode" in deep_review_guide
    assert "revise original paper" not in guide.read_text(encoding="utf-8")
    routes = _table_rows(
        _section(guide, "## Common Misselection Scenarios", "## Mode Transitions")
    )
    [review_route] = [row for row in routes if row[0] == '"Review this paper"']
    assert review_route[2] == "`academic-paper-reviewer` (full)"

    exclusions = _section(
        PIPELINE / "SKILL.md", "### Non-Trigger Scenarios", "### Trigger Exclusions"
    )
    assert ["Only need to review a paper", "`academic-paper-reviewer`"] in _table_rows(
        exclusions
    )


def test_intake_routes_paper_with_prior_report_to_stage_2_5() -> None:
    intake = _section(
        PIPELINE / "SKILL.md", "### Step 1: INTAKE & DETECTION", "### Step 2:"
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
        PIPELINE / "references/pipeline_state_machine.md",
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
    assert "for integrity verification or pipeline review" in precondition
    assert "with or without a prior integrity report" in precondition
    assert "confirms Stage 2.5 entry" in precondition
    assert "`experiment_intake_declaration` is recorded" in precondition
    assert "required experiment provenance is supplied" in precondition

    [stage_3] = [row for row in rows if row[:2] == ["checkpoint", "Stage 3"]]
    assert "User confirms" in stage_3[2]
    assert "PASS" in stage_3[2]
    assert "Integrity Check FAIL Loop" in stage_3[2]
    assert "Integrity Check FAIL Loop" in stage_3[3]

    fail_loop = _section(
        PIPELINE / "references/pipeline_state_machine.md",
        "### Integrity Check FAIL Loop",
        "### Session Interruption",
    )
    assert "After the first FAIL and three correction rounds without a PASS" in fail_loop
    assert "explicit, recorded user decision" in fail_loop
    assert '"partially unverified" warning' in fail_loop
    assert "#929" in fail_loop

    reviewer = (ROOT / "academic-paper-reviewer/SKILL.md").read_text(encoding="utf-8")
    [handoff] = [
        row
        for row in _table_rows(reviewer)
        if "Upstream: integrity check -> reviewer" in row[0]
    ]
    assert "Integrity Check FAIL Loop" in handoff[1]


def test_stage_1_cannot_bypass_stage_2_5() -> None:
    prohibited = _section(
        PIPELINE / "references/pipeline_state_machine.md",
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
        PIPELINE / "examples/mid_entry_example.md",
        "## Pipeline Execution Log",
        "### Stage 3: REVIEW",
    )
    assert "- Entry point: Stage 2.5 (INTEGRITY)" in before_review
    _, heading, integrity = before_review.partition("\n### Stage 2.5: INTEGRITY\n")
    assert heading, "The example must run Stage 2.5 before Stage 3"
    _, passed, checkpoint = integrity.partition("Integrity Report (Pre): PASS")
    assert passed, "The example must pass Stage 2.5 before review"
    assert "**User**: Proceed with quick review." in checkpoint


def test_mid_entry_example_verifies_final_draft_before_conversion() -> None:
    example = PIPELINE / "examples/mid_entry_example.md"
    before_finalize = _section(
        example,
        "### Stage 3': RE-REVIEW (full mode, Loop 1)",
        "### Stage 5: FINALIZE (format-convert mode)",
    )
    _, final_gate, integrity = before_finalize.partition(
        "\n### Stage 4.5: FINAL INTEGRITY\n"
    )
    assert final_gate, "The example must run Stage 4.5 before Stage 5"
    assert "integrity_verification_agent with the author-updated final draft" in integrity
    _, passed, checkpoint = integrity.partition("Integrity Report (Final): PASS")
    assert passed, "The example must pass Stage 4.5 before finalization"
    assert "**User**: Proceed to Stage 5 with APA 7.0 citations." in checkpoint
    finalize = _section(
        example,
        "### Stage 5: FINALIZE (format-convert mode)",
        "### Orchestrator: Pipeline Complete",
    )
    assert "Converting the Stage 4.5-verified draft." in finalize


def test_mid_entry_example_waits_for_card_acceptance_before_dispatch() -> None:
    quick_review = _section(
        PIPELINE / "examples/mid_entry_example.md",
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

def test_review_round3_consistency_fixes() -> None:
    orchestrator = (PIPELINE / "agents/pipeline_orchestrator_agent.md").read_text(encoding="utf-8")
    assert "apply only inside `academic-pipeline`" in orchestrator
    [fail_loop] = [row for row in _table_rows(orchestrator) if row[0] == "Integrity check FAIL loop"]
    assert FAIL_LOOP in fail_loop[1]

    state_machine = (PIPELINE / "references/pipeline_state_machine.md").read_text(encoding="utf-8")
    assert "§ Integrity Check FAIL Loop" in state_machine

    deep_skill = (ROOT / "deep-research/SKILL.md").read_text(encoding="utf-8")
    assert "explicitly requesting deep-research review mode" not in deep_skill
    [deep_review] = [row for row in _table_rows(deep_skill) if row[0] == "`review`"]
    assert "Source reliability assessment" in deep_review

    guide_path = ROOT / "deep-research/references/mode_selection_guide.md"
    assert "explicitly requesting deep-research review mode" not in guide_path.read_text(encoding="utf-8")
    for flow, question in (
        (_section(ROOT / "deep-research/SKILL.md", "## Mode Selection Guide", "## Operational Modes"),
         "Already have a clear research question?"),
        (_section(guide_path, "## Decision Flowchart", "---"), "Have a clear research question?"),
    ):
        assert flow.index("Evaluating whether a source can be relied on?") < flow.index(question)
        assert "routes to academic-paper-reviewer, even if review mode is named" in flow

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert '"Review this paper\'s research quality"' not in readme
    assert '"Evaluate this paper before citing it"' in readme

    example = (PIPELINE / "examples/mid_entry_example.md").read_text(encoding="utf-8")
    assert "Phase 0 Coverage & Reviewer Card Approval" in example
    assert example.index("Phase 0 Coverage & Reviewer Card Approval") < example.index("**5 Review Reports Compiled:**")
    assert "Tortured-phrase advisory (#660)" in example
    assert "Cross-document consistency advisory (#672)" in example
    assert example.index("Cross-document consistency advisory (#672)") < example.index("Confirm proceeding to Stage 5")


def test_failed_integrity_checks_point_to_the_one_fail_loop_rule() -> None:
    skill = (PIPELINE / "SKILL.md").read_text(encoding="utf-8")
    failures = {
        (row[0], row[1]): row[2]
        for row in _table_rows(skill)
        if row[0] in ("Stage 2.5", "Stage 4.5") and "FAIL" in row[1]
    }
    assert set(failures) == {
        ("Stage 2.5", "Still FAIL after 3 correction rounds"),
        ("Stage 4.5", "Final verification FAIL"),
    }
    [iron_rule] = [line for line in skill.splitlines() if "Stage 4.5 must reach a recorded terminal resolution" in line]
    for text in (*failures.values(), iron_rule):
        assert "`references/pipeline_state_machine.md` § Integrity Check FAIL Loop" in text

    agent = (PIPELINE / "agents/integrity_verification_agent.md").read_text(encoding="utf-8")
    for stage in ("**Stage 3 (REVIEW) entry requires PASS", "**Stage 5 (FINALIZE) entry requires PASS"):
        [entry] = [line for line in agent.splitlines() if stage in line]
        assert FAIL_LOOP in entry
    [last_step] = [line for line in agent.splitlines() if line.startswith("6. Still not passed after 3 rounds")]
    assert last_step.partition(" -> ")[2] == FAIL_LOOP.replace("`", "")  # Inside a code block, so without backticks.

    protocol = PIPELINE / "references/integrity_review_protocol.md"
    first = _section(protocol, "## Stage 2.5: First Integrity Check (Pre-Review Integrity)", "## Stage 4.5")
    final = _section(protocol, "## Stage 4.5: Final Integrity Check (Post-Revision Final Check)", "## Tortured")
    for section, rule in (
        (first, "- FAIL after 3 correction rounds"),
        (final, "- FAIL after 3 correction rounds"),
        (final, "**IRON RULE**: Stage 5 entry requires"),
    ):
        [line] = [line for line in section.splitlines() if rule in line]
        assert "`pipeline_state_machine.md` § Integrity Check FAIL Loop" in line

    gate = _section(
        PIPELINE / "examples/integrity_failure_recovery.md", "### 5. The Integrity Gate Cannot Be Skipped", "### 6."
    )
    assert FAIL_LOOP in gate
    assert "until the integrity check returns PASS" not in gate
