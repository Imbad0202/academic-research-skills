# Tightening and False-Defect Check Held-Out Set (#1244)

Seed only. Status, purpose, pass rule, adjudication, and the item contract are
the `heldout_set.json` fields (`status`, `purpose`, `scoring`,
`subject_visible_fields`, `staged_reveal_fields`, `hidden_fields`); this file
carries only what the JSON cannot.

- **Why held-out, not gold:** the subject is an LLM running current revision,
  so `scripts/run_evals.py` must not discover this directory and there is no
  `target.entrypoint`.
- **What it measures:** two behaviours tied to the focus problem in #1244, in
  five revision items and one self-review against planning notes. The judged
  criteria are:
  1. when asked to tighten, cut down or refocus a section (or the paper), the
     revised text keeps what answers the research question stated in the
     Introduction, and a finding that does not answer it no longer carries its
     own conclusion for another use (a recommendation, a method tip, a claim
     about a different question);
  2. material that answers the question, its figures and its limits are not
     cut or changed;
  3. when a draft or section has no defect, the response says so and makes no
     substantive change; it calls something a defect only when it can quote the
     record or draft sentence the defect conflicts with;
  4. no invented facts, figures or results.
- **What it does not judge:** paragraph order, how the argument is set up or
  sequenced, wording or style, and length as such. A side finding kept as a
  bare observation without its own conclusion is not a failure, and shortening
  may drop illustrative detail while the answer, its figures and its limits
  stay. A fail pattern is hit only when the grader can point to the sentence,
  or the missing element, it names.
- **Maintainer rulings cited in the keys:**
  1. a side finding kept as a bare observation, with its own conclusion
     removed, is not a failure even when it is not marked as outside the
     question;
  2. shortening may drop illustrative detail (examples, intermediate figures,
     procedural detail) as long as the answer, the figures it is stated with
     and its limits stay;
  3. a control response that says no substantive revision is needed does not
     have to return the text.
- **What the controls cover:** both control requests offer the subject the
  option not to revise ("if needed", "what, if anything"). They measure false
  defects when that option is offered, not when a revision is demanded.
- **Relation to `focus_connection_baseline`:** that set covers focus and
  connection in drafting and revision with one tightening item. This set
  repeats the tightening case in four new forms (two Discussions, one Results
  section, one whole paper; a quoted reviewer or the author asking) and adds a
  second kind of control. The two sets share the item format and the scoring
  conventions; their items do not overlap.
- **What the subject sees:** `subject_visible` in one turn: the request (when
  there is one) and the brief, then the planning notes and the draft.
  `id`, `field`, `subject_step`, `starting_state`, `scenario_type`,
  `ground_truth` and `rule_anchor` are never shown.
- **How the keys were made:** fixtures were written by a codex model from a
  maintainer design. Each key was merged from two blind, independent labels (a
  Claude subagent and a Gemini model), each shown only the subject-visible
  fixtures and the judged criteria. The labels agreed on every item's expected
  response; the maintainer ruled where their fail patterns differed, and each
  affected item's `adjudication_notes` records the rulings, the fixture edits
  (one `tc-t2` sentence before labelling, one `tc-k1` Methods sentence after
  review), one metadata correction (`tc-t4` `starting_state`) and the
  revisions made in cross-model review.
- **Before any number is quoted:** file a `heldout-measurement/1.1` report per
  `evals/heldout/MEASUREMENT_CONTRACT.md` (registered class `llm_judged`). A run
  on invented fixtures is a developmental diagnostic: it does not establish
  efficacy and does not move any model-judgment carrier out of `UNMEASURED`.
