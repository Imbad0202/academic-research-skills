# ARS Performance Notes

> **Recommended models: Claude Opus 5.6 or Claude Fable 5.2** (at the time of writing) with **Max plan** (or equivalent configuration). Opus 5.6 is the Claude Code default on Pro, Max, Ultra, and Team plans, the Anthropic API, and most cloud providers. The default is Opus 5.5 on Enterprise plans, where your organization must allow Opus 5.6 first, and Sonnet 5.6 on Microsoft Foundry ([default models](https://code.claude.com/docs/en/model-config#default-model-setting)). Select Opus 5.6 with `/model opus` (Claude Code v2.1.354 or later) and Fable 5.2 with `/model fable` (v2.1.321 or later). In Claude apps gateway sessions the gateway sets what `opus` means, and `fable` means Fable 5, so use `/model claude-fable-5-2` there. Run `/model` to see which model a session uses. Both models require data retention by default; an organization under zero data retention needs Anthropic's approval to use them ([details](https://code.claude.com/docs/en/zero-data-retention#model-availability-under-zdr)). Neither model is better at everything. Opus 5.6 costs half as much per token and scores higher on 15 of the 18 rows that compare the two in the summary table of the Opus 5.6 system card (our count, pp. 218-219; unless noted there, scores are at each model's highest effort setting where reported). Fable 5.2 scores higher on the other three: Humanity's Last Exam Diamond without tools, and the two document-work ratings, GDPval-AA (1833 against 1766) and AA-Briefcase (1776 against 1758). Opus 5.5 is above both on those two ratings (1866 and 1789). ARS has not compared the models on its own stages. Opus 5.5 and Fable 5.1 still work: on Anthropic plans and the Anthropic API, select them with `/model claude-opus-5-5` and `/model claude-fable-5-1`; on other providers, use your provider's model ID. A `claude-fable-5-1` saved in your user settings can move to the `fable` alias, and so to Fable 5.2, when you update Claude Code. Current Claude models use adaptive thinking; you no longer set a fixed thinking budget.
>
> **Set the effort level on Opus 5.6 and Fable 5.2.** Claude Code starts both at `medium`, and saves your choice per model, so a level you saved for Opus 5.5 does not apply to Opus 5.6. Before a heavy run (`/ars-full`, `/ars-reviewer`, `/ars-revision-coach`, or a `deep-research` run started in plain language), make sure effort is at least `high`: if it is lower, raise it with `/effort high` or `/effort xhigh` (a level from `low` to `xhigh` typed after `/effort` also becomes your saved default for that model; `max` lasts for the current session only), and keep `xhigh` or `max` if you already use them. For Fable 5.2 this follows the card's research benchmarks: on DRACO deep research and WANDR wide search it scores 82.2 / 73.6 at `medium`, 84.1 / 79.3 at `high`, and 85.2 / 80.6 at `xhigh` (Fable 5.2 card pp. 219, 221). For Opus 5.6 it is a precaution: its card has no DRACO section, Anthropic suggests starting at `medium` and testing other levels on your own tasks, and ARS has not measured the difference. Check at each checkpoint that the stage did what you asked, at any effort level. The Opus 5.6 card describes an early snapshot that was asked to repeat a deep search, ran a quicker and less thorough one, and did not say so until hours later (p. 119). In the Fable 5.2 card's replayed coding sessions the model, tested as Claude Mythos 5.2 (the same underlying model with different safeguards), left doable, requested work undone in 6 to 13% of sessions at `medium` to `xhigh` (Fable 5.2 card p. 34). ARS deliberately does not pin effort in command frontmatter: a pin would also lower a user who chose `xhigh` or `max`.
>
> **Give third-party text to ARS as a file when you can.** Text you paste into your own message can hide instructions, and some models act on them. Opus 5.5 did so more often than earlier models (Opus 5.5 card §6.5.1), and Claude Mythos 5.2, the model Fable 5.2 shares, did so in 0.3 to 0.5% of attempts in a coding test (Fable 5.2 card p. 133). In both cards' tests, the same text arriving through a tool, such as a file read, was never acted on (0 of 105). When Anthropic reran the Opus 5.5 card's test on Opus 5.6, the model did not act on a planted instruction in any attempt (Opus 5.6 card p. 137). ARS has not tested this on its own stages, so the advice stays the same for every model. Claude Code marks large pastes for the model as pasted text, but some can arrive unmarked, for example in your first session after an install ([pasted text](https://code.claude.com/docs/en/terminal-config#how-claude-treats-pasted-text)).
>
> The full academic pipeline (10 stages) consumes a **large amount of tokens** — a single end-to-end run can exceed 200K input + 100K output tokens depending on paper length and revision rounds. Budget accordingly.
>
> Individual skills (e.g., `deep-research` alone, or `academic-paper-reviewer` alone) consume significantly less.

## Estimated token usage by mode

| Skill / Mode | Input Tokens | Output Tokens | Estimated Cost |
|---|---|---|---|
| `deep-research` socratic | ~30K | ~15K | ~$0.60 |
| `deep-research` full | ~60K | ~30K | ~$1.20 |
| `deep-research` systematic-review | ~100K | ~50K | ~$2.00 |
| `academic-paper` plan | ~40K | ~20K | ~$0.80 |
| `academic-paper` full | ~80K | ~50K | ~$1.80 |
| `academic-paper-reviewer` full | ~50K | ~30K | ~$1.10 |
| `academic-paper-reviewer` quick | ~15K | ~8K | ~$0.30 |
| **Full pipeline (10 stages)** | **~200K+** | **~100K+** | **~$4-6** |
| + Cross-model verification | billed by the second provider | billed by the second provider | [+~$3.20-7.00](../shared/cross_model_verification.md#cost-considerations) |

*Estimates based on a ~15,000-word paper with ~60 references. Actual usage varies with paper length, revision rounds, and dialogue depth. Costs measured on Opus 4.x at Anthropic API pricing as of April 2026 — treat as order-of-magnitude anchors under newer models rather than exact quotes.*

> **2026-12 list-price re-derivation.** At 2026-12 list prices, the full-pipeline token figures above (~200K in + ~100K out) come to roughly **~$2.80** per run on Claude Opus 5.6 (US$4 / US$20 per million input / output tokens; Opus 5.5 has the same price), **~$5.60** on Claude Fable 5.2 (US$8 / US$40), and **~$7** on Claude Fable 5.1 (US$10 / US$50), before any cache discount ([model prices](https://platform.claude.com/docs/en/about-claude/models/overview)). This is arithmetic on the token columns, not a re-measurement: no pipeline run has been re-timed on any of these models. All of them always reason (thinking cannot be disabled), so dialogue-heavy modes may spend more output tokens than the Opus 4.x rows recorded, and a higher effort level can add more.

> **v3.11 citation verification (#182).** The deterministic citation-existence gate calls external bibliographic APIs (Semantic Scholar / OpenAlex / Crossref / arXiv, plus doi.org for DOIs, and DataCite or JaLC for the DOIs they register), not the LLM, so it adds **no Claude token cost** to the figures above — only network latency when it looks a reference up online. The persistent SQLite cache (`~/.cache/ars/verification.db`, 90-day TTL) lets a verified paper be reused across drafts. With `ARS_CACHE_REVALIDATE=1`, old entries are checked online again. See [SETUP](SETUP.md#citation-verification-cache-v311-182).

## Recommended Claude Code settings

| Setting | What it does | How to enable | Docs |
|---|---|---|---|
| **Agent Team** (optional) | Enables `TeamCreate` / `SendMessage` tools for manual multi-agent coordination. **ARS's internal parallelization does not require this flag** — skills spawn subagents via the built-in `Agent` tool directly. Only useful if you want to manually orchestrate persistent team workflows across sessions. | Set `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` (research preview) | Experimental feature — no stable docs yet |
| **Auto mode** (recommended) | Auto-accepts most tool actions so long pipeline runs keep moving, while a server-side classifier still blocks actions that escalate beyond what you asked for (e.g. production deploys, force-pushes or direct pushes to main, data exfiltration). Explicit ask rules and classifier blocks can still prompt. The middle ground between manual approval and zero checks. | Launch with `claude --permission-mode auto` (when available), or set `"permissions": { "defaultMode": "auto" }` in `~/.claude/settings.json`; verify the active mode after startup (research preview) | [Permission modes](https://code.claude.com/docs/en/permission-modes) |
| **Skip Permissions** | Skips routine tool-use confirmations with no safety checks. Faster than auto mode but removes all guardrails. Intended for ephemeral isolated sandboxes without internet access, not real development machines. | Launch with `claude --dangerously-skip-permissions` (equivalent to `--permission-mode bypassPermissions`) | [Permission modes](https://code.claude.com/docs/en/permission-modes) |

> **⚠️ Choosing a mode**: For long pipeline runs with fewer permission prompts, auto mode is the recommended setting. The pipeline still stops at each checkpoint for your answer. Auto mode keeps most long runs moving while a classifier gates dangerous escalations, though ask rules and classifier blocks can still prompt. Auto mode is a research preview: it does not guarantee safety and is not a replacement for human review on sensitive operations, and its behavior may change. Skip Permissions removes that safety net entirely and should only be used in an isolated sandbox without internet access, where you are comfortable with Claude executing file reads, writes, and shell commands with no checks.

### v3.7.0 Plugin agents and model routing

When ARS is installed as a Claude Code plugin (`/plugin install academic-research-skills`), four agents are exposed as plugin-shipped subagents. `screening-reviewer-agent` reads only (`Read, Grep`) and takes its model from `sr-screener`'s `screening_config.json`. The other three are downstream workers: `synthesis-agent`, `research-architect-agent`, and `report-compiler-agent` (underscore names before #1037). Each of the three declares `model: inherit` in its frontmatter, which means they run under the **dispatching session's model** rather than a pinned floor:

- An Opus session running the full pipeline gets Opus agents, preserving the integrative depth those agents were designed for.
- A Sonnet session gets Sonnet agents, matching the cost/latency profile of the parent run.
- The agents never silently fall back to Haiku — `inherit` resolves through the parent session's model, which is itself gated by the project policy of "no Haiku for ARS runs."

Since #514 (shipped in #521), each of the three also carries a pinned tools allowlist in the same frontmatter — `tools: Read, Write, Edit, Grep, Glob`, no shell and no network fetch — so dispatch-time capability is least-privilege; the exact value is CI-locked by `scripts/check_tools_allowlist.py` (#524).

This means **plugin-agent token costs track the per-mode estimates above unchanged** (with `ARS_MODEL_TIERING` unset); there is no separate plugin agent surcharge or discount, because dispatched agents inherit the same model the parent run already pays for. Under `ARS_MODEL_TIERING=economy`, plugin-exposed execution-type agents (e.g. `report-compiler-agent`) follow the tiering rule instead — one tier below the session model, floor Opus-class (see `shared/model_tiering.md`). If you change the main session model mid-pipeline (e.g., downshift to Sonnet for a long revision pass), the next agent dispatch picks up the new floor automatically.

Other ARS agents (`bibliography_agent`, `literature_strategist_agent`, etc.) are not plugin-exposed in v3.7.0; they remain in-skill prompt templates that the main session executes inline, with no separate model routing layer **by default**. The opt-in `ARS_MODEL_TIERING` switch (#517) adds a dispatch-time routing rule on top: when a tiering direction applies to a role, the session dispatches it as a subagent pinned to the target tier (inline roles included — dispatch-as-subagent is the mechanism); with the flag unset, this paragraph describes behavior unchanged. See `shared/model_tiering.md`.

**Tiering with Opus 5.6 and the Fable models (2026-12).** The tier ladder puts the Fable models above Opus 5.6 because that is the vendor's lineup order, not because a Fable model scores higher on every task (see the model note at the top of this page). On an Opus 5.6 session, `quality-boost` sends the checkpoint calls to the frontier tier. Where the runtime resolves that tier to Fable 5.2, the calls cost 2 times the Opus 5.6 per-token list price, for a benefit ARS has not measured; you can try a higher session effort first. ARS has not measured which of the two costs less: `quality-boost` raises the price of the checkpoint calls only, while a higher effort level can add tokens to every call in the session. On a Fable session, `economy` sends execution-type agents to the Opus class. The `opus` alias means Opus 5.6 on the Anthropic API and most cloud providers, though some setups give an older Opus ([aliases](https://code.claude.com/docs/en/model-config#model-aliases)); the quality cost of that trade is also unmeasured on ARS. In both directions, a subagent dispatched on another model does not carry the effort level you chose for the session ([effort of subagents](https://code.claude.com/docs/en/model-config#effort-level-of-subagents-and-teammates)).

## Long-running session management

The full academic pipeline is designed for human-in-the-loop execution, with mandatory user confirmation at every stage. In practice, a full run often spans hours to days — longer than Anthropic's prompt cache TTL (5 minutes). Two consequences:

1. **Cache misses between checkpoints are normal.** When a stage checkpoint pauses longer than 5 minutes, the next stage reads its context uncached. This is an unavoidable cost of human-paced pipelines.
2. **Cross-session resume relies on Material Passport.** To resume in a new session, give ARS your Material Passport and the run ledger file beside it (`<passport-stem>_run_ledger.yaml`), which holds your earlier answers; the orchestrator reads `compliance_history[]` and stage completion markers to locate your breakpoint.

### v3.6.2 Sprint Contract reviewer cost (always-on for `full` / `methodology-focus`)

The Schema 13 sprint contract gate splits each reviewer agent's run into Phase 1 (paper-content-blind, commits scoring plan) + Phase 2 (paper-visible review). For modes that ship templates (`full` panel 5 + `methodology-focus` panel 2), each reviewer therefore costs roughly two LLM turns instead of one. `calibration`, `guided` and `quick` do not use this contract. `re-review` has its own contract with three calls (`shared/contracts/re_review/`).

| Skill / Mode | Effect on tokens | Notes |
|---|---|---|
| `academic-paper-reviewer full` | ~+30-40% input + small output bump per reviewer × 5 reviewers | Each reviewer reads the contract template + paper metadata in Phase 1, then full paper in Phase 2 |
| `academic-paper-reviewer methodology-focus` | Same shape, panel 2 | Two reviewers (Journal-Fit Reviewer + methodology) each run two phases |
| Synthesizer (always one) | +~2-3K input | Reads contract + reviewer outputs to run three-step mechanical protocol |

Empirical measurement pending real review runs at scale. The two-phase shape is non-optional for the gated modes; treat as fixed overhead, not a tunable.

### v3.4.0 compliance agent cost

Adding the mode-aware `compliance_agent` to Stage 2.5 and Stage 4.5 increases full-pipeline SR tokens by approximately:

| Skill / Mode | Input Tokens | Output Tokens | Estimated Cost |
|---|---|---|---|
| Stage 2.5 check alone | +~5–8K | +~3–5K | +~$0.15 |
| Full pipeline SR (2.5 + 4.5) | +~10–15K | +~5–8K | +~$0.30 |
| `academic-paper full` (pre-finalize) | +~3–5K | +~2–3K | +~$0.08 |

These are on top of the existing per-skill costs in the table above (same 15,000-word / 60-reference basis; see the footnote below that table). Cross-model verification costs (if enabled) are unchanged.

### v3.6.3 Passport reset boundary (opt-in)

When `ARS_PASSPORT_RESET=1` is set, every FULL and MANDATORY checkpoint becomes a context-reset boundary. The intended workflow is:

1. Run a stage to FULL checkpoint in session A.
2. Copy the `[PASSPORT-RESET: hash=<hash>, stage=<completed>, next=<next>]` tag from the checkpoint notification.
3. Start a fresh Claude Code session (session B) and paste `resume_from_passport=<hash>`. Optional overrides: `resume_from_passport=<hash> stage=<n> mode=<m>`.
4. Session B loads only the passport ledger; no replay of session A's turns. The orchestrator locates the matching `kind: boundary` entry, appends a `kind: resume` entry to consume it, and continues. If the boundary carries a `pending_decision`, the orchestrator always asks you that question first, even when you supply `stage=`. The resumed stage is then determined by: a `stage=` override if supplied, else the chosen option's `next_stage`, else the recorded `next` field. `next` MAY be `null` when all decision branches terminate.

**When reset beats continuation:**

- Long pipelines where session A has accumulated >100K input tokens of context that the next stage does not actually need.
- `systematic-review` mode runs where stage independence is cleanly defined by the Material Passport.
- Any case where you hit the 5-minute prompt-cache TTL mid-pipeline; a reset lets the next stage start fresh instead of paying a cache miss on a bloated context.

**When continuation still wins:**

- Short pipelines (< 30K input tokens end-to-end).
- Stages with implicit in-session state that the passport does not capture (e.g., a Socratic dialogue branch the user wants to keep warm).
- When the flag is OFF, continuation is the unchanged pre-v3.6.3 default.

**Passport file location convention:**

By default, the orchestrator looks for the passport file in `./passports/<slug>/` or matching `./material_passport*.yaml` relative to the current working directory. Resolving the hash to a passport file on disk is the integrator's responsibility; the orchestrator loads whichever passport the enclosing tool provides. See §"Passport file location convention" above for the `./passports/<slug>/` default.

The resume command only defines the hash and optional stage/mode overrides:

```
resume_from_passport=<hash> [stage=<n>] [mode=<m>]
```

There is no path syntax on the resume command itself. Custom passport locations are configured in the project's `CLAUDE.md` or handled by the integrator's tooling before the orchestrator is invoked.

**Empirical token savings:** measurement pending a real `systematic-review` run with instrumentation. This section will be updated with observed token deltas once available; until then, no numeric claim is made. See [`../academic-pipeline/references/passport_as_reset_boundary.md`](../academic-pipeline/references/passport_as_reset_boundary.md) for the full protocol.

## Literature corpus ingestion (v3.6.4+)

The Material Passport `literature_corpus[]` field is populated by adapters that you run, or by the `report` mode of `sr-screener`. Three reference adapters ship with v3.6.4: `scripts/adapters/folder_scan.py`, `scripts/adapters/zotero.py`, `scripts/adapters/obsidian.py`. See [`scripts/adapters/README.md`](../scripts/adapters/README.md) for how to run them and how to write your own.

### Performance posture

- Adapters run out-of-band (before an ARS session, not during). Their runtime is the user's problem, not ARS's.
- Adapters must be deterministic: re-running on identical input produces byte-identical output modulo timestamps.
- `literature_corpus[]` entries are sorted by `citation_key`; rejections are sorted by `source`.
- Adapter output size grows linearly with corpus size. A 500-entry Zotero library typically produces a passport of ~300 KB YAML. ARS consumers should lazy-load when the corpus is large.

### Ingestion-layer boundaries

- Does not ingest PDFs, extract text, or run OCR.
- Does not call the Zotero Web API, Notion API, or any live service.
- Does not fetch paywalled content or use user credentials to access institutional libraries.

These boundaries are deliberate and reflect the ARS data-layer decision: ARS is a writing/review-layer framework; corpus integration stays in user-owned code. Users who want API-based live-sync adapters are expected to write them themselves, using the three reference adapters as starting points.

### Consumer-side integration

As of v3.6.5, two literature agents read `literature_corpus[]` via the **corpus-first, search-fills-gap** flow: `deep-research/agents/bibliography_agent.md` (Phase 2) and `academic-paper/agents/literature_strategist_agent.md` (Phase 1). Both consumers follow the same five-step shared flow and four Iron Rules (Same criteria / No silent skip / No corpus mutation / Graceful fallback on parse failure). Search Strategy reports gain a PRE-SCREENED reproducibility block that enumerates included / excluded / skipped corpus entries with F3 zero-hit and F4 provenance reporting. Consumer integration is presence-based — auto-engages when the passport carries a non-empty `literature_corpus[]` and parses cleanly; parse failures fall back to external-DB-only flow with a `[CORPUS PARSE FAILURE]` surface.

See [`academic-pipeline/references/literature_corpus_consumers.md`](../academic-pipeline/references/literature_corpus_consumers.md) for the full consumer protocol. `citation_compliance_agent` corpus integration is deferred (target version TBD post-v3.8).

### v3.6.5 corpus consumer cost (presence-gated)

When the Material Passport carries a non-empty `literature_corpus[]`, the reads of these two agents scale with corpus size. The PRE-SCREENED block emit itself is prompt-layer (effectively free); the LLM cost is Step 1 pre-screening — applying the current Inclusion / Exclusion criteria to each corpus entry's `title` (always present) and any populated optional fields (`abstract` / `tags`).

| Corpus size | Step 1 pre-screening (per consumer) | Notes |
|---|---|---|
| Empty / absent | 0 | External-DB-only flow runs unchanged |
| ~50 entries (typical Zotero subset) | +~3-5K input + ~1-2K output | Title + abstract scan |
| ~200 entries | +~10-15K input + ~3-5K output | Title-only scan dominates; abstract scan only when populated |
| ~500 entries (large library) | +~25-40K input + ~8-12K output | Consider trimming the corpus before passport emit |

Step 2 search-fills-gap reduces external-DB cost when `uncovered_topics` is small (case A), which can offset Step 1 cost. Empirical net delta pending real systematic-review run instrumentation; until then, no aggregate numeric claim is made. Parse failures cost roughly one short turn (parse + emit `[CORPUS PARSE FAILURE]` + fall back).
