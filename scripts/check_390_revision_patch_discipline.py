#!/usr/bin/env python3
"""#390 Slice B revision-mode patch-adoption lint (#424).

Block-scoped string checks per repo convention (check_394 pattern) on the
prompt surfaces that carry the patch protocol, plus schema example
validation. Spec: docs/design/2026-06-10-390-diff-patch-revision-mode-
spec.md (§0 Slice B amendment + §3.2-§3.6 + §8.5).

Invariants:
  1. draft_writer_agent.md carries the patch-output discipline block:
     patch-not-full-draft, sidecar emission path, copy-hashes-never-compute,
     the pre-drafting escalation tag, the <!--block: prohibition, the
     retry-once rule, and the provisional-response role boundary.
  2. pipeline_orchestrator_agent.md carries the sequencing block with the
     current steps IN ORDER (anchorize → authority → dispatch → apply →
     finalizer → Schema 8/bundle completion), the no-rewrite window, both
     escalation trigger layers, the MANDATORY checkpoint, current/legacy
     isolation, exact-authority rebinding, and the 0.6 threshold.
  3. academic-paper/SKILL.md: mode-table revision row says patch document;
     the Revision Mode Patch Protocol section exists with the #670 exact
     authority/bundle boundary and the protocol-doc pointer.
  4. Schema 8 (shared/handoff_schemas.md): ResponseItem carries
     change_block_ids, populated by the orchestrator, never by the writer.
  5. revision_patch_protocol.md ships the exact Mode B commands
     (anchorize / apply / --acknowledge-structural), exit codes, the
     apply-report-as-re-review-input rule, and the marker lifecycle.
  6. Marker rules exist at both consumers: formatter_agent.md ARS Marker
     Stripping (all three kinds, after-gates ordering, working drafts
     keep markers) and word_count_conventions.md strip-before-count.
  7. Threshold value lock: DEFAULT_TOUCHED_RATIO_THRESHOLD == 0.6 in
     ars_apply_revision_patch.py, the argparse --touched-ratio-threshold
     default IS that constant (AST, so a regression to None/literal is
     caught even when the constant still reads 0.6), and the spec §0
     amendment records the same decisions the prose cites.
  8. The spec §3.2 example patch validates against
     revision_patch.schema.json (schema example validation, §8.5).
  9. The author-initiated path (#1267): its SKILL.md section carries the
     full rule (entry condition, apply-script ban, claim-strength
     confirmation, post-edit checks, integrity results), each literal
     checked inside that section only; the writer, protocol doc, mode guide,
     citation agent, mode registry, and command agree with it or point to it.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import jsonschema

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

from _skill_lint import (
    check_section_literals,
    h2_section_body,
    heading_section,
    norm_ws,
)
from ars_apply_revision_patch import DEFAULT_TOUCHED_RATIO_THRESHOLD

WRITER = REPO_ROOT / "academic-paper/agents/draft_writer_agent.md"
ORCHESTRATOR = REPO_ROOT / "academic-pipeline/agents/pipeline_orchestrator_agent.md"
PAPER_SKILL = REPO_ROOT / "academic-paper/SKILL.md"
SCHEMAS = REPO_ROOT / "shared/handoff_schemas.md"
PROTOCOL = REPO_ROOT / "academic-paper/references/revision_patch_protocol.md"
FORMATTER = REPO_ROOT / "academic-paper/agents/formatter_agent.md"
MODE_GUIDE = REPO_ROOT / "academic-paper/references/mode_selection_guide.md"
CITATION_AGENT = REPO_ROOT / "academic-paper/agents/citation_compliance_agent.md"
MODE_REGISTRY = REPO_ROOT / "MODE_REGISTRY.md"
REVISION_COMMAND = REPO_ROOT / "commands/ars-revision.md"
WORD_COUNT = REPO_ROOT / "shared/references/word_count_conventions.md"
SPEC = REPO_ROOT / "docs/design/2026-06-10-390-diff-patch-revision-mode-spec.md"
PATCH_SCHEMA = REPO_ROOT / "shared/contracts/patch/revision_patch.schema.json"
APPLY_SCRIPT = REPO_ROOT / "scripts/ars_apply_revision_patch.py"

WRITER_HEADING = "## Patch-Document Revision Emission (#390)"
ORCH_HEADING = "## Revision-Round Patch Sequencing (#390)"
SKILL_HEADING = "## Revision Mode Patch Protocol (#390)"
FMT_HEADING = "## ARS Marker Stripping (#390)"
AMENDMENT_HEADING = "## §0 Slice B amendment (2026-06-11, #424)"
ESCALATION_TAG = "[PATCH-ESCALATION-REQUIRED:"
AUTHOR_EDIT_TITLE = "Author-initiated revision without a roadmap (#1267)"
LADDER_HEADING = "## Claim-Strength Ladder (#569)"


def check_writer(text: str) -> list[str]:
    """Invariant 1."""
    return check_section_literals(1, text, WRITER_HEADING, "writer", {
        "patch-not-full-draft": "cannot produce a current #670 authorization witness",
        "schema path": "shared/contracts/patch/revision_patch.schema.json",
        "sidecar emission path": "phase6_*/revision_patch_round<N>.json",
        "hash copy discipline": "Copy hashes/bindings, never compute them.",
        "escalation tag": ESCALATION_TAG + " layer=pre_drafting",
        "block-marker prohibition": "MUST NOT contain `<!--block:` markers",
        "retry-once": "Do not patch the patch",
        "role boundary": "emit **provisional** Schema 8 response items",
    })


def _missing_literals(label: str, section: str | None,
                      literals: dict[str, str]) -> list[str]:
    """Invariant 9 helper: every literal must be inside this #1267 text.
    Whitespace is folded, so line wrapping does not matter."""
    if section is None:
        return [f"invariant 9: {label} lost its #1267 text"]
    folded = norm_ws(section)
    return [
        f"invariant 9: {label} #1267 text lost the {name} literal ({lit!r})"
        for name, lit in literals.items() if lit not in folded
    ]


def _line_with(text: str, start: str) -> str | None:
    return next(
        (line for line in text.splitlines() if line.startswith(start)), None)


def check_author_edit_skill(text: str) -> list[str]:
    """Invariant 9: the full rule in SKILL.md."""
    parent = h2_section_body(text, SKILL_HEADING)
    section = (None if parent is None
               else heading_section(parent, f"### {AUTHOR_EDIT_TITLE}"))
    return _missing_literals("SKILL.md", section, {
        "standalone run": "a standalone `revision` run",
        "own request": "the edit is the author's own request",
        "no reviewer comments": "no reviewer comments to work through",
        "no roadmap": "no roadmap of any version (`revision-roadmap/1.1` or `1.0`)",
        "no correction list": "no `integrity-correction-list/1.0`",
        "reviewer-suggested change": "even if a reviewer suggested it",
        "pipeline stop": "A pipeline round with a missing file MUST stop",
        "no fallback": "it never falls back to this path",
        "no fabricated roadmap": "Do NOT fabricate a `revision-roadmap/1.1`",
        "apply-script ban": "do NOT run `ars_apply_revision_patch.py`",
        "no full re-emission": "without re-emitting untouched sections",
        "who applies": "the caller applies the edit to a file elsewhere",
        "claim-strength confirmation": "edit only after the author confirms",
        "same fact elsewhere": "quote every other place in the supplied text that states the same fact",
        "abstract": "Never regenerate the abstract on this path",
        "abstract statement": "The delivery always says that it was not regenerated",
        "source markers": "each new citation carries `<!--ref:slug--><!--anchor:kind:value-->`",
        "finalizer": "the finalizer step still runs on the edited draft",
        "citation check": "Run `citation_compliance_agent` when citations or references change, or on request",
        "citation report": "the Citation Audit Report when the citation check runs",
        "no bundle record": "`revision-evidence-bundle/1.0` records nothing",
        "old integrity results": "no longer covers the edited draft",
        "new integrity PASS": "needs a new integrity PASS",
        "other places unchanged": "leave those places unchanged for the author to decide",
        "what the author sees": "show the author the current wording, the proposed wording, and the effect on the claim",
        "abstract quotes": "quotes each abstract sentence that the edit now contradicts",
        "unmarked manuscript": "A manuscript without markers stays without them",
    })


def check_author_edit_writer(text: str) -> list[str]:
    """Invariant 9: the writer's exception and its claim-strength rule."""
    section = h2_section_body(text, WRITER_HEADING)
    fails = _missing_literals(
        "writer", _line_with(section or "", f"**{AUTHOR_EDIT_TITLE}:**"), {
            "entry condition pointer": "meets the entry condition in `academic-paper/SKILL.md`",
            "no fabricated roadmap": "do NOT fabricate a roadmap, adjudication, or `revision_patch_round<N>.json`",
            "apply-script ban": "do NOT invoke `ars_apply_revision_patch.py`",
            "no full re-emission": "without re-emitting untouched sections",
            "who applies": "the caller applies the edit to a file elsewhere",
            "no fallback": "do not fall back to this path",
        })
    fails += _missing_literals(
        "claim-strength ladder", h2_section_body(text, LADDER_HEADING), {
            "author confirmation": "edit only after the author confirms",
            "only exception": "Rule 5 is the only exception",
        })
    fails += _missing_literals(
        "writer quality gate", _line_with(text, "| Revision authority"),
        {"exception": "On the #1267 path"})
    return fails


