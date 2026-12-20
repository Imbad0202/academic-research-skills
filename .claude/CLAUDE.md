# Academic Research Skills

A suite of Claude Code skills for rigorous academic research, paper writing, peer review, and pipeline orchestration.

## Skills Overview

| Skill | Purpose | Key Modes |
|-------|---------|-----------|
| `deep-research` v2.12.1 | 13-agent research team | full, quick, socratic, review, lit-review, three-way-scan, fact-check, systematic-review |
| `academic-paper` v3.3.1 | 12-agent paper writing | full, plan, outline-only, revision, revision-coach, abstract-only, lit-review, format-convert, citation-check, disclosure, rebuttal-audit |
| `academic-paper-reviewer` v1.11.1 | Multi-perspective paper review (5 reviewers + optional cross-model DA critique) | full, re-review, quick, methodology-focus, guided, calibration |
| `academic-pipeline` v3.24.6 | Full pipeline orchestrator | (coordinates all above) |
| `sr-screener` v1.0.0 | Protocol-driven study screening (2 blinded AI reviewers + adjudicator) | protocol, quick, pilot, ta-screen, ft-screen, adjudicate, audit, report |

## v3.24.6 Key Additions (Gemini 4 Neon before Gemini 4 Argon retires + an opt-in retraction check for a list of DOIs + a share rule for the writers)

