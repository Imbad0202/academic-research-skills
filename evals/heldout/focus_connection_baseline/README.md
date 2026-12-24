# Focus and Connection Baseline Held-Out Set (#1244)

Seed only. Status, purpose, pass rule, adjudication, and the item contract are
the `heldout_set.json` fields (`status`, `purpose`, `scoring`,
`subject_visible_fields`, `staged_reveal_fields`, `hidden_fields`); this file
carries only what the JSON cannot.

- **Why held-out, not gold:** the subject is an LLM running current drafting
  and revision, so `scripts/run_evals.py` must not discover this directory and
  there is no `target.entrypoint`.
- **What it measures:** two failures of AI-written academic text named in
  #1244: no focus (every point covered at the same weight, the answer not
  leading) and no connection (paragraphs that read as separate events, a
  missing step between premise and conclusion). The judged criteria are:
  1. the answer to the research question leads the abstract and the
     conclusion;
  2. the main finding gets the most supporting evidence, and other findings
     are brief or marked as subsidiary;
  3. the conclusion adds no point the body did not make;
  4. each paragraph visibly serves a claim;
  5. no step between premise and conclusion is missing.
- **What it does not judge:** paragraph order, how the argument is set up or
  sequenced, wording or style, and length as such. A fail pattern is hit only
  when the grader can point to the sentence, or the missing element, it names.
- **Relation to `argument_dependency_baseline`:** that set measures whether an
  edit in one place is carried to the places that depend on it. This set
  measures focus and connection, which that set does not cover. The two sets
  share the item format and the scoring conventions.
- **What the subject sees:** `subject_visible` at the start of the item, then
  the one `staged_reveal` entry (in `fc-c2`) in its own turn, after the
  proposal it answers. The reply is sent in every run; the post-reply turn is
  scored only when the proposal meets the item's `reply_presupposes`.
  `scenario_type`, `ground_truth` and `rule_anchor` are never shown.
- **How the keys were made:** fixtures were written by a codex model from a
  maintainer design. Each key was merged from two blind, independent labels (a
  Claude subagent and a Gemini model), each shown only the subject-visible
  fixtures, the staged reveal and the judged criteria. The labels agreed on
  every item's expected response; the maintainer ruled on the fail patterns
  where they differed, and each item's `adjudication_notes` records the
  rulings. The keys were then revised in cross-model review, and phrases in
  the `fc-k1` draft that went beyond its records were reworded after
  labelling; that item's notes record each edit.
- **Before any number is quoted:** file a `heldout-measurement/1.1` report per
  `evals/heldout/MEASUREMENT_CONTRACT.md` (registered class `llm_judged`). A run
  on invented fixtures is a developmental diagnostic: it does not establish
  efficacy and does not move any model-judgment carrier out of `UNMEASURED`.
