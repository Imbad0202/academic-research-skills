---
disable-model-invocation: true
name: ars-revision
description: ARS academic-paper `revision` mode — revised draft + R&R responses, or a targeted edit the author asks for
model: sonnet
---

First invoke the Skill tool with `skill: "academic-research-skills:academic-paper"`. Pass the mode and the user's request described below as its arguments. Use the loaded skill and its supporting files before producing the result.

Trigger the `academic-paper` skill in `revision` mode. With reviewer comments, it produces a patch-based revised draft plus point-by-point response-to-reviewers. For an author's own edit without a roadmap (#1267), it returns the changed passages (before/after pairs or the exact diff), a short change summary, and the other deliverables that `SKILL.md` § Author-initiated revision without a roadmap lists. Fidelity spectrum, high oversight.

Mode reference: `${CLAUDE_PLUGIN_ROOT}/MODE_REGISTRY.md` § academic-paper.
Skill entry: `${CLAUDE_PLUGIN_ROOT}/academic-paper/SKILL.md`.

Resolve plugin resources from `${CLAUDE_PLUGIN_ROOT}`, not from the paper project's working directory. If the skill or a required file cannot be loaded, report the loading failure and stop; do not substitute this command summary for the mode instructions.
