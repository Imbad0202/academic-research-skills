#!/usr/bin/env python3
"""Tests for check_390_revision_patch_discipline.py (#390 Slice B, #424).

Mutation discipline: every invariant has a passing case against the real
tree artifacts and a failing case proving the check fires when the guarded
property is broken. Mutations reproduce the guarded literal EXACTLY
(case-sensitive) — a probe that mutates a re-cased copy of the anchor
exercises nothing (the #383 lesson).
"""
from __future__ import annotations

import json
import re

import pytest

from check_390_revision_patch_discipline import (
    CITATION_AGENT,
    FORMATTER,
    APPLY_SCRIPT,
    MODE_GUIDE,
    MODE_REGISTRY,
    ORCHESTRATOR,
    PAPER_SKILL,
    PATCH_SCHEMA,
    PROTOCOL,
    REVISION_COMMAND,
    SCHEMAS,
    SPEC,
    WORD_COUNT,
    WRITER,
    check_author_edit_pointers,
    check_author_edit_protocol,
    check_author_edit_skill,
    check_author_edit_writer,
    check_marker_rules,
    check_orchestrator,
    check_paper_skill,
    check_protocol_doc,
    check_schema8,
    check_spec_example,
    check_threshold_lock,
    check_writer,
    spec_example_patch,
)


