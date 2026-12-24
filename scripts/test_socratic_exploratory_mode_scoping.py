"""Contract tests for #991: Socratic rules that must not fire in exploratory mode.

The Behavioral Differences table and Anti-Premature-Closure Rules in
`deep-research/agents/socratic_mentor_agent.md` say exploratory mode never
auto-advances a layer, never auto-ends on convergence signals, and never uses
closing phrases. These file-content tests pin that the later rules (Forced
Advancement, Auto-End condition 2, the Convergence Rules, the stagnation
message) are scoped so they do not contradict those exceptions.

Run standalone:
    python -m pytest scripts/test_socratic_exploratory_mode_scoping.py -q
"""
from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MENTOR = REPO_ROOT / "deep-research" / "agents" / "socratic_mentor_agent.md"

SCOPE = "goal-oriented mode only"
# Closing phrases from the exploratory Anti-Premature-Closure Rules list.
PROHIBITED = (
    "natural stopping point",
    "shall i write this up",
    "want me to summarize",
    "we've covered a lot",
    "to wrap up",
    "move things along",
)


def _line(text: str, marker: str) -> str:
    hits = [ln for ln in text.splitlines() if marker in ln]
    return hits[0] if len(hits) == 1 else ""


def _errors(text: str) -> list[str]:
    errors: list[str] = []
    forced = _line(text, "**Forced Advancement**")
    if SCOPE not in forced:
        errors.append("Forced Advancement is not scoped to goal-oriented mode")
    cond2 = _line(text, "**Convergence**")
    if SCOPE not in cond2:
        errors.append("Auto-End condition 2 is not scoped to goal-oriented mode")
    three = _line(text, "**3+ signals active**")
    if SCOPE not in three:
        errors.append("Convergence Rules '3+ signals' is not scoped to goal-oriented mode")
    four = _line(text, "**All 4 signals active**")
    if SCOPE not in four:
        errors.append("Convergence Rules 'All 4 signals' is not scoped to goal-oriented mode")

    m = re.search(r"\*\*Rounds without new INSIGHT exceed threshold.*?\n(?:  - .*\n)+", text)
    block = m.group(0) if m else ""
    expl = next((ln for ln in block.splitlines() if ln.lstrip().startswith("- Exploratory mode")), "")
    goal = next((ln for ln in block.splitlines() if ln.lstrip().startswith("- Goal-oriented mode")), "")
    if not expl:
        errors.append("no separate exploratory stagnation message")
    if not goal:
        errors.append("no goal-oriented stagnation message")
    quoted = re.findall(r'"([^"]+)"', expl)
    for phrase in PROHIBITED:
        if any(phrase in q.lower() for q in quoted):
            errors.append(f"exploratory stagnation message uses prohibited phrase: {phrase}")
    if not quoted:
        errors.append("exploratory stagnation message has no quoted text")
    elif not any("switch" in q.lower() and "full research mode" in q.lower() for q in quoted):
        errors.append("exploratory stagnation message does not offer the switch to full research mode")
    elif not any("keep exploring" in q.lower() for q in quoted):
        errors.append("exploratory stagnation message does not leave the user the choice to keep exploring")
    cond3 = _line(text, "**Stagnation**:")
    if "offer only" not in cond3:
        errors.append("Auto-End condition 3 does not say the exploratory stagnation case is an offer only")
    return errors


def _text() -> str:
    return MENTOR.read_text(encoding="utf-8")


def _swap(text: str, old: str, new: str) -> str:
    """replace() that fails loudly when the target text moved, so a reworded
    source cannot turn a mutation test into a silent no-op."""
    assert old in text, f"mutation target not found: {old!r}"
    return text.replace(old, new)


def test_current_mentor_file_is_scoped() -> None:
    assert _errors(_text()) == []


def test_forced_advancement_unscoping_is_detected() -> None:
    text = _swap(_text(), "**Forced Advancement** (goal-oriented mode only):", "**Forced Advancement**:")
    assert "Forced Advancement is not scoped to goal-oriented mode" in _errors(text)


def test_auto_end_condition_2_unscoping_is_detected() -> None:
    text = _swap(_text(), "**Convergence** (goal-oriented mode only):", "**Convergence**:")
    assert "Auto-End condition 2 is not scoped to goal-oriented mode" in _errors(text)


def test_convergence_rules_unscoping_is_detected() -> None:
    text = _swap(_text(), "**3+ signals active** (goal-oriented mode only)", "**3+ signals active**")
    text = _swap(text, "**All 4 signals active** (goal-oriented mode only)", "**All 4 signals active**")
    errs = _errors(text)
    assert any("'3+ signals'" in e for e in errs)
    assert any("'All 4 signals'" in e for e in errs)


def test_exploratory_stagnation_closing_phrase_is_detected() -> None:
    text = _swap(
        _text(),
        "We haven't landed on a new angle in a while.",
        "We've reached a natural stopping point.",
    )
    assert any("prohibited phrase" in e for e in _errors(text))


def test_shared_stagnation_message_regression_is_detected() -> None:
    """Reverting to the single shared message (no exploratory variant) fails."""
    text = re.sub(r"\n  - Exploratory mode[^\n]*", "", _text())
    assert "no separate exploratory stagnation message" in _errors(text)


def test_exploratory_stagnation_message_that_ends_the_dialogue_is_detected() -> None:
    """A message with no phrase from the prohibited list but no switch offer and
    no way to keep exploring still fails."""
    text = _swap(
        _text(),
        "We haven't landed on a new angle in a while. Want me to switch to full research mode with what we have, or would you rather keep exploring this?",
        "Let's end the dialogue here.",
    )
    errs = _errors(text)
    assert "exploratory stagnation message does not offer the switch to full research mode" in errs


def test_exploratory_stagnation_without_keep_exploring_choice_is_detected() -> None:
    text = _swap(
        _text(),
        ", or would you rather keep exploring this?",
        ".",
    )
    assert "exploratory stagnation message does not leave the user the choice to keep exploring" in _errors(text)


def test_auto_end_condition_3_offer_only_removal_is_detected() -> None:
    text = _swap(
        _text(),
        "In exploratory mode this is an offer only:",
        "In exploratory mode this is:",
    )
    assert any("condition 3" in e for e in _errors(text))
