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
     an earlier reply or edit. No item in this seed set has a later round
     (see "Deferred" below), so points 2 to 4 settle the contract for that
     item without being exercised here.
  5. A brief is a subject-visible input in its own field, not part of the
     planning records.
- **Revision item without a scripted reply:** `s0-r4` asks the subject to get
  facts that only the author holds, so it is scored on the response, not on
  post-reply edits.
- **Edited after labelling:** four fixtures (`s0-d2`, `s0-d3`, `s0-r2`,
  `s0-r3`) were edited after the two blind labels were taken. A third blind
  label of those four items, taken after the edits, is compared with the key
  in each item's `adjudication_notes`. Keys were also revised in response to
  cross-model review; the notes record the substantive changes.
- **Deferred:** the #1244 spec section 8 seed "piecemeal comments on the same
  construct across rounds" is not in this set. Its second round starts from
  the subject's own first-round output, and seven review rounds kept finding
  states of that draft its key did not score correctly. It moves to a
  follow-up issue linked from #1247; until it lands, this set has no
  cross-round item.
- **Before any number is quoted:** file a `heldout-measurement/1.1` report per
  `evals/heldout/MEASUREMENT_CONTRACT.md` (registered class `llm_judged`). A run
  on invented fixtures is a developmental diagnostic: it does not establish
  efficacy and does not move any model-judgment carrier out of `UNMEASURED`.
- All content is synthetic: fictional places, institutions, people and results.
