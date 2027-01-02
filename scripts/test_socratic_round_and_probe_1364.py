"""Regression tests for Socratic round limits and Reading Probe status (#1364 items 17-20, 22-23)."""

from __future__ import annotations

import re
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
MENTOR = REPO_ROOT / "deep-research" / "agents" / "socratic_mentor_agent.md"
FRAMEWORK = REPO_ROOT / "deep-research" / "references" / "socratic_questioning_framework.md"
PROTOCOL = REPO_ROOT / "deep-research" / "references" / "socratic_mode_protocol.md"
FAILURE_PATHS = REPO_ROOT / "deep-research" / "references" / "failure_paths.md"
SKILL = REPO_ROOT / "deep-research" / "SKILL.md"
PROCESS_SUMMARY = REPO_ROOT / "academic-pipeline" / "references" / "process_summary_protocol.md"
PIPELINE = REPO_ROOT / "academic-pipeline" / "references" / "pipeline_state_machine.md"
PAPER_FAILURES = REPO_ROOT / "academic-paper" / "references" / "failure_paths.md"

_TEN_ROUNDS = re.compile(r"\b10\s+rounds?\b", re.IGNORECASE)
_ROUND_LIMIT = re.compile(r"\b\d+-round\s+limit\b", re.IGNORECASE)
_ROUND_COUNT = re.compile(r"\b\d+[ -]+(?:total )?rounds?\b", re.IGNORECASE)
_TRANSITION_EXPLORATORY_RULE = re.compile(
    r"otherwise\s+`?not_fired_exploratory_mode`?\s+if\s+the\s+intent\s+at\s+the\s+transition\s+was\s+exploratory,"
    r"\s+whether\s+or\s+not\s+a\s+paper\s+had\s+been\s+cited;\s+otherwise\s+`?not_fired_no_citation`?",
    re.IGNORECASE,
)
_EARLY_EXPLORATORY_RULE = re.compile(
    r"use\s+`?not_fired_exploratory_mode`?\s+if\s+the\s+final\s+intent\s+was\s+exploratory",
    re.IGNORECASE,
)


def _between(text: str, start: str, end: str) -> str:
    start_at = text.index(start)
    end_at = text.index(end, start_at + len(start))
    return text[start_at:end_at]


def _table_rows(section: str) -> list[list[str]]:
    return [
        [cell.strip() for cell in line.strip().strip("|").split("|")]
        for line in section.splitlines()
        if line.lstrip().startswith("|")
    ]


def _check_framework(text: str) -> list[str]:
    errors: list[str] = []
    section = _between(
        text,
        "## Design Alignment with AI Learning Guidance Engines",
        "## SCR Overlay Protocol",
    )
    rows = [row for row in _table_rows(section) if row[0] == "Convergence mechanism"]
    if len(rows) != 1:
        return ["framework: missing Convergence mechanism row"]
    _, mentor_cell, engine_cell = rows[0]
    if _ROUND_LIMIT.search(mentor_cell):
        errors.append("framework: Socratic Mentor row still states a hardcoded round limit")
    if "socratic_mentor_agent.md" not in mentor_cell:
        errors.append("framework: Socratic Mentor row missing authority pointer")
    if "Auto-End Conditions (Precise)" not in mentor_cell or "Convergence Rules" not in mentor_cell:
        errors.append("framework: Socratic Mentor row missing section pointers")
    if engine_cell != "10-round limit":
        errors.append("framework: ai-study-learn-engine column should keep its 10-round limit")
    return errors


def _check_protocol(text: str) -> list[str]:
    errors: list[str] = []
    section = _between(text, "## Dialogue Management Rules", "## Reading Probe")
    if _TEN_ROUNDS.search(section):
        errors.append("protocol: Dialogue Management Rules still hardcodes 10 rounds")
    if "stagnation threshold" not in section:
        errors.append("protocol: Dialogue Management Rules missing stagnation threshold trigger")
    if "socratic_mentor_agent.md" not in section or "Convergence Rules" not in section:
        errors.append("protocol: Dialogue Management Rules missing Convergence Rules pointer")
    if "Auto-End Conditions" not in section:
        errors.append("protocol: Dialogue Management Rules missing Auto-End Conditions pointer")
    return errors


