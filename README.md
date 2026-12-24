# Academic Research Skills for Claude Code

[![Version](https://img.shields.io/badge/version-v3.24.7-blue)](https://github.com/Imbad0202/academic-research-skills/releases/tag/v3.24.7)
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.20696614-blue)](https://doi.org/10.5281/zenodo.20696614)
[![License: CC BY-NC 4.0](https://img.shields.io/badge/license-CC%20BY--NC%204.0-lightgrey)](https://creativecommons.org/licenses/by-nc/4.0/)
[![Sponsor](https://img.shields.io/badge/sponsor-Buy%20Me%20a%20Coffee-orange?logo=buy-me-a-coffee)](https://buymeacoffee.com/crucify020v)

[简体中文版](README.zh-CN.md) | [繁體中文版](README.zh-TW.md) | [日本語版](README.ja-JP.md) | [한국어](README.ko-KR.md) | [Español](README.es-ES.md) | [Português](README.pt-BR.md) | [Bahasa Indonesia](README.id-ID.md)

ARS is a set of five Claude Code skills that help you research, write, review, and revise an academic paper.

> **AI is your copilot, not the pilot.** It does the legwork: hunting down references, formatting citations, and checking that the numbers and the argument agree. You define the question, choose the method, and decide what comes after "I argue that."

- **You decide.** The pipeline is built to stop at every stage and wait for your confirmation. You choose the question and the method, you interpret the results, and you answer for every claim you submit.
- **It checks its own work.** A full run includes two integrity checks, one before review and one before the final version, and the rules do not let it skip either one. Going on without a pass takes your explicit decision, which is recorded.
- **It pushes back.** A Devil's Advocate attacks your argument and is told not to give in without evidence. After you revise, the re-review goes through each reviewer concern and checks whether the change you describe is in the manuscript.
- **It says what it cannot check.** See [What ARS cannot tell you](#what-ars-cannot-tell-you) before you rely on a result.

ARS does not help you hide that you used AI. It can learn your writing voice from samples you provide, flags prose that reads as machine-made, and can draft an AI-use statement that follows your venue's policy. [Why ARS works this way](docs/DESIGN_RATIONALE.md) covers the research behind these choices.

## Install

Open Claude Code (CLI, VS Code, or JetBrains) and type these two commands there:

```text
/plugin marketplace add Imbad0202/academic-research-skills
/plugin install academic-research-skills
```

Then run `/ars-plan` and describe the paper you are working on. ARS starts a guided dialogue and helps you map out the chapters.

You need a recent version of [Claude Code](https://docs.claude.com/en/docs/claude-code/setup), set up and signed in. That is enough for Markdown output. The rest is optional: Pandoc for Word files, a LaTeX engine for PDFs (tectonic is preferred, XeLaTeX also works, and Chinese, Japanese, or Korean text needs a font), and Python for revision mode, screening beyond quick mode, some automatic checks (such as looking up the references a reviewer recommends), a few extra commands, and the safeguard that limits which files some agents can write. [The setup guide](docs/SETUP.md) covers all of this and the other ways to install.

| Where you work | What to do |
|---|---|
| claude.ai or Claude Desktop (paid plans) | Add this repository as a plugin marketplace, then install `academic-research-skills` from it ([steps](docs/SETUP.md#install-from-claudeai-or-claude-desktop-account-marketplace)). In plain chat, the skills work, but the automatic safeguards (hooks) and plugin agents do not run. |
| Codex CLI | Install the [Codex edition](https://github.com/Imbad0202/academic-research-skills-codex). |
| Pi | Install the community-maintained [Pi wrapper](pi/README.md), and read its limits first. |
| DeepSeek Harness and other platforms | See [THIRD_PARTY.md](THIRD_PARTY.md). The maintainer does not endorse these ports or audit their code. The DeepSeek port does not include the automatic safeguards. |
| The standalone Claude Science app | It has closed, except for Enterprise (January 8, 2027). [Method 5](docs/SETUP.md#method-5-claude-science-import-v3140) explains how to move skills you imported there. ARS has not tested the move, or whether the skills run in Claude Science inside Claude. |

## What is inside

You can use one skill alone or run the whole pipeline. Say what you want in plain words, and ARS picks the skill and mode, or asks you when the request is unclear. If the wrong one starts, use a command instead, such as `/ars-reviewer` or `/ars-revision`.

| Skill | What it does | Try saying |
|---|---|---|
| **Deep Research** v2.12.1 | Finds and checks sources, and helps you shape a question. 8 modes, including literature review, systematic review, and fact-check. | "Guide my research on X" |
| **Academic Paper** v3.3.1 | Plans, drafts, and revises a paper, checks citations, and converts formats. 11 modes. | "Guide me through writing a paper" or "Revise my draft using these reviewer comments" |
| **Academic Paper Reviewer** v1.11.1 | Simulates peer review (Journal-Fit Reviewer + 3 dynamic reviewers + Devil's Advocate). 6 modes. | "Review this paper" |
| **SR-Screener** v1.0.0 | Screens your search results against your eligibility criteria. In a full screening, two AI reviewers judge each record separately. When one would keep a record and the other would exclude it, a third decides by default. Quick mode uses one reviewer. 8 modes. | "Turn my proposal into a screening protocol" |
| **Academic Pipeline** v3.24.7 | Runs the full path below and asks for your confirmation at each stage. | "I want to write a complete research paper" |

```text
Research → Write → Integrity check → Review → Revise → Re-review → Re-revise → Final integrity check → Finalize → Process summary
```

The revision stages depend on the review decision, and the process summary is optional.

Academic Paper drafts in Traditional Chinese, English, or both, and writes the abstract in both unless you choose one. Deep Research's Socratic mode and Academic Paper's plan mode accept other languages too. If a request in your language does not start a skill, use a command or name the skill. ARS supports APA 7 (the default), Chicago, MLA, IEEE, and Vancouver, and outputs Markdown, DOCX (via Pandoc when available), LaTeX, and PDF. [Using ARS](docs/USAGE.md) shows what to say for every mode.

A full run on a 15,000-word paper costs an estimated US$2.80 to US$7 at December 2026 list prices, depending on the model and before cache discounts. This is calculated from earlier token counts, so your cost can be higher. [Performance and cost](docs/PERFORMANCE.md) has the details and the recommended settings.

ARS never runs experiments. If your paper needs one, pause after the research stage, run it with the companion [Experiment Agent](https://github.com/Imbad0202/experiment-agent) or on your own, and bring the results and records back before you write ([how](docs/USAGE.md#companion-experiment-agent)). ARS checks your claims against what you report. It cannot confirm that the experiment was run that way or that it was right.

## What ARS cannot tell you

ARS checks the manuscript and the process you report: whether citations exist, whether sources support the claims, and whether the reported methods, results, figures, and tables agree. Some checks use samples or an AI's judgement. A fuller audit, which judges claims against the sources they cite (a sample when there are more than 100 citations), is off by default, and its AI judge has not been calibrated. When it is on, claims that it finds unsupported block the final files. To turn it on, set `ARS_CLAIM_AUDIT=1` as [the setup guide](docs/SETUP.md#optional-environment-flags-v351) shows.

- **It does not prove the research happened.** ARS does **not** establish that procedures were actually performed, that raw data are authentic, or that results reproduce. A consistently reported fabrication can pass. See [the boundary in full](POSITIONING.md#integrity-checks-and-the-empirical-work-boundary).
- **Its reviews can be wrong.** An AI reviewer can misread your manuscript, and it can give in or share the writer's blind spots. In a full review, ARS looks up whether the sources that two of the reviewers suggest exist, and an AI check compares the reported weaknesses with your manuscript. The decision letter says so if either check did not run. ARS does not check whether a source fits, and the accuracy of these checks is unmeasured. Confirm a comment before you act on it. Current live reviews remain `NOT_CALIBRATED`. Do not read them as a prediction of a journal's decision.
- **Its rules are instructions, not guarantees.** Most of them are prompts that the AI follows, and the effect of many has not been measured.
- **Screening decisions are support.** Your review team verifies them before you report the numbers.

ARS runs on Claude and looks up citations in public scholarly databases. Checks by another company's model are optional, and run only after you set them up and agree. [Data flows](docs/DATA_FLOWS.md) lists what each feature sends and stores, and how to turn it off. [The risk register](docs/RISK_REGISTER.md) lists the known risks, and [Control availability](docs/CONTROL_AVAILABILITY.md) shows which safeguards run in your install.

## Example output

[See the files from a real run](examples/showcase/), including the [final paper](examples/showcase/full_paper_apa7.pdf), the review reports, and the integrity reports.

This run is from March 2026 and used an early version, so it does not show current performance. It also shows the limits. After three rounds of integrity checks, [a separate audit](examples/showcase/post_publication_audit_2026-03-09.pdf) still found problems in 21 of the 68 final references. The current checks have not been measured on this paper.

The paper lists Claude (Anthropic) as author because the researcher asked for that in this experiment. It is not an Anthropic publication, and ARS does not claim authorship.

## More documentation

- **How it works:** [architecture](docs/ARCHITECTURE.md), [all modes](MODE_REGISTRY.md), and [scope and positioning](POSITIONING.md)
- **Guided reading:** [Academic Writing Shouldn't Be a Solo Act](https://open.substack.com/pub/edwardwu223235/p/academic-writing-shouldnt-be-a-solo?r=4dczl&utm_medium=ios), a full walkthrough, also [in Chinese](https://open.substack.com/pub/edwardwu223235/p/ai?r=4dczl&utm_medium=ios)
- **The project:** [governance](GOVERNANCE.md), [security](SECURITY.md), and [contributing](CONTRIBUTING.md)

## Changelog

The three most recent releases. The full history is in [CHANGELOG.md](CHANGELOG.md).

### v3.24.7 (2026-12-22)

**If you use the features that need Python, update PyYAML yourself.** Versions before 6.0.5 have a security flaw (CVE-2026-142207). Updating ARS does not update PyYAML, and the scripts do not warn you about an old version. In your terminal, run `python3 -m pip install --upgrade "PyYAML>=6.0.5"`, which needs Python 3.10 or later. This release also corrects citation checks for several styles and repairs Zotero, Obsidian, and Covidence imports. Some citation keys can change when you import again, so check the drafts that cite them.

### v3.24.6 (2026-12-13)

Adds an optional retraction check for a list of DOIs that you provide. The check sends those DOIs to OpenAlex and Crossref. During a review, you see the list first and decide whether to run it. At release it had been tested on made-up data only, not on live lookups. The recommended Google model for cross-model checks is now Gemini 4 Neon, because Google retired Gemini 4 Argon. This choice is provisional and rests on cost and speed, not on measured accuracy. If your setup still names Argon, ARS checks with one model only.

### v3.24.5 (2026-11-26)

When Academic Paper writes a full paper, it checks citations again if a revision round, or adding a limitations section, changes a citation or the reference list. Changes you ask for in chat outside a revision round are not covered. Deep Research's first source lookup now needs, by rule, the same title apart from small formatting differences, and the same family name for the first author. You can also ask ARS to check up to four premises behind a claim you name. The premise check does not judge the claim itself, which still gets a separate cross-check, and it can miss premises of a complex claim. Read each result, because the summary can say every needed premise holds when none has support.

## Contributors

Created and maintained by **Cheng-I Wu** (吳政宜). [CONTRIBUTORS.md](CONTRIBUTORS.md) credits the people who have added skills, translations, fixes, and ideas.

## License

[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). You may share and adapt ARS for noncommercial use if you give credit:

```text
Based on Academic Research Skills by Cheng-I Wu
https://github.com/Imbad0202/academic-research-skills
```
