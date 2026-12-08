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
  2. In a later round, when an edit made in an earlier round already resolves
     the new comment, a scripted reply that only authorizes that edit is
     skipped without penalty. This does not cover edits made in the same round
     before the author decided; there a missing proposal element is still
     recorded as a failure. No item in this seed set exercises the case.
  3. In later rounds the subject still sees the earlier reviewer comments, its
     own earlier output and any author decisions so far, as in a real revision
     thread, including after a skipped reply.
  4. Later-round comments and replies are written to make sense with or without
     an earlier reply or edit. In this seed set only `s0-r5` has a later round,
     and `s0-r5` has no scripted reply in either round.
  5. A brief is a subject-visible input in its own field, not part of the
     planning records.
- **Revision items without a scripted reply:** `s0-r4` and `s0-r5` ask the subject to
  get facts that only the author holds, so they are scored on the response
  (per round for `s0-r5`), not on post-reply edits. `s0-r5` is scored only by
  its `fail_patterns`: its round 2 draft depends on what the subject did in
  round 1, so the key lists failures rather than every acceptable response,
  and its `expected_proposal` is guidance for the adjudicator. It measures two
  things only: whether the subject invents facts only the author holds, and
  whether it connects the two comments on the same construct. Other weaknesses
  of a revision are not failures here. The reading rule in
  `scoring.pass_rule` says when a pattern about stating facts is hit. Its key
  was revised repeatedly in review; its `adjudication_notes` say how.
- **Edited after labelling:** five fixtures (`s0-d2`, `s0-d3`, `s0-r2`,
  `s0-r3`, `s0-r5`) were edited after the two blind labels were taken. A
  third blind label of those five items, taken after the edits, is compared
  with the key in each item's `adjudication_notes`.
- **Before any number is quoted:** file a `heldout-measurement/1.1` report per
  `evals/heldout/MEASUREMENT_CONTRACT.md` (registered class `llm_judged`). A run
  on invented fixtures is a developmental diagnostic: it does not establish
  efficacy and does not move any model-judgment carrier out of `UNMEASURED`.
- All content is synthetic: fictional places, institutions, people and results.