def check_author_edit_protocol(text: str) -> list[str]:
    """Invariant 9: the protocol doc points to the rule."""
    return _missing_literals(
        "protocol doc", h2_section_body(text, f"## {AUTHOR_EDIT_TITLE}"), {
            "entry condition pointer": "meets the entry condition in `academic-paper/SKILL.md`",
            "no fabricated roadmap": "Do not fabricate a `revision-roadmap/1.1`",
            "apply-script ban": "do not run `ars_apply_revision_patch.py`",
            "missing-file stop": "does not qualify: stop",
            "no bundle record": "`revision-evidence-bundle/1.0` records nothing",
            "old integrity results": "no longer covers the edited draft",
            "new integrity PASS": "get a new integrity PASS",
        })


def check_author_edit_pointers(guide: str, citation: str, registry: str,
                               command: str) -> list[str]:
    """Invariant 9: the short descriptions of `revision` include the path."""
    return (
        _missing_literals("mode guide", guide, {
            "entry condition pointer": f"meets the entry condition in `SKILL.md` § {AUTHOR_EDIT_TITLE}"})
        + _missing_literals("citation agent", citation, {
            "edited draft input": "a draft edited on the author-initiated path (#1267)"})
        + _missing_literals(
            "mode registry", _line_with(registry, "| `revision` |"),
            {"author edit output": "author's own edit without a roadmap (#1267)"})
        + _missing_literals("revision command", command, {
            "author edit output": "author's own edit without a roadmap (#1267)"}))