@pytest.fixture(scope="module")
def writer_text():
    return WRITER.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def orchestrator_text():
    return ORCHESTRATOR.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def skill_text():
    return PAPER_SKILL.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def schemas_text():
    return SCHEMAS.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def protocol_text():
    return PROTOCOL.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def formatter_text():
    return FORMATTER.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def word_count_text():
    return WORD_COUNT.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def spec_text():
    return SPEC.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def patch_schema():
    return json.loads(PATCH_SCHEMA.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def apply_src():
    return APPLY_SCRIPT.read_text(encoding="utf-8")


def _mutate(text: str, literal: str) -> str:
    """Remove the exact (case-sensitive) literal; assert it was present so
    a drifted probe fails loudly instead of exercising nothing."""
    assert literal in text, f"probe literal drifted: {literal!r}"
    return text.replace(literal, "REDACTED-BY-MUTATION-TEST")


# --- invariant 1: writer discipline block -----------------------------------

def test_writer_real_tree_passes(writer_text):
    assert check_writer(writer_text) == []

def test_writer_missing_section_fails(writer_text):
    errs = check_writer(_mutate(
        writer_text, "## Patch-Document Revision Emission (#390)"))
    assert errs and "missing" in errs[0]

def test_writer_lost_hash_discipline_fails(writer_text):
    errs = check_writer(_mutate(
        writer_text, "Copy hashes/bindings, never compute them."))
    assert errs and "hash copy discipline" in errs[0]

def test_writer_lost_escalation_tag_fails(writer_text):
    errs = check_writer(_mutate(
        writer_text, "[PATCH-ESCALATION-REQUIRED: layer=pre_drafting"))
    assert errs and "escalation tag" in errs[0]

def test_writer_lost_sidecar_path_fails(writer_text):
    errs = check_writer(_mutate(
        writer_text, "phase6_*/revision_patch_round<N>.json"))
    assert errs and "sidecar emission path" in errs[0]


# --- invariant 2: orchestrator sequencing -----------------------------------

def test_orchestrator_real_tree_passes(orchestrator_text):
    assert check_orchestrator(orchestrator_text) == []

def test_orchestrator_lost_no_rewrite_window_fails(orchestrator_text):
    errs = check_orchestrator(_mutate(
        orchestrator_text,
        "nothing may rewrite the draft between steps 1 and 3"))
    assert errs and "no-rewrite window" in errs[0]

def test_orchestrator_lost_current_replay_ban_fails(orchestrator_text):
    errs = check_orchestrator(_mutate(
        orchestrator_text, "outside the current #670 contract"))
    assert errs and "legacy isolation" in errs[0]

def test_orchestrator_lost_step_fails(orchestrator_text):
    errs = check_orchestrator(_mutate(
        orchestrator_text, "**Token-conservation + finalizer:**"))
    assert errs and any("lost step" in e for e in errs)

def test_orchestrator_steps_out_of_order_fails(orchestrator_text):
    # Swap the anchorize and apply step labels: same literals, wrong order.
    swapped = orchestrator_text.replace(
        "**Anchorize and chain-start:**", "@@TMP@@").replace(
        "**Apply with full authority arguments:**",
        "**Anchorize and chain-start:**").replace(
        "@@TMP@@", "**Apply with full authority arguments:**")
    errs = check_orchestrator(swapped)
    assert errs and any("normative order" in e for e in errs)

def test_orchestrator_lost_bundle_completion_fails(orchestrator_text):
    errs = check_orchestrator(_mutate(
        orchestrator_text, "revision-evidence-bundle/1.0"))
    assert errs and any("bundle completion" in e for e in errs)


# --- invariant 3: SKILL.md ---------------------------------------------------

def test_skill_real_tree_passes(skill_text):
    assert check_paper_skill(skill_text) == []

def test_skill_lost_honest_boundary_fails(skill_text):
    errs = check_paper_skill(_mutate(
        skill_text, "unregistered semantic drift still requires E6 review"))
    assert errs and "honest boundary" in errs[0]

def test_skill_mode_row_regressed_to_full_draft_fails(skill_text):
    row = next(line for line in skill_text.splitlines()
               if line.lstrip().startswith("| `revision` |"))
    regressed = skill_text.replace(
        row, "| `revision` | \"Revise paper\" | 8->5->6 | "
        "Revised draft with tracked changes |")
    errs = check_paper_skill(regressed)
    assert errs and any("patch document deliverable" in e for e in errs)


# --- invariant 4: Schema 8 ---------------------------------------------------

def test_schema8_real_tree_passes(schemas_text):
    assert check_schema8(schemas_text) == []

def test_schema8_lost_field_fails(schemas_text):
    errs = check_schema8(_mutate(schemas_text, "`change_block_ids`"))
    assert errs and "field row" in errs[0]

def test_schema8_lost_producer_split_fails(schemas_text):
    errs = check_schema8(_mutate(schemas_text, "never by the writer"))
    assert errs and "producer split" in errs[0]


# --- invariant 5: protocol doc -----------------------------------------------

def test_protocol_real_tree_passes(protocol_text):
    assert check_protocol_doc(protocol_text) == []

def test_protocol_missing_file_fails():
    errs = check_protocol_doc(None)
    assert errs and "missing" in errs[0]

def test_protocol_lost_apply_command_fails(protocol_text):
    errs = check_protocol_doc(_mutate(
        protocol_text, "python scripts/ars_apply_revision_patch.py"))
    assert errs and "apply command" in errs[0]

def test_protocol_lost_marker_lifecycle_fails(protocol_text):
    errs = check_protocol_doc(_mutate(protocol_text, "## Marker lifecycle"))
    assert errs and "marker lifecycle" in errs[0]


# --- invariant 6: marker rules -----------------------------------------------

def test_marker_rules_real_tree_pass(formatter_text, word_count_text):
    assert check_marker_rules(formatter_text, word_count_text) == []

def test_formatter_lost_ordering_fails(formatter_text, word_count_text):
    errs = check_marker_rules(
        _mutate(formatter_text, "ONLY AFTER every marker-dependent gate"),
        word_count_text)
    assert errs and "ordering" in errs[0]

def test_word_count_lost_strip_rule_fails(formatter_text, word_count_text):
    errs = check_marker_rules(
        formatter_text,
        _mutate(word_count_text,
                "Strip every `<!--...-->` comment before computing"))
    assert errs and any("strip-before-count" in e for e in errs)


# --- invariant 7: threshold lock ----------------------------------------------

def test_threshold_lock_real_tree_passes(spec_text, apply_src):
    assert check_threshold_lock(spec_text, apply_src) == []

def test_threshold_lock_amendment_lost_decision_fails(spec_text, apply_src):
    errs = check_threshold_lock(
        _mutate(spec_text, "heading-anchor exemption"), apply_src)
    assert errs and any("exemption decision" in e for e in errs)

def test_threshold_constant_is_the_ship_decision():
    from ars_apply_revision_patch import DEFAULT_TOUCHED_RATIO_THRESHOLD
    assert DEFAULT_TOUCHED_RATIO_THRESHOLD == 0.6

def test_cli_default_regressed_to_none_fails(spec_text, apply_src):
    # codex P3: the lint must catch a CLI default regression even while
    # the constant still equals 0.6. Mutate the argparse default to None.
    regressed = apply_src.replace(
        "default=DEFAULT_TOUCHED_RATIO_THRESHOLD,", "default=None,")
    assert regressed != apply_src, "probe literal drifted"
    errs = check_threshold_lock(spec_text, regressed)
    assert errs and any("argparse default" in e for e in errs)


# --- invariant 8: spec example validates --------------------------------------

def test_spec_example_real_tree_passes(spec_text, patch_schema):
    assert check_spec_example(spec_text, patch_schema) == []

def test_spec_example_extracted(spec_text):
    example = spec_example_patch(spec_text)
    assert example is not None
    assert example["patch_format_version"] == "1.1"
    assert example["authorization_context"] == "review_roadmap"

def test_spec_example_invalidated_fails(spec_text, patch_schema):
    # Give the example an op shape the schema forbids (hash-less replace),
    # splicing a fresh §3.2 block so the probe is independent of the
    # embedded JSON's exact formatting.
    mutated_example = json.loads(json.dumps(spec_example_patch(spec_text)))
    del mutated_example["ops"][0]["old_hash"]
    head, tail = spec_text.split("### 3.2 Patch document", 1)
    after_block = tail.split("```", 2)[2]
    mutated_spec = (head + "### 3.2 Patch document\n\n```json\n"
                    + json.dumps(mutated_example, indent=2)
                    + "\n```" + after_block)
    errs = check_spec_example(mutated_spec, patch_schema)
    assert errs and "no longer validates" in errs[0]


# --- invariant 9: author-initiated revision path (#1267) ----------------------

def _pointer_texts() -> list[str]:
    return [p.read_text(encoding="utf-8") for p in (
        MODE_GUIDE, CITATION_AGENT, MODE_REGISTRY, REVISION_COMMAND)]


def test_author_edit_real_tree_passes(skill_text, writer_text, protocol_text):
    assert check_author_edit_skill(skill_text) == []
    assert check_author_edit_writer(writer_text) == []
    assert check_author_edit_protocol(protocol_text) == []
    assert check_author_edit_pointers(*_pointer_texts()) == []


@pytest.mark.parametrize("name, literal", [
    ("standalone run", "a standalone `revision` run"),
    ("own request", "the edit is the author's own request"),
    ("no reviewer comments", "no reviewer comments to work through"),
    ("no roadmap", "no roadmap of any version (`revision-roadmap/1.1` or `1.0`)"),
    ("no correction list", "no `integrity-correction-list/1.0`"),
    ("reviewer-suggested change", "even if a reviewer suggested it"),
    ("pipeline stop", "A pipeline round with a missing file MUST stop"),
    ("no fallback", "it never falls back to this path"),
    ("no fabricated roadmap", "Do NOT fabricate a `revision-roadmap/1.1`"),
    ("apply-script ban", "do NOT run `ars_apply_revision_patch.py`"),
    ("no full re-emission", "without re-emitting untouched sections"),
    ("who applies", "the caller applies the edit to a file elsewhere"),
    ("claim-strength confirmation", "edit only after the author confirms"),
    ("same fact elsewhere", "quote every other place in the supplied text that states the same fact"),
    ("abstract", "Never regenerate the abstract on this path"),
    ("abstract statement", "The delivery always says that it was not regenerated"),
    ("source markers", "each new citation carries `<!--ref:slug--><!--anchor:kind:value-->`"),
    ("finalizer", "the finalizer step still runs on the edited draft"),
    ("citation check", "Run `citation_compliance_agent` when citations or references change, or on request"),
    ("citation report", "the Citation Audit Report when the citation check runs"),
    ("no bundle record", "`revision-evidence-bundle/1.0` records nothing"),
    ("old integrity results", "no longer covers the edited draft"),
    ("new integrity PASS", "needs a new integrity PASS"),
    ("other places unchanged", "leave those places unchanged for the author to decide"),
    ("what the author sees", "show the author the current wording, the proposed wording, and the effect on the claim"),
    ("abstract quotes", "quotes each abstract sentence that the edit now contradicts"),
    ("unmarked manuscript", "A manuscript without markers stays without them"),
])
def test_author_edit_skill_lost_rule_fails(skill_text, name, literal):
    mutated = _mutate(skill_text, literal)
    assert any(f"the {name} literal" in e for e in check_author_edit_skill(mutated))
    # The same words outside the #1267 section do not satisfy the check.
    moved = mutated.replace(
        "### Author-initiated revision without a roadmap (#1267)",
        f"{literal}\n\n### Author-initiated revision without a roadmap (#1267)")
    moved += f"\n## Elsewhere\n\n{literal}\n"
    assert any(f"the {name} literal" in e for e in check_author_edit_skill(moved))


@pytest.mark.parametrize("name, literal", [
    ("entry condition pointer", "meets the entry condition in `academic-paper/SKILL.md`"),
    ("no fabricated roadmap", "do NOT fabricate a roadmap, adjudication, or `revision_patch_round<N>.json`"),
    ("apply-script ban", "do NOT invoke `ars_apply_revision_patch.py`"),
    ("no full re-emission", "without re-emitting untouched sections"),
    ("who applies", "the caller applies the edit to a file elsewhere"),
    ("no fallback", "do not fall back to this path"),
    ("author confirmation", "edit only after the author confirms"),
    ("only exception", "Rule 5 is the only exception"),
    ("exception", "On the #1267 path, every edit is within the author's request"),
])
def test_author_edit_writer_lost_rule_fails(writer_text, name, literal):
    errs = check_author_edit_writer(_mutate(writer_text, literal))
    assert any(f"the {name} literal" in e for e in errs)


@pytest.mark.parametrize("name, literal", [
    ("no fabricated roadmap", "Do not fabricate a `revision-roadmap/1.1`"),
    ("apply-script ban", "do not run `ars_apply_revision_patch.py`"),
    ("entry condition pointer", "meets the entry condition in `academic-paper/SKILL.md`"),
    ("missing-file stop", "does not qualify: stop"),
    ("no bundle record", "`revision-evidence-bundle/1.0` records nothing"),
    ("old integrity results", "no longer covers the edited draft"),
    ("new integrity PASS", "new integrity PASS"),
])
def test_author_edit_protocol_lost_rule_fails(protocol_text, name, literal):
    errs = check_author_edit_protocol(_mutate(protocol_text, literal))
    assert any(f"the {name} literal" in e for e in errs)


def test_author_edit_section_removed_fails(skill_text, writer_text, protocol_text):
    title = "Author-initiated revision without a roadmap (#1267)"
    assert check_author_edit_skill(_mutate(skill_text, f"### {title}"))
    assert check_author_edit_writer(_mutate(writer_text, f"**{title}:**"))
    assert check_author_edit_protocol(_mutate(protocol_text, f"## {title}"))


@pytest.mark.parametrize("index, literal", [
    (0, "meets the entry condition in `SKILL.md`"),
    (1, "a draft edited on the author-initiated path (#1267)"),
    (2, "author's own edit without a roadmap (#1267)"),
    (3, "author's own edit without a roadmap (#1267)"),
])
def test_author_edit_pointer_lost_fails(index, literal):
    texts = _pointer_texts()
    texts[index] = _mutate(texts[index], literal)
    assert len(check_author_edit_pointers(*texts)) == 1
