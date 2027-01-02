#!/usr/bin/env python3
"""Wording pin for the publisher-confirmed DOI-elsewhere outcome (#1159).

Reads only the Verification Outcome section of
deep-research/agents/source_verification_agent.md. The assertions stay inside
the paragraph that states the rule, so a file-wide PLAUSIBLE or DOI_MISMATCH
hit — both already present on main — cannot satisfy them.
"""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
AGENT_PATH = REPO_ROOT / "deep-research" / "agents" / "source_verification_agent.md"

_SECTION_START = "#### Verification Outcome"
_SECTION_END = "### 5. Currency Assessment"
_PARAGRAPH_START = "If Tier 0 did not verify the reference"


def _normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _verification_outcome_section(agent_text: str) -> str:
    start = agent_text.find(_SECTION_START)
    assert start != -1, f"missing {_SECTION_START!r}"
    body_start = start + len(_SECTION_START)
    end = agent_text.find(_SECTION_END, body_start)
    assert end != -1, f"missing {_SECTION_END!r} after {_SECTION_START!r}"
    return agent_text[body_start:end]


def _paragraph_beginning(section: str, prefix: str) -> str:
    for block in re.split(r"\n\s*\n", section):
        normalized = _normalize_whitespace(block)
        if normalized.startswith(prefix):
            return normalized
    raise AssertionError(
        f"no Verification Outcome paragraph begins with {prefix!r}"
    )


def test_publisher_confirmed_work_with_doi_resolving_elsewhere() -> None:
    section = _verification_outcome_section(AGENT_PATH.read_text(encoding="utf-8"))
    paragraph = _paragraph_beginning(section, _PARAGRAPH_START)

    assert (
        "If Tier 0 did not verify the reference (Tier 0 was skipped or the reference did not pass), "
        "the publisher record confirms the cited work and its printed DOI, and no replacement DOI "
        "is confirmed, assign `PLAUSIBLE` when the printed DOI resolves to a different record."
    ) in paragraph
    assert (
        "The same rule applies when the publisher confirms a replacement DOI for the cited work "
        "and that replacement DOI resolves to a different record: assign `PLAUSIBLE`, and read "
        "\"the DOI\" below as the replacement DOI."
    ) in paragraph  # #1184 item 29
    assert (
        "For a replacement DOI, also identify the replacement DOI and the record it resolves to."
    ) in paragraph
    assert "This rule takes precedence over `VERIFIED` even if the title and authors match." in paragraph
    assert (
        "Use bibliographic evidence such as venue, volume, or year to establish "
        "that the DOI points to a different record."
    ) in paragraph
    assert "Treat a landing-page URL difference alone as inconclusive." in paragraph
    assert (
        "Under Flagged Sources (Detail), identify the publisher record, "
        "the printed DOI, and the record it resolves to."
    ) in paragraph
    assert "Retain any `DOI_MISMATCH` flag raised in Tier 0." in paragraph
