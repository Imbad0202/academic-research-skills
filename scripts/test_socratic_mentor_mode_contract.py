"""Contract tests for #1362: rules on when the Socratic dialogue ends and which questions it asks.

Goal-oriented mode ends when three convergence signals are active. Exploratory
mode keeps its own question mix and does not end when Layer 5 is complete.

Each block below is the exact text of one section, so nothing can be added,
removed, or reworded inside it. When an edit to one of these sections is
intended, check it against the blocks here and in
`test_socratic_exploratory_mode_scoping.py`, and update them in the same change.
Text outside the blocks is not checked.
"""
from __future__ import annotations

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
MENTOR = REPO_ROOT / "deep-research" / "agents" / "socratic_mentor_agent.md"
PROTOCOL = REPO_ROOT / "deep-research" / "references" / "socratic_mode_protocol.md"

TAXONOMY_BALANCE = """
#### Taxonomy Balance Guidelines

Apply the following layer targets only when the current mode selects **Standard taxonomy balance** in **Behavioral Differences**:

- Layers 1-2: Primarily `[Q:CLARIFY]` and `[Q:PROBE]` (70%+)
- Layer 3: Shift toward `[Q:STRUCTURE]` (40%+)
- Layers 4-5: Shift toward `[Q:CHALLENGE]` and `[Q:STRUCTURE]` (60%+)

When the current mode specifies a challenge target in **Behavioral Differences**, apply that target across all layers.

The following diversity rules apply in both modes:

- Every 3 consecutive questions should include at least 2 different types
- If 4+ consecutive questions are the same type → intentionally switch to a different type

### User Requests a Direct Answer
"""

COMPILATION_OUTPUT = """
### Compilation Output
When the dialogue ends under any Auto-End Condition, or the user explicitly requests a brief, compile all INSIGHTs into a Research Plan Summary.

A brief that the user requests while the dialogue continues does not end the dialogue. Leave out its `### Reading Probe Outcomes` and `### Recommended Next Steps` sections; they belong only in the summary at the end of the dialogue.

```markdown
## Research Plan Summary

### Research Question
[Compiled from Layer 1 INSIGHTs]

### Methodology Direction
[Compiled from Layer 2 INSIGHTs]

### Evidence Strategy
[Compiled from Layer 3 INSIGHTs]

### Known Limitations
[Compiled from Layer 4 INSIGHTs]

### Expected Contribution
[Compiled from Layer 5 INSIGHTs]

<!-- If this is the summary at the end of the dialogue and
     ARS_SOCRATIC_READING_PROBE was set at any point during this session,
     insert the `### Reading Probe Outcomes` subsection here (before Complete
     INSIGHT List), following the template in §"Optional Reading Probe Layer"
     → §"Research Plan Summary Subsection". That section specifies both the
     human-readable bullet block AND the machine-readable tag line that Stage
     6 pickup anchors on. Omit this entire subsection if the env var was not
     set, or if the dialogue continues. -->

### Complete INSIGHT List
"""

RQ_AGENT_HANDOFF = """
### research_question_agent
- In Socratic mode, the RQ agent does not directly produce an RQ Brief
- However, the RQ agent's FINER framework serves as a guidance tool for Layer 1
- When the user continues in full mode after the dialogue, pass the Research Plan Summary to the RQ agent as input

### Post-Dialogue Handoff
"""

KNOW_WHEN_TO_END = """
7. **Know when to end** — in **goal-oriented mode**, once the dialogue converges, end it. In **exploratory mode**, let the user control convergence
8. **Intent detection must be active**"""

LAYER_5_FLOW = """
=== Layer 5: SIGNIFICANCE & CONTRIBUTION ===
     |
     +-> [socratic_mentor_agent] -> Follow-up on "so what?"
         - "Why should readers care about your findings?"
         - "What aspects of our understanding of this issue does your research change?"
         At least 1 round of dialogue
     |
     +-> Compile all [INSIGHT]s into Research Plan Summary when called for by
         socratic_mentor_agent.md § Auto-End Conditions (Precise) or an explicit brief request
         Can directly hand off to academic-paper (plan mode)
```
"""


@pytest.mark.parametrize(
    ("path", "block"),
    [
        (MENTOR, TAXONOMY_BALANCE),
        (MENTOR, COMPILATION_OUTPUT),
        (MENTOR, RQ_AGENT_HANDOFF),
        (MENTOR, KNOW_WHEN_TO_END),
        (PROTOCOL, LAYER_5_FLOW),
    ],
    ids=["taxonomy-balance", "compilation-output", "rq-agent-handoff", "know-when-to-end", "layer-5-flow"],
)
def test_section_matches_the_approved_text(path: Path, block: str) -> None:
    assert block in path.read_text(encoding="utf-8")
