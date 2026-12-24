"""The draft writer must not infer findings from a source title or method (#993).

Reads the shipped agent prompt directly. No production helper.

The block below is the exact text from the section heading through the next
heading line, so nothing can be added, removed, or reworded in between. The test
does not parse the section or judge its meaning. When an edit to the section is
intended, confirm that it still never states or infers a finding the annotation
does not carry, and update the block here in the same change. Text outside the
block is not checked.
"""
from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
AGENT = REPO_ROOT / "academic-paper" / "agents" / "draft_writer_agent.md"

APPROVED_SECTION = """
### Poor Quality Output from Upstream Agents

| Issue | Handling |
|------|---------|
| Outline too brief (missing Content Summary) | Infer section content from Literature Matrix, but quality may be reduced |
| Argument Blueprint CER chain lacks sufficient evidence | Draft only what the available evidence supports and mark "[evidence needs strengthening]" for the author; do not substitute hedging for the missing evidence |
| Source annotation missing Key Findings | Cite the source only for annotation fields that are actually present (title as topic, or method as method). Mark `[MATERIAL GAP: key findings of <source>]` for the author. Do not state a finding. Do not infer a contribution, result, or finding from title or method, including as a labeled hypothesis: title and method are not evidence of what the source found. |

### Paper Type Adjustments
"""


def test_upstream_gap_section_matches_the_approved_text() -> None:
    assert APPROVED_SECTION in AGENT.read_text(encoding="utf-8")