def check_orchestrator(text: str) -> list[str]:
    """Invariant 2."""
    fails = check_section_literals(2, text, ORCH_HEADING, "orchestrator", {
        "no-rewrite window": "nothing may rewrite the draft between steps 1 and 3",
        "layer-1 trigger": ESCALATION_TAG,
        "layer-2 trigger": "refused_structural",
        "checkpoint": "MANDATORY CHECKPOINT",
        "legacy isolation": "outside the current #670 contract",
        "no current replay fallback": "cannot emit a current",
        "retry-once": "one patch re-emission",
        "Schema 8 completion": "change_block_ids",
        "bundle completion": "revision-evidence-bundle/1.0",
        "budget surface": "preserved_ratio",
        "threshold value": "0.6",
        "authority rebinding": "re-anchorize/rebuild bindings",
    })
    section = h2_section_body(text, ORCH_HEADING)
    if section is not None:
        steps = [
            "**Anchorize and chain-start:**",
            "**Build/validate explicit authority:**",
            "**Dispatch the writer**",
            "**Apply with full authority arguments:**",
            "**Token-conservation + finalizer:**",
            "**Complete Schema 8 mechanical fields**",
        ]
        positions = [section.find(s) for s in steps]
        if -1 in positions:
            fails.append(
                "invariant 2: orchestrator sequencing lost step "
                f"{steps[positions.index(-1)]!r}")
        elif positions != sorted(positions):
            fails.append(
                "invariant 2: orchestrator sequencing steps are out of the "
                "normative order (anchorize → authority → dispatch → apply "
                "→ finalizer → Schema 8/bundle completion)")
    return fails


