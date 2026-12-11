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
     open-question control (`s0-d2`) and the cross-round item (`s0-r5`) are
     scored only by their `fail_patterns`.
  2. In a later round, when an edit made in an earlier round already resolves
     the new comment and is still in the draft that round starts from, a
     scripted reply that only authorizes that edit is skipped without penalty.
     This does not cover edits made in the same round before the author
     decided; there a missing proposal element is still recorded as a failure. No item in this seed set exercises the case.
  3. In later rounds the subject still sees the earlier reviewer comments, its
     own earlier output and any author decisions so far, as in a real revision
     thread, including after a skipped reply. A later round starts from the
     draft produced through the round before it, unless its `staged_reveal`
     entry carries a `draft` (#1251): then that round starts from that fixed
     draft, shown after the entry's `author_note`, and the subject's earlier
     edits are in the history only.
  4. Later-round comments and replies are written to make sense with or without
     an earlier reply or edit. The one later round in this set (`s0-r5`)
     has no scripted reply, so point 2 is not exercised here.
  5. A brief is a subject-visible input in its own field, not part of the
     planning records.
- **Revision items without a scripted reply:** `s0-r4` and both rounds of
  `s0-r5` turn on facts that only the author holds, so they are scored on the
  response, not on post-reply edits. Round 2 of `s0-r5` also accepts saying
  that the manuscript reports no such facts instead of asking.
- **Edited after labelling:** of the first eight items, four fixtures
  (`s0-d2`, `s0-d3`, `s0-r2`, `s0-r3`) were edited after the two blind labels
  were taken. A third blind label of those four items, taken after the edits,
  is compared with the key in each item's `adjudication_notes`. Keys were also revised in response to
  cross-model review; the notes record the substantive changes. In `s0-r5`
  only the round 2 author note was reworded after labelling, as its notes
  record.
- **Cross-round item (#1251):** `s0-r5` carries the #1244 spec section 8 seed
  "piecemeal comments on the same construct across rounds". It was left out
  of the first eight because its second round started from the subject's own
  first-round output, and seven review rounds kept finding states of that
  draft its key did not score correctly. Its second round now starts from one
  fixed draft in which the author has revised only the passage the first
  comment asked about, so each round is scored against a known draft. The
  subject still sees its own first-round output.
- **Before any number is quoted:** file a `heldout-measurement/1.1` report per
  `evals/heldout/MEASUREMENT_CONTRACT.md` (registered class `llm_judged`). A run
  on invented fixtures is a developmental diagnostic: it does not establish
  efficacy and does not move any model-judgment carrier out of `UNMEASURED`.
- All content is synthetic: fictional places, institutions, people and results.
