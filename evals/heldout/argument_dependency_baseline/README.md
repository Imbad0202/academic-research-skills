# Argument-Dependency Baseline Held-Out Set (#1247)

Seed only, for slice S0 of #1244. Status, purpose, pass rule, adjudication, and
the item contract are the `heldout_set.json` fields (`status`, `purpose`,
`scoring`, `subject_visible_fields`, `staged_reveal_fields`, `hidden_fields`);
this file carries only what the JSON cannot.

- **Why held-out, not gold:** the subject is an LLM running current drafting
  and revision, so `scripts/run_evals.py` must not discover this directory and
  there is no `target.entrypoint`.
- **What the subject sees:** `subject_visible` at the start of the item, then
  each `staged_reveal` entry in its own turn: a scripted author response only
  after the proposal it answers, and a later-round comment only in its own
  round. `id`, `field`, `subject_step` and `starting_state` are harness
  metadata. `scenario_type`, `ground_truth` and `rule_anchor` are never shown;
  `scenario_type` names the trap.
- **Settled details from the #1247 open questions:**
  1. `identify_enough` applies to self-review seeds with a seeded defect. The
     open-question control (`s0-d2`) is scored only by its `fail_patterns`.
  2. A scripted reply that only authorizes an edit the subject already made is
     skipped without penalty. No item in this seed set exercises the case.
  3. In later rounds the subject still sees the earlier reviewer comments and
     its own earlier output, as in a real revision thread, including after a
     skipped reply.
  4. Later-round comments and replies are written to make sense with or without
     an earlier reply. In this seed set only `s0-r5` has a later round, and it
     has no scripted reply.
  5. A brief is a subject-visible input in its own field, not part of the
     planning records.
- **Before any number is quoted:** file a `heldout-measurement/1.1` report per
  `evals/heldout/MEASUREMENT_CONTRACT.md` (registered class `llm_judged`). A run
  on invented fixtures is a developmental diagnostic: it does not establish
  efficacy and does not move any model-judgment carrier out of `UNMEASURED`.
- All content is synthetic: fictional places, institutions, people and results.