def _check_failure_paths(text: str) -> list[str]:
    errors: list[str] = []
    f6 = _between(text, "### F6:", "### F7:")
    triggers = _between(f6, "**Trigger Conditions**:", "**User Notification Message**:")
    if _TEN_ROUNDS.search(triggers):
        errors.append("failure_paths: F6 Trigger Conditions still hardcodes 10 rounds")
    if "socratic_mentor_agent.md" not in triggers or "Convergence Rules" not in triggers:
        errors.append("failure_paths: F6 Trigger Conditions missing Convergence Rules pointer")
    return errors


def _check_skill_failure_table(text: str) -> list[str]:
    errors: list[str] = []
    section = _between(text, "## Failure Paths", "## Literature Monitoring")
    rows = [row for row in _table_rows(section) if row[0] == "Socratic non-convergence"]
    if len(rows) != 1:
        return ["skill: missing Socratic non-convergence row"]
    _, trigger_cell, _ = rows[0]
    if _TEN_ROUNDS.search(trigger_cell):
        errors.append("skill: Socratic non-convergence row still hardcodes 10 rounds")
    if "socratic_mentor_agent.md" not in trigger_cell:
        errors.append("skill: Socratic non-convergence row missing authority pointer")
    return errors


def _check_reading_probe_statuses(mentor_text: str, summary_text: str) -> list[str]:
    errors: list[str] = []
    section = _between(
        mentor_text,
        "### Research Plan Summary Subsection",
        "## Optional Adjacent-Framing Probe Layer",
    )
    match = re.search(r"^Probe status:\s*<([^>]+)>", section, re.MULTILINE)
    if not match:
        return ["mentor: Probe status template line missing"]
    statuses = [part.strip() for part in match.group(1).split("|")]
    expected = [
        "fired",
        "not_fired_no_citation",
        "not_fired_exploratory_mode",
        "not_fired_ended_early",
    ]
    if statuses != expected:
        errors.append(f"mentor: unexpected Probe status values {statuses!r}, expected {expected!r}")
    prose_after_block = section.split("```", 2)[-1]
    if "not_fired_ended_early" not in prose_after_block:
        errors.append("mentor: missing prose explanation for not_fired_ended_early")
    transition_guard = "Only if the session ended before that transition"
    transition_prose = prose_after_block.split(transition_guard, 1)[0]
    if not _TRANSITION_EXPLORATORY_RULE.search(transition_prose):
        errors.append("mentor: missing transition status rule when the probe does not fire")
    if transition_guard not in prose_after_block:
        errors.append("mentor: final intent must not override the transition status")
        early_end_prose = ""
    else:
        early_end_prose = prose_after_block.split(transition_guard, 1)[1]
    if not _EARLY_EXPLORATORY_RULE.search(early_end_prose):
        errors.append("mentor: missing exploratory precedence rule for not_fired_ended_early")
    if "not_fired_*" not in summary_text:
        errors.append("process_summary: missing wildcard not_fired_* pickup rule")
    return errors


def test_items_17_to_20_are_aligned() -> None:
    assert _check_framework(FRAMEWORK.read_text(encoding="utf-8")) == []
    assert _check_protocol(PROTOCOL.read_text(encoding="utf-8")) == []
    assert _check_failure_paths(FAILURE_PATHS.read_text(encoding="utf-8")) == []
    assert _check_skill_failure_table(SKILL.read_text(encoding="utf-8")) == []
    assert (
        _check_reading_probe_statuses(
            MENTOR.read_text(encoding="utf-8"),
            PROCESS_SUMMARY.read_text(encoding="utf-8"),
        )
        == []
    )


def test_pipeline_timeout_uses_the_research_stagnation_threshold() -> None:
    pipeline = PIPELINE.read_text(encoding="utf-8")
    timeout = _between(pipeline, "### Timeout", "### Missing Materials")
    assert "`deep-research/agents/socratic_mentor_agent.md` § Convergence Rules" in timeout
    assert "INSIGHT" in timeout
    assert not _ROUND_COUNT.search(timeout)


