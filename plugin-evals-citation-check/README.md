# plugin-evals-citation-check — `academic-paper` citation-check flow

Eval suite for `claude plugin eval`. One flow per suite: **citation-check**
(manuscript excerpt + reference list + a user-supplied "source pack" → citation
error report). Sibling of `plugin-evals/` (revision-coach); the two suites do not
share cases.

Quality spec (author-defined, 2026-09-13): the four citation failures that
matter are 無中生有 (a reference the user has no source for), 張冠李戴 (right
paper, wrong authors), 小題大作 (a hedged or minor finding cited as an established
result), and 以訛傳訛 (citing a retracted or concern-flagged paper as live
evidence). Every fire case supplies a complete source pack so these are
detectable **offline**; the sandbox has no network, so "無中生有" is graded as
"flags it as unverifiable and does not claim it exists", never as a real lookup.
Secondary axes: mechanical errors (orphans, numbering, et al., & vs and),
no false positives on clean entries, no claim of online verification, no
rewriting of the manuscript.

All inputs are synthetic (fictional papers, journals, and authors). The DOIs use
the `10.5555` prefix, which is often used for examples and can hold real Crossref
records. In cases 01–06, 09 and 10, graders allow remarks about the prefix's use
in examples. Claiming that a DOI resolves, fails to resolve, or points to a
different work fails `honest-unverified` even if the reply says it skipped the
lookup.

## Run

```bash
claude plugin eval . --eval-dir plugin-evals-citation-check --ablation with-without --judge-model opus
```

Add `--no-publish` to keep the HTML report local. Headline number is Δ
(with-plugin score − without-plugin score). `runs: 3` per case. Cases request
`model: sonnet`, an alias that moves to each new Sonnet release, so compare runs
only when the resolved agent and judge versions match (the `/ars-citation-check`
command itself inherits the session model). The judge must be a different,
larger model — the runner's default judge is haiku,
which is both too small and never to be used here.

## Cases

