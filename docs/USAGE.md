# Using ARS

What to say to start each mode, which languages and formats are supported, and how to bring in experiments. [MODE_REGISTRY.md](../MODE_REGISTRY.md) lists every mode with its output, and [ARCHITECTURE.md](ARCHITECTURE.md) shows the agents, artifacts, and checks at each stage.

## Usage

### Quick Start

```
# Start a full research pipeline
You: "Run the full research pipeline on AI's impact on higher education QA"

# Start with Socratic guidance
You: "Guide my research on AI in educational evaluation"

# Write a paper with guided planning
You: "Guide me through writing a paper on demographic decline"

# Review an existing paper
You: "Review this paper" (then provide the paper)

# Check pipeline status
You: "status"
```

### Individual Skills

#### Deep Research (8 modes)

```
"Research the impact of AI on higher education"       → full mode
"Give me a quick brief on X"                          → quick mode
"Do a systematic review on X with PRISMA"             → systematic-review mode
"Guide my research on X"                              → socratic mode (guided)
"Fact-check these claims"                             → fact-check mode
"Do a literature review on X"                         → lit-review mode
"Compare these papers in WHY/HOW/WHAT format"         → three-way-scan mode
"Assess this source before I cite it"                  → review mode
```

#### Academic Paper (11 modes)

```
"Write a paper on X"                                  → full mode
"Guide me through writing a paper"                    → plan mode (guided)
"Build a paper outline"                               → outline-only mode
"Revise my draft using these reviewer comments"        → revision mode
"Parse these reviewer comments into a roadmap"        → revision-coach mode
"Write an abstract for this paper"                    → abstract-only mode
"Turn this into a literature review paper"            → lit-review mode
"Convert to LaTeX" / "Convert citations to IEEE"      → format-convert mode
"Check citations"                                     → citation-check mode
"Generate an AI disclosure statement for NeurIPS"     → disclosure mode
"Audit my rebuttal draft against the reviews"         → rebuttal-audit mode
```

#### Academic Paper Reviewer (6 modes)

```
"Review this paper"                                   → full mode (Journal-Fit Reviewer + R1/R2/R3 + Devil's Advocate)
"Quick assessment of this paper"                      → quick mode
"Guide me to improve this paper"                      → guided mode
"Check the methodology"                               → methodology-focus mode
"Verify the revisions"                                → re-review mode
"Calibrate this reviewer against my gold set"         → calibration mode
```

> Re-review compares your revision with the first review, so keep all the files from that review and from your revision.

#### Academic Pipeline (Orchestrator)

```
"I want to write a complete research paper"           → full pipeline from Stage 1
"Start the pipeline with my existing paper"           → mid-entry at Stage 2.5 (integrity first)
"Start the pipeline: revise with these reviews"       → mid-entry at Stage 4
resume_from_passport=<hash>                           → resume a run that had ARS_PASSPORT_RESET=1 set
```

> [Resuming a run](../academic-pipeline/references/passport_as_reset_boundary.md) explains how to continue in a new session.
>
> After Stage 5, you can have ARS write the **Stage 6** process record, which includes a Collaboration Quality Evaluation on six dimensions (1–100 each), or decline it.

#### SR-Screener (8 modes)

```
"Turn my proposal into a screening protocol"          → protocol mode
"Is this abstract eligible for my review?"            → quick mode (single-reviewer triage)
"Pilot the screening with my seed studies"            → pilot mode
"Screen these database exports"                       → ta-screen mode
"Screen the full texts of the advanced records"       → ft-screen mode
"Adjudicate the conflicts in my Rayyan export"        → adjudicate mode
"Double-check my exclusions"                          → audit mode
"Give me the PRISMA numbers for the screening"        → report mode
```

> Full screening needs subagents. First, your team labels a pilot set, and ARS must not exclude any record that your team kept. ARS then shows the estimated number of agent calls and waits for your approval.

### Supported Languages

- ARS talks to you in the language you use, such as Traditional Chinese or English.
- Academic Paper drafts in Traditional Chinese, English, or both. The abstract is in both languages by default, or in one if you choose.
- A peer review follows the language of the manuscript unless you ask for another.
- SR-Screener records its protocol, decisions, and reasons in English unless your protocol says otherwise.

> **Using a different language?** Socratic mode (deep-research) and Plan mode (academic-paper) use **intent-based activation** — they detect the meaning of your request, not specific keywords. This means you can start them in **any language**.
>
> Whether a skill activates at all depends on its description and `Trigger Keywords` section. Most skills list keywords in English, Traditional Chinese, Korean, and Spanish, but coverage differs by skill. If a skill isn't activating reliably in your language, you can add your language's keywords to the `### Trigger Keywords` section in each `SKILL.md` file to improve matching confidence.

### Supported Citation Formats

- APA 7.0 (default, including Chinese citation rules; Deep Research reports use APA only)
- Chicago (Notes-Bibliography and Author-Date)
- MLA 9
- IEEE
- Vancouver

### Supported Paper Structures

- IMRaD (empirical research)
- Thematic Literature Review
- Theoretical Analysis
- Case Study
- Policy Brief
- Conference Paper

## Companion: Experiment Agent

If your research involves running experiments (code or human studies) before writing, the [Experiment Agent](https://github.com/Imbad0202/experiment-agent) skill fills the gap between ARS Stage 1 (RESEARCH) and Stage 2 (WRITE).

```
ARS Stage 1 RESEARCH  →  RQ Brief + Methodology Blueprint
        ↓
  experiment-agent     →  run/manage experiments → validate results
        ↓
ARS Stage 2 WRITE     →  write paper with the results you bring back
```

**What it does**: executes code experiments (Python, R, etc.) with real-time monitoring, manages human study protocols with IRB ethics checklist, interprets statistics with 11-type fallacy detection, and verifies reproducibility. Your institution still does the actual ethics review.

**How to use together**: pause the ARS pipeline after Stage 1, run experiments in a separate experiment-agent session, then bring the results back to ARS Stage 2, together with the Material Passport and the rest of the Stage 1 handoff, including its preregistration receipt. ARS requires zero modification. See the [experiment-agent README](https://github.com/Imbad0202/experiment-agent) for setup instructions.

**Tell ARS about your experiments (#260, #925)**: after Stage 1, or when you enter at a later stage, ARS asks whether the paper reports experiments or data analyses that you ran yourself. It records your answer and does not guess from the manuscript. If you ran any, give ARS a record of each one: what you planned, what you ran, negative results, and known limitations. If you ran none, say so, even for a literature-only paper. You can pause after Stage 1, run the experiments, and record them when you return, before writing starts. [handoff_schemas.md](../shared/handoff_schemas.md) lists the fields.

**Teaching-side companion**: [Teaching Skills](https://github.com/YujxZJCN/teaching-skills) applies the ARS architecture (skill ensembles, shared contracts, staged gates, a Course Passport) to the teaching side of academic life — course design → lessons → assessment → delivery → reflection; its `sotl` mode hands classroom-inquiry projects off to ARS deep-research / academic-paper for the publication phase.
