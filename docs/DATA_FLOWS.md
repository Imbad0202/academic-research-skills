# Data Flows: What Leaves the Machine, What Is Stored, and for How Long

**Purpose.** ARS touches the network in a small number of places and persists a small
number of local stores. Each is documented at its own feature page; this file is the
single user-facing map — one row per network touchpoint and one row per local store.

**Origin.** ISO/IEC 42001-spirit gap assessment
([`audits/iso42001-spirit-gap-assessment-2026-08-17.md`](../audits/iso42001-spirit-gap-assessment-2026-08-17.md),
finding T-7, [#758](https://github.com/Imbad0202/academic-research-skills/issues/758)).
Transparency here is one of this repo's distilled operating principles (with
informative anchors to ISO/IEC 42001) — not an ISO-mandated artifact.

## Scope

This page covers the network calls and stores that **ARS's own scripts** perform. The
boundaries around that scope:

- **The Claude session itself is not on this map.** Everything you type, every file the
  session model reads, and any web search/fetch the model performs while executing the
  research skills travels over your Claude platform connection under your Anthropic
  account settings. That path exists with or without ARS and is governed by the
  platform, not by this repo.
- **Maintainer/evaluation harnesses are not user paths.** A few repo scripts exist
  only for maintainers running measurements (e.g. `scripts/dispatch_e4_panel.py`
  and `scripts/dispatch_calibration_panel.py` through `claude -p` — the latter
  also sends the operator's own `ANTHROPIC_API_KEY` to the Anthropic API's
  `GET /v1/models` as a zero-cost credential preflight before the first billed
  call — `scripts/run_review_criteria_constructive_value.py` through
  the Codex CLI, `scripts/check_ranking_lift.py` through `gh api`,
  `scripts/dispatch_panel_claim_audit.py` (#1002) through the Codex CLI, the
  agy CLI, the Gemini API with the operator's own `GEMINI_API_KEY`, which
  goes only into the request header, and the Claude CLI with the operator's
  own subscription token, which goes only into that call's environment). They send
  content through locally authenticated CLIs when a maintainer invokes them, are
  never triggered by any user-facing feature, and are deliberately excluded from
  the touchpoint tables below. One GitHub workflow in this repo also sends content to a
  model: when the maintainer opts in on a manual run, `claude-maintenance.yml` sends the
  public diff of one pull request to Anthropic
  ([`.github/claude-maintenance.md`](../.github/claude-maintenance.md)).
  `scripts/cloud_publish.py` pushes a work branch of this repository, opens a pull request or
  posts a comment on GitHub when the maintainer's own cloud session runs it.
- **Nothing here publishes.** No ARS component is designed to submit, post, or upload
  your work anywhere autonomously — every network row below is a *lookup* (sending
  queries or citation metadata to read public indexes), an *update check*, or an
  *explicitly consented* verification call. This is the same first-party scope boundary
  stated in [`POSITIONING.md`](../POSITIONING.md), and it inherits that page's
  qualifier: a scope boundary and review criterion, not a runtime guarantee.

## Network touchpoints

### The citation-verification gate (four bibliographic indexes)

The deterministic citation-existence gate (#182) fires at the Stage 2.5 / 4.5
integrity gates or on standalone `verify_passport.py` / `verify_citation` calls,
cache-through by default. Each resolver sends the same payload class — identifiers
(DOIs/arXiv ids) and title query strings of your references; author/year metadata is
used locally for matching, not transmitted — and all four work
without any account or key; keeping the gate key-free is a deliberate reproducibility
choice. Off switch: don't run script-backed verification; prompt-only modes make no
calls.

After a review, `scripts/verify_panel_recommendations.py` (#1001) sends the same
payload class for the works that Reviewer 2 and Reviewer 3 suggest: titles and any DOI or
arXiv ID they give, through the same four clients. It runs live and does not read or write
the verification cache. A review runs it automatically, and it has no setting that turns
it off.

| Resolver | Endpoint | Credentials (optional) | Per-index note |
|---|---|---|---|
| `scripts/semantic_scholar_client.py` | `api.semanticscholar.org` | `S2_API_KEY` (raises rate limit) | |
| `scripts/openalex_client.py` | `api.openalex.org` | `OPENALEX_API_KEY` | Polite-pool email sent if you configure one |
| `scripts/crossref_client.py` | `api.crossref.org` | none (polite email optional) | Polite-pool email rides the `User-Agent` header |
| `scripts/arxiv_client.py` | `export.arxiv.org` | none | ToU-aligned ≥3 s pacing |
| `scripts/doi_authority_client.py` (#1232) | `doi.org` (doiRA), `api.datacite.org`, `api.japanlinkcenter.org` | none | Not an index: the full DOI of each nonmanual entry goes to doiRA; DataCite or JaLC metadata is fetched only for DOIs those agencies register |

### Everything else

| Touchpoint | When it fires | What is sent | Recipient | Credentials | Off switch |
|---|---|---|---|---|---|
| Chinese-literature resolver (`scripts/chinese_literature_client.py`, #595) | **Callable client only (no CLI wrapper) — deliberately NOT wired into the four-index verification gate** (the same reproducibility choice) | DOI prefixes / DOIs of the works you resolve; the PubMed path additionally sends your NCBI contact email (required by E-utilities) and bibliographic search coordinates (journal/volume/page, author/year) | `doi.org` (RA lookup + resolution), `hdl.handle.net`, NCBI E-utilities (`eutils.ncbi.nlm.nih.gov`) | NCBI email required for the PubMed path; NCBI API key optional (does not relax the client's polite pacing) | Don't call the client |
| Claim-standing discovery adapters (`scripts/claim_standing_discovery.py`, #655) | Only under an explicit consent-bound query plan; the evaluation substrate is offline by default | **Claim-derived search query strings** (they can derive from unpublished claims — hence the consent gate and the per-transmission ledger) + date filters | The same four indexes above | none (fixed User-Agent; the resolver clients' env keys are not consumed) | No consent → no calls; every transmission is ledgered |
| Timeline bootstrap (`scripts/bootstrap_timeline_yaml.py`, v3.9.4 opt-in) | Standalone CLI you invoke to seed `timeline.yaml` from a literature corpus; `--dry-run` makes no calls | DOIs of your corpus entries | `api.crossref.org` | none (needs the optional `requests` package; absent, lookups are treated as an outage) | Don't run it, or pass `--dry-run` |
| Manuscript retraction check (`scripts/check_manuscript_retractions.py`, #1108, opt-in) | Only when you ask for it; `--dry-run` lists the DOIs and sends nothing, and during a review ARS shows you that list first | The DOIs in the list file you provide, and nothing else from the manuscript; live lookups that do not read or write the verification cache | `api.openalex.org`, `api.crossref.org` | `OPENALEX_API_KEY` optional; polite email optional | Don't ask for it, or stop after the dry run |
| Cross-model verification transport | Only when `ARS_CROSS_MODEL` is configured **and** you give explicit per-session consent — the env var is configuration, not consent ([`shared/cross_model_verification.md`](../shared/cross_model_verification.md)) | Up to **manuscript content**: integrity-gate samples, the blind Devil's-Advocate critique input, the full paper for the consent-gated Reviewer-2 seat, the research question and draft methodology or the reviewer reports for the blind checkpoints, revised passages for re-review, and the dialogue that the collaboration observer reads | `api.openai.com`, `generativelanguage.googleapis.com`, or the OpenAI-compatible base URL you set (`ARS_OPENAI_COMPAT_BASE_URL`, e.g. DeepSeek) | `OPENAI_API_KEY` / `GOOGLE_AI_API_KEY` / `ARS_OPENAI_COMPAT_API_KEY` (required for this feature) | Leave `ARS_CROSS_MODEL` unset (zero calls), or decline consent per session |
| Codex audit wrapper (`scripts/run_codex_audit.sh`) | Only when a human, CI step, or SubagentStop hook invokes it (same-session in-LLM invocation is forbidden by its header contract); `--dry-run` writes and sends nothing | Audit prompts containing the **deliverable and supporting files' contents** | OpenAI, through the local Codex CLI login | Codex CLI auth | Don't invoke it |
| ChatGPT-subscription citation transport (`scripts/cross_model_codex_transport.py`, #630) | Only when `ARS_CROSS_MODEL_TRANSPORT=codex`; citation-integrity calls **only** (never DA / reviewer / judgment calls) | One reference's citation text plus its exact `citation_context` — the sentence where it is cited, which can contain unpublished manuscript text — sent through the local Codex CLI in a read-only sandbox with an auth-only ephemeral home | OpenAI, through your Codex CLI ChatGPT login | Codex CLI subscription login | Unset `ARS_CROSS_MODEL`, or decline consent. Unsetting only the transport selector, or setting it to `api`, moves these calls to the API; a value other than `codex` or `api` fails visibly |
| SessionStart update check (`scripts/ars_update_check.sh`, #544; plugin installs only) | A *successful* check is reused for 24 h unless the installed version changes (a failed attempt writes no state and may retry at the next session start); 3-second total ceiling, redirects followed, silent on failure | **No user data** — fetches a public `plugin.json` and compares versions | `raw.githubusercontent.com` by default; `ARS_UPDATE_CHECK_REMOTE_URL` overrides the endpoint | none | `ARS_UPDATE_CHECK=0` |
| Citation-gate measurement (`scripts/measure_citation_existence.py`, #1234) | Only when you run it by hand; CI and the skills never do | Requests for random public records, then DOIs and titles of the references in the folder's `items.json`: those records and faulty references made from them, or references that you supply | The recipients of the citation-verification gate above, except arXiv; Semantic Scholar only when `S2_API_KEY` is set | The gate's optional keys and polite-pool email | Don't run it |
| Manual smoke tests (`scripts/cross_model_smoke_test.sh`, `scripts/cross_model_smoke_test_codex.sh`) | Only when you run them by hand; CI never does | Public sample citation metadata | The provider under test | The provider's key / login | Don't run them |

Notes:

- **Agent-side lookups use the same indexes.** Outside the script clients, the
  research/verification agents (`bibliography_agent`, `source_verification_agent`,
  `integrity_verification_agent`) query the same four indexes at ingest and
  verification time, following the per-index API protocol docs under
  `deep-research/references/`. Same payload class (citation metadata), same
  endpoints; executed through the session's tooling.
- Resolver clients never log or echo credentials; polite-pool emails and API keys are
  stripped from error messages (see each client's redaction comments).
- CI runs against checked-in synthetic fixtures
  (`scripts/test_transport_fixture_citation_gate.py`); no CI job performs live
  resolver or provider calls.

## Local stores

| Store | Path | Content | Lifetime | How to delete |
|---|---|---|---|---|
| Citation-verification cache | `~/.cache/ars/verification.db` (override: `ARS_VERIFICATION_CACHE_PATH`) | Per-citation resolver outcomes (SQLite) | 90-day TTL per entry — expiry means a cache miss, not deletion; expired rows persist on disk until overwritten by a later re-verification, invalidated, or the file is deleted. Staleness advisory after `ARS_CACHE_STALE_ADVISORY_DAYS` (default 30), live re-validation via `ARS_CACHE_REVALIDATE=1` | `/ars-cache-invalidate <citation_key>` per key, or delete the file |
| Update-check state | `~/.cache/ars/update-check` (override the folder: `ARS_UPDATE_CHECK_STATE_DIR`) | A state label (`UP_TO_DATE` / `UPDATE_AVAILABLE`) plus installed and remote version strings | Re-fetched when older than 24 h or when the installed version changes | Delete that file only, because the citation-verification cache is in the same folder; `ARS_UPDATE_CHECK=0` stops new writes |
| Retraction-status cache (`scripts/retraction_status.py`) | A caller-supplied SQLite path (no default location) | DOI-keyed resolver observations with timestamps | No automatic expiry; observations older than the 30-day threshold are marked stale, not deleted | Delete the file |
| Material Passport + project ledgers | The passport path **you** name per run (never a hidden global location) | Your research content: corpus entries, the run-wide constraints you confirmed, in your words (`standing_constraints[]`, #927), references an integrity gate judged `NOT_FOUND` (`excluded_sources[]`, #936), read-attestation ledger, reset boundaries, compliance history, claim-standing consent receipts / transmission ledgers | No TTL — user-owned project files | Delete with your project |
| Corpus adapter rejection log (`scripts/adapters/`) | The `--rejection-log` path **you** name | The corpus items the adapter left out, with reasons | No TTL — user-owned project file | Delete the file |
| Run ledger (`scripts/run_ledger.py`, #887) | `<passport-stem>_run_ledger.yaml` beside the passport you name, with an empty peer lock file named after it | Your initial instructions and checkpoint answers **in your exact words**, checkpoint questions, partly collected answers, receipts for tool steps, progress counters, and hashes of transient input files. The whole file is never put into a dispatch; a dispatch that relays one decision quotes that decision's words, and the session model reads the file over your Claude platform connection | No TTL — user-owned project file | Delete the file and its lock file; during a run, deleting it means earlier decisions are asked again. Do not name it as a supporting file for the Codex audit wrapper, which sends the contents of the files it is given |
| Evidence source folder (#933) | The folder the pipeline names for each integrity gate: `<passport-stem>_evidence_sources/stage-2.5/` or `stage-4.5/` beside the passport you name, or run-local storage outside the repository when the run has no passport file | One `.txt` file per cited source the integrity check matched a claim against: the source text it retrieved during verification, which can be a whole article. The checkpoint reads only the files its evidence rows name, to check the displayed excerpts against them; the files are not put into other dispatches | No TTL — user-owned project files; a correction round at the same gate rewrites the files for the sources it re-checks and rebuilds every row that names them | Delete the folder; the evidence rows of that gate's report then cannot be rendered again, and the gate's verdict is unchanged. Do not name the files as supporting files for the Codex audit wrapper, which sends the contents of the files it is given |
| sr-screener work and output folders (`sr-screener/scripts/`) | The `--work` and `--out` folders **you** name per review | Parsed and de-duplicated records (titles, abstracts, keywords), batch files, generated run scripts, reviewer decisions with reasons, merged decisions, QC candidates, your overrides; outputs: screening log, RIS groups, PRISMA counts, methods draft, `literature_corpus[]` file (no abstracts). The scripts make no network calls; reviewer subagents read the batch files over your Claude platform connection | No TTL — user-owned project files | Delete the folders |
| Citation-gate measurement folder (`scripts/measure_citation_existence.py`, #1234) | The `--out` folder **you** name; a folder inside the repository is refused | Public records and faulty references made from them (some join real people to works they did not write), or a full copy of the file you give with `--items`; the gate result of each reference that was measured; the counts | No TTL — user-owned files | Delete the folder. Give the measurement a folder of its own, because the script accepts one that holds other files |
| Codex transport working dir | A per-call `ars-codex-citation-*` temporary directory | Auth-only ephemeral home, empty working root | Removed automatically when the call returns | Automatic |

The settings you can change are in [`SETUP.md`](SETUP.md) § Citation verification cache
and § Optional environment flags.

The suite itself contains no telemetry and no analytics endpoint, and requires no
account with the ARS project; the tables above cover the network calls and the main
stores of this repository's own scripts. A CI lint (`scripts/check_data_flows.py`) holds one
direction of that mechanically — a script that gains a *direct* network import, or a
shell script that gains a `curl`, fails CI until it has a row here. Paths that reach
the network indirectly — through a spawned CLI (the codex transport rows), or through
the session's own tooling following a protocol doc — are held by review, not by the
lint.

## Related

- [`SECURITY.md`](../SECURITY.md) — data exfiltration and credential leakage are
  explicitly in scope for vulnerability reports; anything beyond this map is
  report-worthy.
- [`THIRD_PARTY.md`](../THIRD_PARTY.md) — community projects around ARS and their own
  policies (this map covers the core suite only).
- [`docs/SETUP.md`](SETUP.md) — installation, environment flags, and the canonical
  home of the cache and cross-model configuration this map summarizes.
- [`shared/cross_model_verification.md`](../shared/cross_model_verification.md) — the
  consent boundary and provider table for the cross-model rows.
- `docs/CONTROL_AVAILABILITY.md` (lands with PR #768) — which of these code paths even
  exist in your install channel.