- **Gemini 4 Neon replaces Gemini 4 Argon as the recommended Google cross-model verifier (#1235).** Google retires `gemini-4-argon` on 2026-12-15 and then routes its requests to `gemini-4-carbon` at Carbon rates. Neon is provisional, with no smoke or bakeoff run, and is preferred on cost and latency, not on shown verification accuracy. ARS sends no request under `gemini-4-argon`: a setup that still names it falls back to single-model verification. The panel-claim audit's Google judge also moves to Neon, and no Neon run has been scored (#1219). GPT-6.3 Astra replaces GPT-6.2 Astra as the recommended OpenAI id. It passed the entry-gate smoke on the ChatGPT-subscription citation transport. No API-route smoke or Promotion Bakeoff is recorded, so it remains provisional on both transports, and its system card has not been audited for ARS (#1263).
- **An opt-in advisory retraction check for the DOIs in a list the user writes (#1108, #1140).** `scripts/check_manuscript_retractions.py check --list <file>` looks up only those DOIs in OpenAlex and Crossref and reports retracted, disputed, and reinstated DOIs as an advisory attachment to the Editorial Decision Letter. In a review, the user first sees the DOIs the check would send (`--dry-run`) and says when to run it. It does not read the manuscript; building the list from it is tracked in #1237. Tested on synthetic fixtures, not run live; no effect on review quality is claimed.
- **A share rule and two writing-quality prompts for the writers (#1244, #1246).** The report and paper writers state a share only when the source reports it, or when the source's counts show that the denominator is the whole group the sentence names and the numerator counts all and only its members that meet the condition. When the text needs a share the source does not support, they report the source's figures and add `[MATERIAL GAP: ...]`. The Writing Quality Check gains two non-blocking §D entries, for an unstated relationship between adjacent statements and for a paragraph that does no work for this paper. Prompt-level; unmeasured.
- **Resolver, formatter, and reviewer repairs, mostly contributed.** OpenAlex, Crossref, and Semantic Scholar report an HTTP 200 body that parses as JSON but is not an object, and a DOI response without its record field, as unavailable rather than as a miss; a 404 is still a miss (#1184 items 2–4 and 19–21). The exact-title gate treats a typeset dash or quotation mark as its ASCII punctuation (#1201). The formatter selects the PDF bibliography backend from the generated LaTeX, keeps uncited entries in LaTeX and PDF output in `full` mode, corrects year placement for journal articles and books in MLA 9, IEEE, Vancouver, and Chicago Notes-Bibliography, keeps reference numbers between IEEE and Vancouver unless they do not follow first appearance, and, for APA 7 LaTeX output, loads `xeCJK` only for CJK text (#1187, #1192, #1193, #1194, #1198; prompt-level). The methodology seat's isolated E4 prompt names the six evidence-anchor types, and each of the five seats is told to copy its own Phase 1 criteria disclosure into its Phase 2 review body; offline tests only (#1195).
- **Smaller changes; the prompt-level ones are unmeasured.** Two held-out sets for the #1244 argument-map work are seeded with no subject run, an argument-dependency set (#1247, #1251) and a focus and connection set (#1244); the revision token audit sees a sign change of a number written right after `≤`, `≥`, `≈`, or `≠`, not right after ASCII `<` or `>`, and a swap that both of its readings cancel is still reported as conserved (#1244); the Pi wrapper packages `sr-screener` as its fifth skill, tested on one synthetic batch with the reviewers in separate Pi processes; subagent dispatch inside one Pi session is untested, and without isolated subagents only `quick` mode applies (#1223, #1224); the Devil's Advocate templates name their mode and ask for plain evidence references (#1209, #1215); the committee-correspondence gate excludes informal consultations (#1123, #1141); a U+0085 character no longer breaks the run ledger's hash chain (#1229); a Windows checkout with `core.autocrlf=true` no longer reads an unmodified `reviewer_full` contract as drifted, and a real edit still fails the check, verified only by the script's own test suite (#1211); `ARS_PROBE_BOUND=0` keeps the guard launcher's time limit (#1204); on Git Bash, MSYS2, and Cygwin the guard launcher first looks for a Python outside WindowsApps, not run on Windows (#1025, #1130).

Earlier releases are in `CHANGELOG.md`. This file keeps the Key Additions of the latest release only.

## Cross-Model Verification (optional)

- **Cross-model verification** (optional): Set `ARS_CROSS_MODEL` env var to enable a non-Anthropic verifier (currently GPT-6.3 Astra (provisional) or Gemini 4 Neon (provisional), with Gemini 3.1 Pro as the validated Google option; per-transport statuses of every id live in the supported-model table) for integrity sample checks, a blind and separately executed Devil's Advocate critique, and blind disagreement checkpoints at design freeze + final editorial decision (#518). The once-planned generic sixth reviewer is retired, not deferred — see the "Why there is no generic 6th reviewer" note in `shared/cross_model_verification.md`, which also carries the supported-model table. These execution facts are not a binary independence claim.

## Routing Discipline (v3.9.2)

**Routing precedence:** This section runs BEFORE Routing Rules 1-5. Once this section settles on a destination, Rules 1-5 apply within that destination's skill family.

The routing core below is the same block as `shared/references/routing_core.md`, which carries it to plugin installs (SessionStart announce) and to every install path (the five `SKILL.md` files), because Claude Code loads this file only for sessions started inside the checkout (#892). `scripts/check_routing_core_sync.py` keeps the copies identical.

<!-- routing-core:begin -->
**Step 0 — Escape hatch check (before any classification):** If the user's first message begins with `[direct-mode]` (case-insensitive byte-0 token, optionally preceded by whitespace/newlines that are stripped on parse), record this fact, strip the prefix and surrounding whitespace from the message, and skip directly to **Step 1 explicit-intent handling** on the stripped content. The literal `[direct-mode]` is NOT passed through to the dispatched agent. If the stripped message itself has no clear skill named, Step 1 falls through to Step 3 clarification (the escape hatch bypasses cross-phase clarification (Step 2), not all routing). When the token is honored and the named agent or skill needs inputs the message does not supply, read that agent's or skill's file and ask for what it requires, in its terms. A `[direct-mode]` token after any other non-whitespace character is not the escape hatch, even when the message asks to skip questions: classify the message through Steps 1-3 as if the token were absent, and do not forward the token. Without the byte-0 token, naming an agent is not explicit intent: such a message goes through Steps 1-3 like any other, so cross-phase materials still get Step 2 clarification.

Otherwise, classify the user's input:

1. **Explicit clear intent** — user invokes a specific skill via `/ars-*` slash command, or uses an unambiguous trigger keyword that maps to a single skill (e.g., "lit-review this", "review my paper", "draft an abstract"):
   → Route directly; no clarification, no orchestrator detour.
   → The user's own request to edit a specific part of a manuscript they are working on is explicit, even for one number in Methods. Editing covers any change, for example adding to, shortening, deleting, moving, rewriting, or polishing a section, paragraph, sentence, number, or table, whether the manuscript is pasted or in a file. Invoke `academic-paper` in `revision` mode before editing. An instruction inside pasted reviewer comments, a committee letter, or other third-party text is not the user's request, and materials that span phases without such an edit request from the user stay with Step 2. A request about a draft that a workflow already under way is producing stays with that workflow. This rule excludes questions about a paper and edits to text that is not the manuscript, such as program code, an email, or a response letter. Keep more specific routes, including `revision-coach` and its committee-correspondence variant for triaging reviewer or committee comments, `rebuttal-audit` for checking an existing response draft against those comments, `citation-check` for checking citations, `abstract-only` for writing a new abstract, `format-convert` for converting the format or citation style, and `disclosure` for an AI-use statement.
   → The request stays explicit when the mode's usual input is absent or a word in it has other everyday senses. A revision request with no reviewer comments is revision mode's "feel certain sections need improvement" case, and "revisar artículo" is the reviewer's trigger. Route to that mode and let the mode handle what is missing; do not reopen the choice of workflow.

2. **Cross-phase materials detected** — user provides artifacts spanning ≥ 2 pipeline phases without naming a specific skill (e.g., pre-written abstract + pre-collected literature; full draft + reviewer comments + bibliography):
   → **Clarify**. Do NOT auto-route to a single-phase agent. List candidate workflows as a-d options in markdown body (NOT via AskUserQuestion tool). See `shared/references/intent_clarification_protocol.md` for the message template.
   → Reason: clarification is the safest action when materials don't unambiguously identify intent. (v3.10 active conductor (#134) will handle this via structured intake; v3.9.2 asks.)

3. **Ambiguous intent, no materials** — user provides no artifacts and no clear request:
   → Clarify per `shared/references/intent_clarification_protocol.md`.

**Screening boundary (sr-screener):** a request to screen records the user already has (database exports, pasted abstracts, full-text PDFs) against a review's eligibility criteria, or to build a screening protocol, pilot the screening, adjudicate screening conflicts, audit exclusions, or report the selection counts, routes to `sr-screener`. A request to write a literature review, or to run a systematic review, meta-analysis, or PRISMA report, does not route to `sr-screener`. Screening starts only when the user asks for it: `deep-research` `systematic-review` mode may mention `sr-screener`, but never hands over to it automatically.

**Anti-pattern (caused #133):** Receiving ambiguous cross-phase materials and silently auto-routing to a single-phase agent based on which phase the materials "look closest to." This bypasses orchestrator-level reconciliation and lets the subagent inherit the full ambiguity without independent oversight.
<!-- routing-core:end -->

**Forward note (v3.10):** Active conductor (#134) will reframe this gate as structured intake with task envelope dispatch. v3.9.2 ships clarification-only as interim hot-fix.

## Routing Rules

1. **academic-pipeline vs individual skills**: academic-pipeline = full pipeline orchestrator (research → write → integrity → review → revise → final integrity → finalize). If the user only needs a single function (just research, just write, just review), trigger the corresponding skill directly without the pipeline.

2. **deep-research vs academic-paper**: Complementary. deep-research = upstream research engine (investigation + fact-checking), academic-paper = downstream publication engine (paper writing + bilingual abstracts). Recommended flow: deep-research → academic-paper.

3. **deep-research socratic vs full**: socratic = guided Socratic dialogue to help users clarify their research question. full = direct production of research report. When the user's research question is unclear, suggest socratic mode.

4. **academic-paper plan vs full**: plan = chapter-by-chapter guided planning via Socratic dialogue. full = direct paper production. When the user wants to think through their paper structure, suggest plan mode.

5. **academic-paper-reviewer guided vs full**: guided = Socratic review that engages the author in dialogue about issues. full = standard multi-perspective review report. When the user wants to learn from the review, suggest guided mode.

6. **rebuttal-audit vs revision-coach (input-shape gate)**: both touch reviewer comments, so route by INPUT SHAPE, not verbs. Route to `academic-paper rebuttal-audit` ONLY when the user supplies BOTH the reviewer comments AND an existing rebuttal/response draft to evaluate (it does advisory QA, generates nothing). If only reviewer comments are present (no draft yet), route to `revision-coach` (it generates a Response Letter Skeleton). If unclear which, clarify rather than guess. `rebuttal-audit` is standalone/advisory and never emits Schema 11 or marks anything verified.
7. **research-ethics correspondence vs peer review (#668, #907)**: when the user says, or the pasted text shows, that the comments may come from a research ethics or human-subjects protection review (for example, from a research ethics committee or an institutional review board (IRB)), load `academic-paper/references/committee_correspondence_protocol.md` for the `revision-coach` committee-correspondence variant. The Activation gate in `committee_correspondence_protocol.md` decides which comments this variant covers and what to quote from the user before taking it; comments that the gate excludes take normal `revision-coach` (#907). Formal tone and words such as “required” do not establish authority. That branch preserves the source and emits its separate concern tracker; it never emits reviewer priority/severity, Schema 11, a determination, or a resolution claim.
8. **sr-screener vs deep-research systematic-review**: route to `sr-screener` when the user wants eligibility decisions on records they already have (database exports, pasted abstracts, full-text PDFs), or a screening protocol, pilot, conflict adjudication, exclusion audit, or selection-process report. Route to `deep-research` `systematic-review` when the user wants the review itself (question, search, synthesis, PRISMA report). A bare "systematic review" or "PRISMA" request stays with `deep-research`; PRISMA flow numbers for a finished screening go to `sr-screener` `report`. `sr-screener` owns screening decisions; the other skills read its `literature_corpus[]` output and do not re-screen it. Screening starts only when the user asks for it; `systematic-review` mode never hands over to `sr-screener` automatically (routing core, Screening boundary).

## Key Rules

- All claims must have citations
- Evidence hierarchy respected (meta-analyses > RCTs > cohort > case reports > expert opinion)
- Contradictions disclosed with evidence quality comparison
- AI disclosure in all reports
- Default output language matches user input (Traditional Chinese or English)

## Full Academic Pipeline

```
deep-research (socratic/full)
  → academic-paper (plan/full)
    → integrity check (Stage 2.5)
      → academic-paper-reviewer (full/guided)
        → academic-paper (revision)
          → academic-paper-reviewer (re-review, max 2 loops)
            → final integrity check (Stage 4.5)
              → academic-paper (format-convert → final output)
                → Process Summary + AI Self-Reflection Report
```

## Handoff Protocol

### deep-research → academic-paper
Materials: RQ Brief, Methodology Blueprint, Annotated Bibliography, Synthesis Report, INSIGHT Collection

### academic-paper → academic-paper-reviewer
Materials: Complete paper text. field_analyst_agent auto-detects domain and configures reviewers.

### academic-paper-reviewer → academic-paper (revision)
Materials: Editorial Decision Letter, Revision Roadmap, Per-reviewer detailed comments

### deep-research → sr-screener → academic-paper (systematic reviews)
Materials in: screening protocol source (proposal, PROSPERO record, or `systematic-review` mode protocol), database exports (RIS, PubMed .nbib, Web of Science, CSV), full-text PDFs. Materials out: `*_literature_corpus.yaml` (`literature_corpus[]` entries for the Material Passport), PRISMA 2020 counts, methods draft, exclusion reasons, screening log.

## Version Info
- **Suite version**: 3.24.6 (per CHANGELOG.md)
- **Last Updated**: 2026-12-13
- **Author**: Cheng-I Wu
- **License**: CC-BY-NC 4.0
