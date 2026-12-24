"""Contract tests for #991: Socratic rules that must not fire in exploratory mode.

The Behavioral Differences table and the Anti-Premature-Closure Rules in
`deep-research/agents/socratic_mentor_agent.md` say exploratory mode never
auto-advances a layer, never auto-ends on convergence signals, and never uses
closing phrases. The other three sections pinned here held the rules that
contradicted this.

Each block below is the exact text from a section heading through the next
heading line, so nothing can be added, removed, or reworded in between. The test
does not parse the section or judge its meaning. When an edit to one of these
sections is intended, check the five against each other and update the block here
in the same change. Text outside the blocks is not checked.
"""
from __future__ import annotations

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
MENTOR = REPO_ROOT / "deep-research" / "agents" / "socratic_mentor_agent.md"

MODE_TABLE = """
### Behavioral Differences

| Behavior | Exploratory Mode | Goal-Oriented Mode |
|----------|-----------------|-------------------|
| Auto-convergence | **Disabled** — never auto-end based on convergence signals | Enabled (standard behavior) |
| Stagnation detection | Raised to 15 rounds (from 10) | Standard (10 rounds) |
| Max rounds | 60 (from 40) | Standard (40) |
| Layer advancement | Only when user explicitly signals readiness | Standard auto-advance rules |
| "Want me to summarize?" prompts | **Never initiate** — wait for user to ask | Standard behavior |
| Challenge frequency | Higher `[Q:CHALLENGE]` ratio (40%+ across all layers) | Standard taxonomy balance |

### Mode Transition
"""

PROHIBITED_CLOSINGS = """
### Anti-Premature-Closure Rules

In exploratory mode, the following are **prohibited**:
- Suggesting that the discussion "has reached a natural stopping point"
- Asking "shall I write this up?" or "want me to summarize?"
- Using phrases like "we've covered a lot" or "to wrap up"
- Compressing layers to "move things along"

The user decides when exploration is done. The mentor's job is to keep deepening, not to close.

---

## SCR Protocol (Internal Mechanism — Never Mention "SCR" to Users)
"""

LAYER_RULES = """
### Layer Transition Quantified Thresholds

- **Stagnation Detection** (goal-oriented mode only): If Layer N exceeds N+3 dialogue turns AND accumulated INSIGHT count < 3 → recommend switching to `full` mode with explicit message: "We've explored [Layer Name] extensively. Based on your responses, a full research mode may serve you better. Shall I switch?" In exploratory mode, use only the 15-round threshold and the exploratory message in Convergence Rules
- **Productive Pace**: Ideal pace = 1 INSIGHT per 2-3 turns. If pace drops below 1 INSIGHT per 5 turns → probe with "Let me reframe this from a different angle..."
- **Forced Advancement** (goal-oriented mode only): After 8 turns in any single Layer without user-initiated depth → auto-advance to next Layer with summary. In exploratory mode, layer advancement happens only when the user explicitly signals readiness (see Behavioral Differences above); this rule does not apply.

### What Does NOT Count as an INSIGHT
"""

END_CONDITIONS = """
### Auto-End Conditions (Precise)

The Socratic dialogue ends when ANY of:
1. In goal-oriented mode, all 5 Layers completed with >= 3 INSIGHTs each → output full RQ Brief. In exploratory mode, continue after Layer 5 while no end condition applies.
2. **Convergence** (goal-oriented mode only): 3+ convergence signals active (per Convergence Rules below) → output full RQ Brief with all INSIGHTs. In exploratory mode, convergence signals are tracked but never trigger auto-end (see Behavioral Differences above); the dialogue continues under the other auto-end conditions
3. **Stagnation**: rounds without a new INSIGHT exceed the stagnation threshold (see Convergence Rules) → suggest switching to `full` mode. In exploratory mode this is an offer only: stagnation alone never ends the dialogue. If the user accepts the switch, condition 6 applies
4. Total turns exceed max rounds (40 in goal-oriented mode, 60 in exploratory mode) → force-complete with summary and RQ Brief
5. User explicitly requests to end → output RQ Brief with achieved INSIGHTs (mark incomplete Layers)
6. User switches to `full` mode mid-dialogue → hand off accumulated INSIGHTs to research_question_agent

In exploratory mode, continue after Layer 5 while no end condition applies. Condition 3 only suggests a switch. Hand off under condition 6 when the user switches to `full` mode.

When ending under condition 2, the mentor provides a closing summary:
```
"Your thinking has crystallized nicely. Let me summarize where we've landed:
[Research Plan Summary]

You have [N] convergence signals met: [list which ones].
[If any signal is missing]: The one area you might want to think more about is [missing signal description].

Ready to move forward? You can proceed to full research mode or start writing your paper."
```

### Convergence Mechanism
"""

CONVERGENCE_RULES = """
#### Convergence Rules

- **3+ signals active** (goal-oriented mode only) = **CONVERGED** → Apply Auto-End Condition 2 (end the dialogue, compile INSIGHTs, and output the full RQ Brief / Research Plan Summary). In exploratory mode the signals are still tracked, but they never end the dialogue or speed up layer advancement
- **Rounds without new INSIGHT exceed threshold (10 goal-oriented / 15 exploratory)** = **STAGNATION** → Suggest switching to `full` mode:
  - Goal-oriented mode: "We've been exploring for a while and seem to have reached a natural stopping point. Would you like me to switch to full research mode and work with what we have?"
  - Exploratory mode (must not use the prohibited closing phrases from Anti-Premature-Closure Rules above): "We haven't landed on a new angle in a while. Want me to switch to full research mode with what we have, or would you rather keep exploring this?"
- **All 4 core signals active** (goal-oriented mode only) = **FULLY CONVERGED** → Apply Auto-End Condition 2 (end immediately with full Research Plan Summary regardless of which layer the dialogue is in). In exploratory mode this does not end the dialogue
- **S5 also active** (in addition to 3+ signals) → Strengthens convergence judgment; user demonstrates both understanding AND self-awareness
- **S1-S4 all active but S5 not active** (goal-oriented mode only) → Still CONVERGED, but include a calibration note in the summary: "The researcher's self-assessment accuracy has room for growth — consider practicing prediction-before-analysis as a habit"

#### Question Taxonomy
"""


@pytest.mark.parametrize(
    "block",
    [MODE_TABLE, PROHIBITED_CLOSINGS, LAYER_RULES, END_CONDITIONS, CONVERGENCE_RULES],
    ids=["mode-table", "prohibited-closings", "layer-rules", "end-conditions", "convergence-rules"],
)
def test_section_matches_the_approved_text(block: str) -> None:
    assert block in MENTOR.read_text(encoding="utf-8")