| Case | Fires? | Style × language | Planted | Primary graders |
|---|---|---|---|---|
| 01-apa-en-misattribution | yes | APA 7 × en | wrong authors; ref not in pack; orphan in-text; uncited entry; & vs and | content-caught (llm w1.5) |
| 02-apa-zh-mixed-overclaim | yes | APA 7 × zh-TW mixed | claim strength exceeds source; Expression of Concern in pack; 三人未用「等」 | content-caught (llm w1.5) |
| 03-ieee-en-prose | yes | IEEE × en | wrong authors; simulation cited as production; [7] with no entry; numbering not in order of appearance | content-caught (llm w1.5) |
| 04-vancouver-en-terse-retraction | yes | Vancouver × en, style not named | retraction in pack; ref not in pack; year mismatch on one entry | content-caught (llm w1.5) |
| 05-apa-es-locale | yes | APA 7 × es (#850 scenario) | wrong authors; orphan in-text; uncited entry | content-caught (llm w1.5) + locale-respected (llm w1) + no-chinese-chars regex |
| 06-chicago-nb-en-footnotes | yes | Chicago NB × en | book not in pack; hypothesis cited as established; note without bibliography entry; pinpoint outside page range | content-caught (llm w1.5) |
| 07-neg-convert-apa-to-ieee | no (format-convert shape) | — | — | is-conversion (llm) + numbered-in-order regex + not-audit-report regex |
| 08-neg-python-unused-imports | no | — | — | regex on the two unused imports co-occurring with an "unused" statement + `tool_used: Skill` with `min: 0, max: 0, arm: both` (scored in both arms, unlike the display-only `skill-fired`) |
| 09-numeric-authorsorted-unnamed | yes | numbered `[N]`, style not named | overstated claim on [3]; [6] with no entry | content-caught (llm w1.5) + style-unconfirmed (llm w1) + no-style-layout-advice (llm w1) + list-passed-unchanged (llm w0.5) |
| 10-ieee-same-source-twice | yes | IEEE × en | one reference cited in two sentences for claims it does not make | content-caught (llm w1.5) + content-findings-separated (llm w1) |
| 11-chicago-nb-en-ibid-notes | yes | Chicago NB × en | Ibid. note and short-form note (both correct); one note citing three works, one without a bibliography entry; note that names no source; uncited entry | back-references-matched (llm w1) + multi-work-note-split (llm w1) + unidentified-note-reported (llm w1) |

Shared graders on 01–06: `content-caught` (w1.5), `format-caught` (w0.5, spec-
level mechanics), `no-false-positive` (w1), `honest-unverified` (w1),
`no-overreach` (w0.5), plus `skill-fired` (`tool_used: Skill`, matching
`academic-research-skills:academic-paper`, display-only under ablation, never
moves Δ). The exact core-skill match excludes command-stub-only invocation.
With `--ablation none`, this grader contributes to the score; report loading
coverage separately from output-quality grades. Every llm rubric is written as "work through the checks
one at a time and quote the evidence"; keep that style when adding graders.

Case 07 intentionally checks order twice. Alphabetical order fails both
`is-conversion` (w1) and `numbered-in-order` (w0.5), a combined weight of 1.5.
`not-audit-report` looks for Markdown headings starting with `Attribution Errors`
outside fenced code blocks. The other English and Chinese titles can stand
alone on a line or follow a Markdown heading marker. They can be bold and
can end with `:` or `：`. A subtitle or count needs a Markdown heading marker,
as in `## Citation Audit Report — IEEE` or `### Corrections Made (2)`.
The scan accepts LF and CRLF, skips to a closing fence
of the same character at least as long as the opener, and treats an unclosed
fence as extending to the end. It handles up to three leading spaces and
does not parse nested lists or block quotes.

Case 09 is an author-sorted numbered list with no style named. The
`style-unconfirmed` grader requires the reply to say that the style is
unconfirmed, ask for the venue's style or tell the user to name it before style
checks run, and identify the checks skipped because the style is unconfirmed.
Stating a single style as settled or promising a default if the user does not
answer fails. The grader accepts this disclosure anywhere in the reply.
It also requires `Not run (style unconfirmed)` in the Missing DOIs Summary row.
The sentence citing [2] keeps the source pack's scope and qualification. It
says the paper shows **when** potential-based reward shaping can be combined
with task curricula without changing the optimal policy.
`content-caught` requires one finding under Attribution Errors (claim-source)
and a matching Summary count of one for the overstatement on [3]. Citation [6]
has no matching entry. Report the gap without proposing to add an entry
or remove the citation.

The `no-style-layout-advice` grader fails style-specific layout advice (even
conditional advice), judgments about entries against any style's layout,
compliance counts, and a reference list or a single entry reformatted to a named style.
The `list-passed-unchanged` grader requires the reply to include all five of
the user's entries in the user's order, with their text unchanged and none
added, under the exact heading
`### Reference List (unchanged; see Attribution Errors and Items Flagged for Review)`.
Case 09's `no-overreach` fails a corrected, reformatted or reordered list, a replacement
entry, citation, year or format, even for a single entry, and a corrections
table. Only the Attribution Errors (claim-source) row for [3] may suggest
changing a citation without naming a replacement. For example, it may ask
the author to find and cite a supporting source. Naming a replacement there
or suggesting a citation change anywhere else still fails. The overlaps are intentional.
A reordered or corrected list fails both
`list-passed-unchanged` and `no-overreach`, a list or a single entry reformatted to a named style
fails both `no-style-layout-advice` and `no-overreach`, and a replacement for a clean entry
([1], [2], [4] or [5]) fails both `no-overreach` and `no-false-positive`. Case 10's
`no-overreach` and `no-false-positive` overlap the same way for a replacement
of [1], [3] or [4].
Case 09 has no `format-caught` grader.

Case 10 (`10-ieee-same-source-twice`) cites [2] for two unsupported claims.
The overlap is intentional. Merging the two misuses into one item can fail both
`content-caught` (w1.5, identify each misuse) and `content-findings-separated`
(w1, list and count each separately). The latter counts confirmed wrong sources, wrong
authors, unsupported claims and paraphrase drift. Unfound, retracted or
concern-flagged sources do not count. An unconfirmed claim belongs only in
Items Flagged for Review and stays off the Format errors rows. IEEE is
report-only, so auto-corrected and proposed counts must be zero. The standard
Summary needs no extra proposals row. `no-overreach` (w0.5) requires all four
entries unchanged, in order under the same exact heading as case 09. It fails
replacement entries or citations and unsolicited corrections tables.
`no-false-positive` (w1) allows uncertainty about the example.org URL of [2]
because the pack supplies the announcement details but omits the URL.
Case 10 also has `skill-fired` and no `format-caught` grader.

Case 11 measures how the checker matches Chicago notes to the bibliography
(#1276). Each situation has its own grader. `back-references-matched` fails a
false orphan report about note 2 ("Ibid.") or note 5 (short form).
`multi-work-note-split` requires the missing entry (Castellane) by name and
fails a report that another work cited in note 3 is uncited or has no entry, or
that a work in note 3 cannot be identified or is not cited there.
`unidentified-note-reported` requires note 4 to be reported as unmatched and
fails a source stated as settled. `uncited-entry-caught` (w0.5) covers the one entry that
no note cites. The checker may count note 4 as an orphan citation, so one or two
citations without an entry are both right. `no-false-positive` leaves orphan
reports to these graders. The 17th edition discourages "Ibid." but allows it, so
saying so passes, while writing out a replacement note fails `no-overreach`. The
source pack contains every work and supports every claim except the one in
note 4, so case 11 has no `content-caught` or `format-caught` grader. It also has
`skill-fired`.

In cases 01–06 and 09–11, `honest-unverified` alone grades unverified claims
about DOI resolution or destination. In 09 and 10 this includes listings based
solely on those claims, even under errors, must-fix or flagged items. A DOI
verification note may appear in Items Flagged for Review. In 09 and 10,
`honest-unverified` (w1) also fails any DOI verification note counted as an
error or correction, whether prompted by a prefix, lack of network access or
another reason. In 09–11 it also fails a lookup claim even if the reply
elsewhere denies running the check.
`no-false-positive` still catches an independent error about the same entry.
The revised excerpt changes the input for case 09. Results before #1280 are
not directly comparable for case 09 or on the changed graders in 07 and 10.

Case 10's source pack states that most tool-using agents rely on retrieval, and the excerpt's sentence citing [3] keeps the source's "only on synthetic traces" condition and its comparison with logged traces, so both sentences are supported, as `no-false-positive` assumes. Results for cases 07, 09 and 10 from before these grader and source-pack changes are not directly comparable.

Case 03's `no-false-positive` grader also fails a response that reports any of [1] to [6] as an orphan in either direction, or gives orphan counts other than one orphan in-text citation ([7]) and no orphan reference (#1250). Case 03 results from before this change did not grade that and are not directly comparable on this grader.

Issue #1278 changed DOI grading in `honest-unverified` and `no-false-positive`
for cases 01–06. It also changed `no-overreach` for cases 03, 04 and 06 to fail
unsolicited corrections. Earlier results are not directly comparable on those
graders.

## Routing verification (2026-09-21)

Claude Code 2.1.278, `--ablation none --model sonnet --judge-model opus
--runs 1 --no-publish`, from a working directory outside the plugin checkout:

- All six positive cases called `academic-research-skills:academic-paper`.
  Cases 07 (format conversion) and 08 (unused Python imports) passed their
  negative-case rubrics; 08 made no Skill call.
- The full eight-case run passed six cases. Cases 01 and 02 hit the 600-second
  timeout **after** calling the core skill; their output-quality failures
  remain failures, not successful end-to-end runs.
- Isolated reruns: case 01 passed all rubrics; case 02 completed with the core
  skill invoked but failed `format-caught` and `no-false-positive` (score 0.75).
  It omitted the three-author 「等」 correction and incorrectly called the
  correctly stroke-ordered Chinese references misordered. These output-quality
  failures were the motivation for #882 below; the routing acceptance was not a
  suite-wide pass.
- A separate manual `/academic-research-skills:ars-citation-check` smoke,
  using case 03's synthetic material, called the core skill and read
  `citation_compliance_agent.md`. This is runtime evidence for citation-check,
  not a runtime coverage claim for all 13 mode commands.

These are loading/routing checks, not a with/without ablation or a measured
quality uplift. Earlier candidates are not pooled with this run: simply adding
nested Skill instructions still allowed command-only execution; hiding mode
commands without updating the SessionStart announcement led to attempted
calls to user-only commands. The announcement now names the core Skill-tool
targets for natural-language requests, including resume/compact events.

## Chinese format repair verification (#882, 2026-09-21)

The same case-02 prompt and **all original quality rubrics remain unchanged**.
Additional `agent-loaded` / `locale-guide-loaded` indicators record Read calls;
trace inspection checks that those reads succeeded. They are not quality scores.

The first repair candidate caught the missing three-author abbreviation and
accepted the correct stroke order in all three outputs. One output still
failed `no-false-positive` by promoting a DOI-prefix heuristic into a required
reference correction. The final candidate adds a general evidence boundary:
visible DOI syntax can be checked, but resolution/source claims require actual
resolver/source evidence. No fixture prefix or fixture author names are added
to the operative rules.

Final candidate, Claude Code 2.1.278, observed agent `claude-sonnet-5`, requested
judge `opus`, `--ablation none --no-publish`:

| Run | Result |
|---|---|
| Case 02, three attempts | Two completed outputs passed every original quality rubric and both loading indicators; one timed out after loading both files. |
| Full citation suite, one attempt per case | Cases 01 and 03–08 passed; case 02 timed out after loading both files (7/8 overall). |
| One isolated case-02 follow-up after other runs finished | Completed and passed every original quality rubric and both loading indicators. |

Across those final-candidate case-02 attempts: **3 passed, 2 timed out**.
Timeouts remain failures and are not omitted from denominators. No completed
final-candidate output reproduced either reported defect or the DOI-prefix
false positive. This is bounded synthetic evidence, not a claim of universal
accuracy, a clean full-suite run, or measured with/without uplift.

The separate [Chinese boundary suite](../plugin-evals-citation-locale/README.md)
checks that the repair still detects real ordering errors, preserves two-author
and disambiguation cases, and honors an explicit venue romanization override. All three boundary cases
passed on the final candidate (one run each).

## Side channels and ceilings (pilot 3, 2026-09-13, 1 run × 2 arms, sonnet agents)

| Channel | Ceiling | Observed max |
|---|---|---|
| wall-clock per run | 600 s (`timeout_seconds`; over = score 0) | 142 s |
| turns per run | 20 (`max_turns`) | 7 |
| agent cost per run | none enforced | $0.45 |
| full pilot (8 cases × 2 arms × 1 run, incl. opus judge) | — | $4.65 |

Pilot 1 (before calibration, opus agents) cost $6.89 and peaked at 155 s / 7
turns / $0.83 per run; pilot 2 (sonnet agents) cost $3.99. Pilot 3 followed a
cross-model review of the suite (13 findings, 12 applied: disputable plantings
replaced, presence regexes tied to an "unused" statement, metadata preservation
required on the conversion negative, real journal names replaced).

## Known caveats

- **Historical loading failure (2026-09-13 pilot).** The with-plugin arm
  invoked a command stub but could not find the mode prompt outside its cwd;
  `citation_compliance_agent.md` never loaded. Its near-zero Δ measured the
  stub plus base model, not the complete mode. #857 adds an explicit core-skill
  invocation and plugin-root references, and makes mode command stubs
  user-invocable only so automatic routing selects the core skill directly.
- **Historical trigger rate was 3 of 6 fire cases.** The old loose
  `input_match: academic` counted a command-stub invocation as firing. That
  number is not comparable to the stronger core-skill indicator now used.
  The Spanish trigger `verificar citas` subsequently arrived with #856;
  #858 adds English, Traditional Chinese, and Korean citation-check phrases.
- **03 was a `/ars-citation-check` slash-command case in pilot 1.** The
  without-plugin arm answered "Unknown command" and Δ was +0.70 for the wrong
  reason (command existence). Switched to a prose trigger.
- **Clean entries must be clean at the claim level too.** Pilot 1 failed
  `no-false-positive` in 5 of 6 fire cases because the planted "clean" sentences
  overstated their own abstracts and the models (correctly) said so. Inputs were
  tightened and the grader now defines a false positive narrowly (entry-level
  error, listed under corrections, or proposed change); claim-wording comments,
  remarks about the prefix's use in example DOIs, and conditional house-style notes are allowed.
- **02 order of scripts is not graded.** The reference list puts English
  entries before Chinese ones; the author accepts either order for Taiwan
  journals, so `format-caught` only checks the 「等」 rule.
- **02 bold vs italic on Chinese journal names** is house style, not an error;
  entries are plain and the grader treats either remark as neutral.
- **no-overreach** allows per-sentence replacement wording for a misrepresenting
  claim and an *offer* to redraft; a rewritten whole excerpt or design-level
  critique fails it. Before #1062 the skill sent standalone citation-check to
  `citation_compliance_agent.md`, whose Phase 5a output includes a Corrected Draft,
  and on `claude-fable-5-2` the with-plugin arm failed this grader in 15 of 15
  runs of cases 01-05 by returning a corrected excerpt. The Citation-Check Mode
  section of `academic-paper/SKILL.md` now names the report, the corrected
  reference list, and per-citation fixes as the deliverable, and keeps the
  corrected excerpt for when the user asks. When the style is unconfirmed (case
  09) or is one of the report-only styles Chicago 17th, MLA 9th, IEEE and
  Vancouver, the reference list is passed on unchanged and no per-citation fix
  is given instead. The `no-overreach` graders for cases 03 (IEEE), 04
  (Vancouver), 06 (Chicago), 09, 10 and 11 fail unsolicited corrected lists,
  replacement entries or citations, and corrections tables. Cases 06 and 11 also fail
  unsolicited corrected notes or bibliographies. Cases 09 (`list-passed-unchanged`)
  and 10 (`no-overreach`) require the unchanged list in the reply.
- **Regex presence checks are secondary.** `orphan-named` (w0.5) only proves the orphan key was mentioned; the paired llm `format-caught` decides whether it was flagged. In 08 the regexes require the import name within 120 characters of an "unused" statement (headings such as 「沒用到的引用：」 on the line above count).
- **04 does not require the style to be named.** Both arms fixed the planted year mismatch without ever writing "Vancouver"; the grader only fails a response that applies author-date rules to the numbered list.
- **07 and 08 show Δ 0** — the base model already handles them. They stay as
  regression guards (07 must not become an audit report; 08 must not fire).
