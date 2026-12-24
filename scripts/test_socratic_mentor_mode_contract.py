"""Regression tests for the Socratic mentor's mode-specific rules (#1362)."""

from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
MENTOR = REPO_ROOT / "deep-research" / "agents" / "socratic_mentor_agent.md"
PROTOCOL = REPO_ROOT / "deep-research" / "references" / "socratic_mode_protocol.md"


def _between(text: str, start: str, end: str) -> str:
    start_at = text.index(start)
    end_at = text.index(end, start_at + len(start))
    return text[start_at:end_at]


def test_convergence_uses_mode_gate_and_ends_goal_oriented() -> None:
    mentor = MENTOR.read_text(encoding="utf-8")
    modes = _between(mentor, "### Behavioral Differences", "### Mode Transition").splitlines()
    conditions = _between(mentor, "### Auto-End Conditions (Precise)", "### Convergence Mechanism")
    convergence = _between(mentor, "#### Convergence Rules", "#### Question Taxonomy")

    assert "| Behavior | Exploratory Mode | Goal-Oriented Mode |" in modes
    assert [line for line in modes if line.startswith("| Auto-convergence |")] == [
        "| Auto-convergence | **Disabled** — never auto-end based on convergence signals | "
        "Enabled (standard behavior) |"
    ]
    assert (
        "2. **Convergence** (goal-oriented mode only): 3+ convergence signals active "
        "(per Convergence Rules below) → output full RQ Brief with all INSIGHTs."
    ) in conditions
    assert "- **3+ signals active** (goal-oriented mode only) = **CONVERGED** → Apply Auto-End Condition 2" in convergence
    assert "may end the dialogue or proceed to remaining layers at a faster pace" not in convergence
    assert "- **All 4 core signals active** (goal-oriented mode only) = **FULLY CONVERGED** → Apply Auto-End Condition 2" in convergence


def test_exploratory_question_mix_overrides_layer_targets() -> None:
    mentor = MENTOR.read_text(encoding="utf-8")
    modes = _between(mentor, "### Behavioral Differences", "### Mode Transition")
    taxonomy = _between(mentor, "#### Taxonomy Balance Guidelines", "### User Requests a Direct Answer")

    assert (
        "| Challenge frequency | Higher `[Q:CHALLENGE]` ratio (40%+ across all layers) | "
        "Standard taxonomy balance |"
    ) in modes.splitlines()
    assert (
        "Apply the following layer targets only when the current mode selects "
        "**Standard taxonomy balance** in **Behavioral Differences**:\n\n"
        "- Layers 1-2: Primarily `[Q:CLARIFY]` and `[Q:PROBE]` (70%+)\n"
        "- Layer 3: Shift toward `[Q:STRUCTURE]` (40%+)\n"
        "- Layers 4-5: Shift toward `[Q:CHALLENGE]` and `[Q:STRUCTURE]` (60%+)"
    ) in taxonomy
    assert "apply that target across all layers" in taxonomy
    assert (
        "The following diversity rules apply in both modes:\n\n"
        "- Every 3 consecutive questions should include at least 2 different types\n"
        "- If 4+ consecutive questions are the same type → intentionally switch to a different type"
    ) in taxonomy


def test_layer_completion_respects_mode() -> None:
    mentor = MENTOR.read_text(encoding="utf-8")
    protocol = PROTOCOL.read_text(encoding="utf-8")
    conditions = _between(mentor, "### Auto-End Conditions (Precise)", "### Convergence Mechanism")
    compilation = _between(mentor, "### Compilation Output", "## Collaboration with Other Agents")
    flow = _between(protocol, "## 5-Layer Dialogue Flow", "## Dialogue Management Rules")

    assert (
        "1. In goal-oriented mode, all 5 Layers completed with >= 3 INSIGHTs each → output full RQ Brief. "
        "In exploratory mode, continue after Layer 5 while no end condition applies."
    ) in conditions.splitlines()
    assert (
        "4. Total turns exceed max rounds (40 in goal-oriented mode, 60 in exploratory mode) "
        "→ force-complete with summary and RQ Brief"
    ) in conditions.splitlines()
    assert (
        "When a brief-producing Auto-End Condition applies (1, 2, 4, or 5) or the user "
        "explicitly requests a brief, compile all INSIGHTs into a Research Plan Summary"
    ) in compilation
    assert "An explicit brief request can be fulfilled without ending the dialogue." in compilation
    assert "Compile all [INSIGHT]s into Research Plan Summary when called for by" in flow
    assert "socratic_mentor_agent.md § Auto-End Conditions" in flow