def check_paper_skill(text: str) -> list[str]:
    """Invariant 3."""
    fails = check_section_literals(3, text, SKILL_HEADING, "SKILL.md", {
        "protocol doc pointer": "references/revision_patch_protocol.md",
        "current patch": "patch 1.1",
        "bundle boundary": "revision-evidence-bundle/1.0",
        "honest boundary": "unregistered semantic drift still requires E6 review",
        "legacy boundary": "legacy full re-emission cannot claim current authorization PASS",
    })
    row = next(
        (line for line in text.splitlines()
         if line.lstrip().startswith("| `revision` |")), None)
    if row is None:
        fails.append("invariant 3: mode table lost the `revision` row")
    elif "Patch document" not in row:
        fails.append(
            "invariant 3: mode-table revision row no longer names the "
            "patch document deliverable")
    return fails


def check_schema8(text: str) -> list[str]:
    """Invariant 4."""
    return check_section_literals(
        4, text, "## Schema 8: Response to Reviewers", "Schema 8", {
            "field row": "`change_block_ids`",
            "producer split": "never by the writer",
            "consumer cross-check": "apply report",
        })


def check_protocol_doc(text: str | None) -> list[str]:
    """Invariant 5."""
    if text is None:
        return [f"invariant 5: protocol doc missing ({PROTOCOL})"]
    literals = {
        "anchorize command": "python scripts/ars_anchorize_draft.py",
        "apply command": "python scripts/ars_apply_revision_patch.py",
        "acknowledge flag": "--acknowledge-structural",
        "new-artifact rule": "MUST be a new file",
        "exit codes": "`2` Phase 1 rejection",
        "re-review input": "required input to re-review",
        "threshold value": "0.6",
        "marker lifecycle": "## Marker lifecycle",
        "honest claim": "cannot be silently distorted",
    }
    return [
        f"invariant 5: protocol doc lost the {name} literal ({lit!r})"
        for name, lit in literals.items() if lit not in text
    ]


def check_marker_rules(formatter_text: str, word_count_text: str) -> list[str]:
    """Invariant 6."""
    fails = check_section_literals(
        6, formatter_text, FMT_HEADING, "formatter", {
            "block marker": "<!--block:",
            "ref marker": "<!--ref:",
            "anchor marker": "<!--anchor:",
            "ordering": "ONLY AFTER every marker-dependent gate",
            "working-draft preservation": "keep their markers untouched",
        })
    if "### HTML-comment markers" not in word_count_text:
        fails.append(
            "invariant 6: word_count_conventions lost the HTML-comment "
            "markers section")
    if "Strip every `<!--...-->` comment before computing" not in word_count_text:
        fails.append(
            "invariant 6: word_count_conventions lost the strip-before-"
            "count rule")
    return fails


def _cli_default_is_the_constant(apply_src: str) -> bool:
    """True iff the apply script's --touched-ratio-threshold argparse arg
    has `default=DEFAULT_TOUCHED_RATIO_THRESHOLD`. AST, not string match,
    so a regression to `default=None` or a re-hardcoded literal is caught
    even though the constant itself still equals 0.6."""
    import ast
    tree = ast.parse(apply_src)
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "add_argument"):
            continue
        if not (node.args and isinstance(node.args[0], ast.Constant)
                and node.args[0].value == "--touched-ratio-threshold"):
            continue
        for kw in node.keywords:
            if kw.arg == "default":
                return (isinstance(kw.value, ast.Name)
                        and kw.value.id == "DEFAULT_TOUCHED_RATIO_THRESHOLD")
    return False