def test_both_f8_triggers_use_the_paper_mentors_total_round_rule() -> None:
    paper = PAPER_FAILURES.read_text(encoding="utf-8")
    overview = _between(paper, "## Failure Path Overview", "## Detailed Handling Strategies")
    [f8] = [row for row in _table_rows(overview) if row[0] == "F8"]
    details = _between(paper, "### F8:", "### F9:")
    timing = _between(details, "**Trigger Timing**", "**Detection Indicators**")
    for trigger in (f8[2], timing):
        assert "`academic-paper/agents/socratic_mentor_agent.md` § Auto-End Rules" in trigger
        assert "total-round" in trigger
        assert not _ROUND_COUNT.search(trigger)


def test_mutations_are_detected() -> None:
    bad_framework = FRAMEWORK.read_text(encoding="utf-8").replace(
        "See `deep-research/agents/socratic_mentor_agent.md` § Auto-End Conditions (Precise) and § Convergence Rules",
        "15-round limit",
        1,
    )
    assert any("hardcoded round limit" in e for e in _check_framework(bad_framework))

    bad_protocol = PROTOCOL.read_text(encoding="utf-8").replace(
        "If rounds without a new INSIGHT exceed the stagnation threshold",
        "If no convergence after 10 rounds",
        1,
    )
    assert any("10 rounds" in e for e in _check_protocol(bad_protocol))

    bad_f6 = FAILURE_PATHS.read_text(encoding="utf-8").replace(
        "Rounds without a new INSIGHT exceed the stagnation threshold in `deep-research/agents/socratic_mentor_agent.md` § Convergence Rules (see also § Auto-End Conditions (Precise))",
        "Dialogue exceeds 10 rounds",
        1,
    )
    assert any("10 rounds" in e for e in _check_failure_paths(bad_f6))

    bad_mentor = MENTOR.read_text(encoding="utf-8").replace(
        " | not_fired_ended_early",
        "",
        1,
    )
    assert any(
        "unexpected Probe status values" in e
        for e in _check_reading_probe_statuses(bad_mentor, PROCESS_SUMMARY.read_text(encoding="utf-8"))
    )

    late_switch = MENTOR.read_text(encoding="utf-8").replace(
        "Only if the session ended before that transition", "Whenever the session ended", 1
    )
    assert any(
        "final intent" in e
        for e in _check_reading_probe_statuses(late_switch, PROCESS_SUMMARY.read_text(encoding="utf-8"))
    )


def test_exploratory_ended_early_rule_mutation_is_detected() -> None:
    """Changing the early-end exploratory status must fail even though the
    transition-status list earlier in the paragraph still names
    `not_fired_exploratory_mode` (#1184 item 67)."""
    mentor_text = MENTOR.read_text(encoding="utf-8")
    summary_text = PROCESS_SUMMARY.read_text(encoding="utf-8")
    original_rule = "use `not_fired_exploratory_mode` if the final intent was exploratory"
    assert original_rule in mentor_text

    for wrong_status in ("not_fired_ended_early", "not_fired_no_citation"):
        mutated = mentor_text.replace(
            original_rule,
            f"use `{wrong_status}` if the final intent was exploratory",
            1,
        )
        errors = _check_reading_probe_statuses(mutated, summary_text)
        assert any("exploratory precedence" in e for e in errors), (
            f"failed to catch mutation to {wrong_status}: {errors!r}"
        )


def test_transition_status_when_probe_does_not_fire_is_defined() -> None:
    """At the Layer 2 -> Layer 3 transition nothing is emitted when the probe
    does not fire. The mentor text must say how to work the status out, with
    exploratory taking precedence over a missing citation (#1184 item 66)."""
    mentor_text = MENTOR.read_text(encoding="utf-8")
    summary_text = PROCESS_SUMMARY.read_text(encoding="utf-8")
    assert _check_reading_probe_statuses(mentor_text, summary_text) == []

    rule = (
        "otherwise `not_fired_exploratory_mode` if the intent at the transition was exploratory, "
        "whether or not a paper had been cited; otherwise `not_fired_no_citation`"
    )
    assert rule in mentor_text
    swapped = rule.replace("not_fired_exploratory_mode", "TMP").replace(
        "not_fired_no_citation", "not_fired_exploratory_mode"
    ).replace("TMP", "not_fired_no_citation")
    for mutated in (mentor_text.replace(rule, "", 1), mentor_text.replace(rule, swapped, 1)):
        errors = _check_reading_probe_statuses(mutated, summary_text)
        assert any("transition status rule" in e for e in errors), errors