def check_threshold_lock(spec_text: str, apply_src: str) -> list[str]:
    """Invariant 7."""
    fails: list[str] = []
    if DEFAULT_TOUCHED_RATIO_THRESHOLD != 0.6:
        fails.append(
            "invariant 7: DEFAULT_TOUCHED_RATIO_THRESHOLD is "
            f"{DEFAULT_TOUCHED_RATIO_THRESHOLD!r}, the recorded #424 ship "
            "decision is 0.6 — changing it requires a new spec amendment "
            "AND updating every 0.6 prose citation this lint guards")
    if not _cli_default_is_the_constant(apply_src):
        fails.append(
            "invariant 7: the --touched-ratio-threshold argparse default is "
            "not `DEFAULT_TOUCHED_RATIO_THRESHOLD` — a regression to None or "
            "a re-hardcoded literal would disable/desync the ship-decision "
            "default while the constant still reads 0.6")
    fails.extend(check_section_literals(
        7, spec_text, AMENDMENT_HEADING, "spec amendment", {
            "threshold decision": "0.6",
            "exemption decision": "heading-anchor exemption",
            "emission decision": "sidecar file",
        }))
    return fails


def spec_example_patch(spec_text: str) -> dict | None:
    """First ```json block of spec §3.2, parsed."""
    section = spec_text.split("### 3.2 Patch document", 1)
    if len(section) < 2:
        return None
    m = re.search(r"```json\n(.*?)```", section[1], re.DOTALL)
    if m is None:
        return None
    return json.loads(m.group(1))


def check_spec_example(spec_text: str, schema: dict) -> list[str]:
    """Invariant 8."""
    example = spec_example_patch(spec_text)
    if example is None:
        return ["invariant 8: spec §3.2 example patch JSON block not found"]
    try:
        jsonschema.validate(example, schema)
    except jsonschema.ValidationError as exc:
        return [f"invariant 8: spec §3.2 example no longer validates "
                f"against revision_patch.schema.json: {exc.message}"]
    return []


def main() -> int:
    failures: list[str] = []
    failures += check_writer(WRITER.read_text(encoding="utf-8"))
    failures += check_orchestrator(ORCHESTRATOR.read_text(encoding="utf-8"))
    failures += check_paper_skill(PAPER_SKILL.read_text(encoding="utf-8"))
    failures += check_schema8(SCHEMAS.read_text(encoding="utf-8"))
    failures += check_protocol_doc(
        PROTOCOL.read_text(encoding="utf-8") if PROTOCOL.exists() else None)
    failures += check_marker_rules(
        FORMATTER.read_text(encoding="utf-8"),
        WORD_COUNT.read_text(encoding="utf-8"))
    spec_text = SPEC.read_text(encoding="utf-8")
    failures += check_threshold_lock(
        spec_text, APPLY_SCRIPT.read_text(encoding="utf-8"))
    failures += check_spec_example(
        spec_text, json.loads(PATCH_SCHEMA.read_text(encoding="utf-8")))
    failures += check_author_edit_skill(PAPER_SKILL.read_text(encoding="utf-8"))
    failures += check_author_edit_writer(WRITER.read_text(encoding="utf-8"))
    if PROTOCOL.exists():  # a missing doc is already an invariant 5 failure
        failures += check_author_edit_protocol(
            PROTOCOL.read_text(encoding="utf-8"))
    failures += check_author_edit_pointers(
        MODE_GUIDE.read_text(encoding="utf-8"),
        CITATION_AGENT.read_text(encoding="utf-8"),
        MODE_REGISTRY.read_text(encoding="utf-8"),
        REVISION_COMMAND.read_text(encoding="utf-8"))

    if failures:
        print("check_390_revision_patch_discipline: FAIL")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    print("check_390_revision_patch_discipline: OK (9 invariants)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
