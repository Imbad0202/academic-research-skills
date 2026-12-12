# Claude Code를 위한 Academic Research Skills

[![Version](https://img.shields.io/badge/version-v3.24.6-blue)](https://github.com/Imbad0202/academic-research-skills/releases/tag/v3.24.6)
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.20696614-blue)](https://doi.org/10.5281/zenodo.20696614)
[![License: CC BY-NC 4.0](https://img.shields.io/badge/license-CC%20BY--NC%204.0-lightgrey)](https://creativecommons.org/licenses/by-nc/4.0/)
[![Sponsor](https://img.shields.io/badge/sponsor-Buy%20Me%20a%20Coffee-orange?logo=buy-me-a-coffee)](https://buymeacoffee.com/crucify020v)

[English](README.md) | [简体中文版](README.zh-CN.md) | [繁體中文版](README.zh-TW.md) | [日本語版](README.ja-JP.md) | [Español](README.es-ES.md) | [Português](README.pt-BR.md)

학술 연구를 위한 Claude Code 통합 스킬 모음으로, 연구 설계부터 논문 작성·검토·출판 준비까지의 전체 워크플로를 지원합니다.

**30초 만에 설치**(Claude Code CLI / VS Code / JetBrains, v3.7.0+):

```text
/plugin marketplace add Imbad0202/academic-research-skills
/plugin install academic-research-skills
```

그런 다음 `/ars-plan`을 실행해 소크라테스식 대화로 논문 구조를 짜보거나, 사전 요건과 전통적인 심볼릭 링크 방식을 보려면 [빠른 설치](#빠른-설치)로 이동하세요.

> **AI는 부조종사이지 조종사가 아닙니다.** 이 도구는 글의 초안을 쓸 수 있고, full 모드에서는 논문 전체의 초안도 씁니다. 하지만 결정은 사용자가 내리며, 파이프라인은 모든 단계에서 사용자의 확인을 기다립니다. 참고문헌 탐색, 인용 형식 정리, 데이터 검증, 논리적 일관성 점검과 같은 반복적이고 소모적인 작업을 지원하여, 실제로 사람의 판단이 필요한 부분(질문 정의, 방법 선택, 데이터가 의미하는 바의 해석, 그리고 "나는 ~라고 주장한다" 다음에 무엇을 쓸지 정하는 일)에 집중할 수 있게 합니다. 저자는 사용자이며, 제출하는 모든 주장에 대한 책임도 사용자에게 있습니다.
>
> 휴머나이저(humanizer)와 달리, 이 도구는 AI를 사용했다는 사실을 숨기도록 돕지 않습니다. 더 잘 쓰도록 돕습니다. Style Calibration은 과거 작업에서 사용자의 문체를 학습합니다. Writing Quality Check는 기계가 생성한 듯한 느낌을 주는 패턴을 잡아냅니다. 목표는 품질이지 부정행위가 아닙니다.

### 왜 완전 자동화가 아니라 인간 참여형(human-in-the-loop)인가?

Lu et al. (2026, *Nature* 651:914-919)은 **The AI Scientist**를 만들었습니다 — 최상위 ML 학회의 블라인드 동료 심사를 통과해 논문을 게재한 최초의 완전 자율 AI 연구 시스템입니다(ICLR 2025 workshop, 점수 6.33/10 vs workshop 평균 4.87). 이들의 Limitations 절은 완전 자율 AI 연구 파이프라인이 물려받는 실패 양상을 열거합니다: 구현 버그, 환각된 결과, 지름길 의존, 버그를 통찰로 재포장, 방법론 날조, 프레임 고착, 인용 환각.

ARS는 **AI의 지원을 받는 인간 연구자가 인간이나 AI가 단독으로 연구할 때보다 이러한 실패 양상을 더 효과적으로 줄일 수 있다**는 전제에서 설계되었습니다. Stage 2.5와 Stage 4.5 무결성 게이트는 7개 모드의 차단형 체크리스트를 실행합니다. 자세한 내용은 [`academic-pipeline/references/ai_research_failure_modes.md`](academic-pipeline/references/ai_research_failure_modes.md)를 참조하세요. 또한 리뷰어는 사용자가 제공한 골드셋에 대해 자신의 FNR/FPR을 측정하는 옵트인 calibration 모드를 제공합니다.

[**Zhao et al.**](https://arxiv.org/abs/2605.07723) (2026-05)은 arXiv, bioRxiv, SSRN, PMC의 250만 편 논문에 걸친 1억 1,100만 건의 참고문헌을 대규모로 점검했습니다. 이들의 보수적 추정치는 2025년 한 해에만 146,932건의 환각된 인용이며, 2024년 중반에 변곡점이 관찰되었습니다. bioRxiv-to-PMC 쌍에 대해서는 85.3%의 preprint-to-published 지속성을 보고합니다. 이 논문은 "인용된 참고문헌이 실제로는 뒷받침하지 않는 주장을 지지하기 위해 배치된 진짜 인용"을 미해결 과제로 기술합니다. ARS v3.7.1은 출처 provenance를 위한 trust-chain frontmatter를 추가했고, v3.7.3은 향후 주장 수준 감사를 위한 locator 인프라(3계층 인용 앵커)를 추가하고 인용 시점에 참고용 위험 신호를 표시합니다(ARS는 이 주장-충실성 격차를 내부적으로 "L3"로 라벨링합니다. 이는 ARS 용어이며 논문의 용어가 아닙니다). v3.7.x는 Zhao et al.의 코퍼스 규모 발견에 동기를 두며, ARS 자체에 대한 코퍼스 규모 평가는 향후 과제로 남아 있습니다.

v3.8은 L3 격차의 나머지 절반을 메웁니다. v3.7.3은 모든 인용이 locator 앵커를 갖도록 했고, v3.8은 각 앵커에 대해 인용된 출처를 가져와 주장이 실제로 뒷받침되는지 판단하는 옵트인 감사 패스(`ARS_CLAIM_AUDIT=1`)를 추가합니다. 다섯 개의 새로운 HIGH-WARN 클래스(claim-not-supported, negative-constraint-violation, fabricated-reference, anchorless, constraint-violation-uncited)의 출력을 formatter terminal hard gate가 거부합니다. 캘리브레이션 러너는 25개 항목의 합성 골드셋과 FNR<0.15 + FPR<0.10 합격 임계값과 함께 제공됩니다. 함께 제공되는 테스트는 골드 레이블을 그대로 돌려주는 스텁 심판으로 러너를 실행하므로, 검증 대상은 도구 자체이지 실제 심판이 아닙니다. 실제 심판의 캘리브레이션 결과는 아직 기록되지 않았으며, 단계적 활성화 계획은 v3.8 명세 §5에 따라 그 결과를 기다립니다.

v3.3은 [**PaperOrchestra**](https://arxiv.org/abs/2604.05018) (Song, Song, Pfister & Yoon, 2026, Google)에서 영감을 받았습니다: Semantic Scholar API 검증, anti-leakage 프로토콜, VLM 그림 검증, 수정 궤적 추적. 현재 ARS는 수치 델타 대신 기준별 증거 기반 서술형 회귀 점검을 수행하며, typed trajectory carrier는 아직 구현되지 않았습니다.

---

## 아키텍처 & 파이프라인

**👉 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)** — 전체 파이프라인 개요: 흐름도, 단계별 매트릭스, 데이터 접근 흐름, 스킬 의존성 그래프, 품질 게이트, 모드 목록.

아키텍처 문서는 기존의 상세한 파이프라인 설명을 대체합니다. *어떤 단계에서 무엇이 실행되는지*에 관한 모든 내용이 이제 한 곳에 있습니다.

## 빠른 설치

**사전 요건**

- [Claude Code](https://docs.claude.com/en/docs/claude-code/setup) (최신 버전. 플러그인 패키징은 최근 버전을 요구합니다)
- `ANTHROPIC_API_KEY`를 export하거나, 첫 `claude` 실행 시 설정
- *선택:* DOCX용 Pandoc, APA 7.0 PDF용 tectonic (Markdown 출력은 둘 다 없어도 동작). 중국어·일본어·한국어 문자가 포함된 논문을 PDF로 출력하려면 [CJK 글꼴](docs/SETUP.md)도 필요합니다.
- *선택(실제 Python):* write-scope guard와 몇몇 옵트인 명령에만 필요합니다. 핵심 스킬은 프롬프트 기반입니다. Windows의 Git Bash와 Microsoft Store Python 자리표시자에 관한 설명을 포함한 자세한 내용은 [docs/SETUP.md § Python (optional)](docs/SETUP.md#python-optional)(영어)을 참조하세요.

**플러그인 설치(v3.7.0+, 권장):**

```text
/plugin marketplace add Imbad0202/academic-research-skills
/plugin install academic-research-skills
```

**동작 확인:** `/ars-plan`을 실행하고 작업 중인 논문을 설명하세요 — ARS가 소크라테스식 대화를 시작해 논문의 장 구조를 함께 그려 줍니다. 단발성 테스트를 원하면 `/ars-lit-review "your topic"`을 시도하세요.

**👉 [docs/SETUP.md](docs/SETUP.md)** — 전체 가이드: Claude Code 설치, API 키 설정, DOCX/PDF용 선택적 Pandoc/tectonic, 교차 모델 검증(`ARS_CROSS_MODEL`), 여섯 가지 설치 방법(Plugin, project skills, global skills, claude.ai Project, repo-cloned, Claude Science 가져오기).

> **사용 중인 설치 채널에서 어떤 제어 메커니즘이 실제로 작동하나요?** 가용성은 설치 채널에 따라 다릅니다. 채널별 대조표를 참조하세요: [docs/CONTROL_AVAILABILITY.md](docs/CONTROL_AVAILABILITY.md)(영어).

**👉 [docs/DATA_FLOWS.md](docs/DATA_FLOWS.md)** — 어떤 데이터가 기기 밖으로 나가는지(서지 resolver, 명시적 동의가 필요한 선택적 교차 모델 호출, 업데이트 확인), 로컬 캐시에 무엇이 얼마나 저장되는지, 각 경로를 끄는 방법. (영어)

**Claude Science를 사용하시나요?** 다섯 개의 스킬을 바로 가져올 수 있습니다: **Skills → Import from GitHub**에서 `https://github.com/Imbad0202/academic-research-skills`를 붙여넣고 **Preview** → **Import**(이 저장소 v3.14.0+ 필요 — 가져오기 도구는 marketplace manifest에 명시된 스킬 경로를 읽습니다). 가져오기는 특정 시점의 스냅샷입니다: ARS 업데이트 후에는 다시 가져오세요. 가져온 스킬은 ARS 방법론(연구/작성/리뷰 프로토콜)을 담습니다. Claude Code 전용 메커니즘 — slash commands, hooks, 서브에이전트 오케스트레이션 — 은 이전되지 않습니다. 자세한 내용은 [docs/SETUP.md](docs/SETUP.md) Method 5를 참조하세요.

**Pi를 사용하시나요?** `pi install git:github.com/Imbad0202/academic-research-skills`로 저장소 내 커뮤니티 유지보수 wrapper를 설치할 수 있습니다. 원본 ARS 콘텐츠를 기준으로 유지하며 Pi 전용 오케스트레이션 및 hook 제한을 문서화합니다. 자세한 내용은 [`pi/README.md`](pi/README.md)를 참조하세요.

**Codex CLI를 사용하시나요?** 대신 자매 배포판을 설치하세요: [`Imbad0202/academic-research-skills-codex`](https://github.com/Imbad0202/academic-research-skills-codex) — 동일한 워크플로 콘텐츠를, `ars-*` 별칭을 갖는 단일 `$academic-research-suite` 스킬로 Codex 네이티브 패키징한 것입니다.

## 성능 & 비용

**👉 [docs/PERFORMANCE.md](docs/PERFORMANCE.md)** — 모드별 토큰 예산, 전체 파이프라인 추정치(15,000 단어 논문 기준, 2026-09 정가로 약 US$3–7, 캐시 할인 전), 권장 Claude Code 설정(Auto 모드. Agent Team 선택).

## 가이드 & 글

- [Academic Writing Shouldn't Be a Solo Act](https://open.substack.com/pub/edwardwu223235/p/academic-writing-shouldnt-be-a-solo?r=4dczl&utm_medium=ios) — 전체 파이프라인 워크스루(영어)
- [學術寫作不該是一個人的事：一套開源 AI 協作工具如何改變研究者的工作流](https://open.substack.com/pub/edwardwu223235/p/ai?r=4dczl&utm_medium=ios) — 完整使用指南（繁體中文）

---

## 한눈에 보는 기능

- **Deep Research** — 소크라테스식 가이드 모드, PRISMA 체계적 문헌고찰, 의도 감지, 대화 건강도 모니터링, 선택적 교차 모델 DA, Semantic Scholar API 검증을 갖춘 13개 에이전트 연구팀.
- **Academic Paper** — Style Calibration, Writing Quality Check, LaTeX 하드닝, 시각화, 수정 코칭, 인용 변환, anti-leakage 프로토콜, VLM 그림 검증을 갖춘 12개 에이전트 논문 작성.
- **Academic Paper Reviewer** — 기준별 증거에 연결된 서술형 판단(Journal-Fit Reviewer + 동적 리뷰어 3명 + Devil's Advocate), 양보 임계값 프로토콜, 공격 강도 보존, 선택적 교차 모델 DA 비평 / 캘리브레이션, R&R 추적 매트릭스, 읽기 전용 제약을 갖춘 7개 에이전트 다관점 동료 심사. 현재 live review는 항상 `NOT_CALIBRATED`이며, full calibration은 제한된 candidate profile만 만들고 live review 적용은 아직 연결되지 않았습니다.
- **Academic Pipeline** — 적응형 체크포인트, 주장 검증, Material Passport, 선택적 `repro_lock`, 선택적 교차 모델 무결성 검증, 대화 중 강화, 기준별 서술형 회귀 점검을 갖춘 10단계 파이프라인 오케스트레이터(typed trajectory carrier는 아직 미구현).
- **SR-Screener** — 체계적·범위·신속 문헌고찰을 위한, 사용자가 확정한 프로토콜 기반 문헌 선별: 눈가림된 AI 심사자 2명과 제3 심사자의 조정, 순서가 정해진 제외 코드, 기본값 판정 없음, 재개 가능한 배치 실행, QC(시드 연구, 근접 제외 재검토, kappa와 PABAK), PRISMA 2020 수치, EndNote/Zotero용 RIS 그룹, `academic-paper`로 넘기는 `literature_corpus[]`. AI 판정은 의사결정 보조이며 최종 확인은 연구팀이 합니다.
- **Data Access Level Metadata** (v3.3.2+) — 모든 스킬이 `data_access_level`(`raw` / `redacted` / `verified_only`)을 선언하며, `scripts/check_data_access_level.py`로 강제됩니다. Anthropic의 automated-w2s-researcher (2026)에서 패턴을 차용했습니다. 자세한 내용은 [`shared/ground_truth_isolation_pattern.md`](shared/ground_truth_isolation_pattern.md)를 참조하세요.
- **Task Type Annotation** (v3.3.2+) — 모든 스킬이 `task_type`(`open-ended` 또는 `outcome-gradable`)을 선언합니다. 현재 모든 ARS 스킬은 `open-ended`입니다.
- **Benchmark Report Schema** (v3.3.5+) — 정직한 벤치마크 비교를 위한 JSON Schema와 린트입니다. 자세한 내용은 [`shared/benchmark_report_pattern.md`](shared/benchmark_report_pattern.md)를 참조하세요.
- **Artifact Reproducibility Lockfile** (v3.3.5+) — Material Passport의 선택적 `repro_lock` 하위 블록. **재현 보장이 아니라 구성 문서화입니다** — LLM 출력은 바이트 단위로 재현 가능하지 않습니다. 자세한 내용은 [`shared/artifact_reproducibility_pattern.md`](shared/artifact_reproducibility_pattern.md)를 참조하세요.
- **Experiment Provenance Intake** (#260) — Material Passport의 선택적 `experiment_provenance[]`는 연구자가 **외부에서** 실행한 실험을 기록하며(ARS는 절대 실험을 실행하지 않습니다), 원고의 주장은 `claim_intent_manifest.planned_experiment_ids[]`를 통해 이에 연결됩니다. 무결성 게이트(Stage 2.5/4.5)는 실험 기반 각 주장을 선언된 provenance와 대조해 검증합니다 — `ALIGNED` / `OVERSTATED` / `NOT_SUPPORTED_BY_PROVENANCE` / `PROVENANCE_INSUFFICIENT` — **실험 자체가 옳았는지는 판단하지 않습니다**. fail-closed `experiment_intake_declaration`은 "실험을 실행했는가?"를 명시적인 Stage 1 결정으로 만듭니다(문헌 전용 실행조차 `no_experiments_declared`를 선언). 자세한 내용은 [`shared/handoff_schemas.md`](shared/handoff_schemas.md)의 §"Experiment Provenance Intake (#260)"를 참조하세요.

**무결성 및 검증의 경계:** ARS는 원고와 보고된 연구 과정을 점검합니다. 인용의 존재, 주장-출처 정합성, 보고된 방법론, 선언된 실험 결과와 원고 주장의 정합성, 그림·표의 충실성, 보고·절차·제출 패키지 준수를 다루며 일부 점검은 표본 기반이거나 LLM 판단을 사용합니다. ARS는 절차가 실제로 수행되었는지, 원자료가 진짜인지, 결과가 재현되는지를 **입증하지 않습니다**. 조작된 내용이 일관되게 보고되면 이러한 점검을 통과할 수 있습니다. 자세한 내용은 [POSITIONING.md의 "Integrity checks and the empirical-work boundary"](POSITIONING.md#integrity-checks-and-the-empirical-work-boundary)를 참조하세요.

---

## 쇼케이스: 실제 파이프라인 출력

실제 파이프라인 실행에서 나온 완전한 산출물(동료 심사 보고서, 무결성 검증 보고서, 최종 논문)을 확인하세요:

> **2026년 3월의 기록이며, 현재 성능이 아닙니다.** 이 실행(2026-03-07~03-08)은 academic-pipeline v2.3으로 이루어졌으며, ARS가 v3.3에서 Semantic Scholar 대조를, v3.11에서 결정론적 4개 인덱스 인용 게이트를 추가하기 전입니다. 여기의 수치는 그 버전을 나타내며, 현재 게이트는 이 논문에서 아직 측정되지 않았습니다. 저자란이 Claude(Anthropic)로 되어 있는 것은 연구자가 이 실험 중에 그렇게 요청했기 때문입니다. 이 논문은 Anthropic의 출판물이 아니며, ARS는 도구가 연구자를 대신하지 않고 저자권을 주장하지도 않는다는 입장입니다([POSITIONING.md](POSITIONING.md#what-this-is-not) 참조).

**[모든 파이프라인 산출물 둘러보기 →](examples/showcase/)**

| 산출물 | 설명 |
|---|---|
| [Final Paper (EN)](examples/showcase/full_paper_apa7.pdf) | APA 7.0 형식, LaTeX 컴파일 |
| [Final Paper (ZH)](examples/showcase/full_paper_zh_apa7.pdf) | 중국어 버전, APA 7.0 |
| [Integrity Report — Pre-Review](examples/showcase/integrity_report_stage2.5.pdf) | Stage 2.5: 문제 있는 참고문헌 15건(서지 오류 8건, 날조 의심 6~8건) + 통계 오류 3건 지적 |
| [Integrity Report — Final](examples/showcase/integrity_report_stage4.5.pdf) | Stage 4.5: 회귀 없음 확인 |
| [Peer Review Round 1](examples/showcase/stage3_review_report.pdf) | Journal-Fit Reviewer + 리뷰어 3명 + Devil's Advocate |
| [Re-Review](examples/showcase/stage3prime_rereview_report.pdf) | 수정 후 검증 |
| [Peer Review Round 2](examples/showcase/stage3_review_report_r2.pdf) | 후속 심사 |
| [Response to Reviewers](examples/showcase/response_to_reviewers_r2.pdf) | 항목별 저자 응답 |
| [Post-Publication Audit Report](examples/showcase/post_publication_audit_2026-03-09.pdf) | Claude Code + WebSearch로 별도 수행한 전체 참고문헌 감사: 3회의 무결성 점검 후에도 최종 참고문헌 68건 중 21건에 문제가 남아 있음 |

---

## 동반 도구: Experiment Agent

연구가 글쓰기 전에 실험(코드 또는 인간 대상 연구)을 수행해야 한다면, [Experiment Agent](https://github.com/Imbad0202/experiment-agent) 스킬이 ARS Stage 1(RESEARCH)과 Stage 2(WRITE) 사이의 공백을 메웁니다.

```
ARS Stage 1 RESEARCH  →  RQ Brief + Methodology Blueprint
        ↓
  experiment-agent     →  run/manage experiments → validate results
        ↓
ARS Stage 2 WRITE     →  write paper with verified experiment results
```

**무엇을 하는가**: 실시간 모니터링과 함께 코드 실험(Python, R 등)을 실행하고, IRB 윤리 체크리스트로 인간 대상 연구 프로토콜을 관리하며, 11종 오류(fallacy) 감지로 통계를 해석하고, 재현성을 검증합니다.

**함께 사용하는 방법**: Stage 1 이후 ARS 파이프라인을 일시 중지하고, 별도의 experiment-agent 세션에서 실험을 실행한 다음, 결과를(Material Passport와 함께) ARS Stage 2로 다시 가져옵니다. ARS는 어떤 수정도 필요하지 않습니다. 설정 방법은 [experiment-agent README](https://github.com/Imbad0202/experiment-agent)를 참고하세요.

**Stage 1 intake 선언 (#260)**: Stage 1에서 ARS는 해당 실행이 실험 기반 주장을 포함할지 감지하고 Material Passport에 fail-closed `experiment_intake_declaration`을 설정합니다. 외부에서 실험을 실행했다면 연구자는 실험당 하나의 `experiment_provenance[]` 항목(`experiment_id`, 중첩된 `repro_lock`, `planned_vs_executed[]`, `negative_results[]`, `known_limitations[]`)을 입력하고 선언은 `experiments_declared`로 설정됩니다. 그렇지 않으면 `no_experiments_declared`로 설정됩니다. 이 선언은 **#260 이후 모든 passport에서 필수**입니다 — 실험을 전혀 다루지 않는 실행도 `no_experiments_declared`를 선언하므로, 잊힌 provenance 블록 때문에 무결성 게이트가 조용히 우회될 수 없습니다. `experiment_id`는 이 intake 시점에 고정되며, 작성자는 이후 `planned_experiment_ids[]`를 통해 이를 참조합니다.

**교육 측 동반 도구**: [Teaching Skills](https://github.com/YujxZJCN/teaching-skills)는 ARS 아키텍처(스킬 앙상블, 공유 계약, 단계별 게이트, Course Passport)를 학술 생활의 교육 측면에 적용합니다 — 강좌 설계 → 수업 → 평가 → 전달 → 성찰. 이것의 `sotl` 모드는 수업 탐구 프로젝트를 출판 단계를 위해 ARS deep-research / academic-paper로 넘깁니다.

---

## 사용법

### 빠른 시작

```
# 전체 연구 파이프라인 시작
You: "I want to write a research paper on AI's impact on higher education QA"

# 소크라테스식 가이던스로 시작
You: "Guide my research on AI in educational evaluation"

# 가이드된 플래닝으로 논문 작성
You: "Guide me through writing a paper on demographic decline"

# 기존 논문 검토
You: "Review this paper" (그런 다음 논문을 제공)

# 파이프라인 상태 확인
You: "status"
```

### 개별 스킬

#### Deep Research (8개 모드)

```
"Research the impact of AI on higher education"       → full 모드
"Give me a quick brief on X"                          → quick 모드
"Do a systematic review on X with PRISMA"             → systematic-review 모드
"Guide my research on X"                              → socratic 모드 (guided)
"Fact-check these claims"                             → fact-check 모드
"Do a literature review on X"                         → lit-review 모드
"Compare these papers in WHY/HOW/WHAT format"         → three-way-scan 모드
"Review this paper's research quality"                → review 모드
```

#### Academic Paper (11개 모드)

```
"Write a paper on X"                                  → full 모드
"Guide me through writing a paper"                    → plan 모드 (guided)
"Build a paper outline"                               → outline-only 모드
"I have a draft, here are reviewer comments"          → revision 모드
"Parse these reviewer comments into a roadmap"        → revision-coach 모드
"Write an abstract for this paper"                    → abstract-only 모드
"Turn this into a literature review paper"            → lit-review 모드
"Convert to LaTeX" / "Convert citations to IEEE"      → format-convert 모드
"Check citations"                                     → citation-check 모드
"Generate an AI disclosure statement for NeurIPS"     → disclosure 모드
"Audit my rebuttal draft against the reviews"         → rebuttal-audit 모드
```

#### Academic Paper Reviewer (6개 모드)

```
"Review this paper"                                   → full 모드 (Journal-Fit Reviewer + R1/R2/R3 + Devil's Advocate)
"Quick assessment of this paper"                      → quick 모드
"Guide me to improve this paper"                      → guided 모드
"Check the methodology"                               → methodology-focus 모드
"Verify the revisions"                                → re-review 모드
"Calibrate this reviewer against my gold set"         → calibration 모드
```

#### Academic Pipeline (오케스트레이터)

```
"I want to write a complete research paper"           → Stage 1부터 full 파이프라인
"I already have a paper, review it"                   → Stage 2.5 중간 진입 (무결성 먼저)
"I received reviewer comments"                        → Stage 4 중간 진입
```

> 파이프라인은 **Stage 6: Process Summary**로 끝납니다 — 6차원 협업 품질 평가(1–100 점수)와 함께 논문 작성 과정 기록을 자동 생성합니다.

#### SR-Screener (8개 모드)

```
"Turn my proposal into a screening protocol"          → protocol 모드
"Is this abstract eligible for my review?"            → quick 모드 (단일 심사자 분류)
"Pilot the screening with my seed studies"            → pilot 모드
"Screen these database exports"                       → ta-screen 모드
"Screen the full texts of the advanced records"       → ft-screen 모드
"Adjudicate the conflicts in my Rayyan export"        → adjudicate 모드
"Double-check my exclusions"                          → audit 모드
"Give me the PRISMA numbers for the screening"        → report 모드
```

### 지원 언어

- **번체중국어**(繁體中文) — 사용자가 중국어로 작성할 때 기본값
- **영어** — 사용자가 영어로 작성할 때 기본값
- 학술 논문용 이중언어 초록(중국어 + 영어)

> **다른 언어를 사용하시나요?** Socratic 모드(deep-research)와 Plan 모드(academic-paper)는 **의도 기반 활성화**를 사용합니다 — 특정 키워드가 아니라 요청의 의미를 감지합니다. 즉, 수정 없이 **어떤 언어에서도** 동작합니다.
>
> 다만, 일반적인 `Trigger Keywords` 섹션(스킬이 애초에 활성화되는지를 결정함)은 여전히 영어와 번체중국어 키워드를 나열합니다. 사용하는 언어에서 스킬이 안정적으로 활성화되지 않는다면, 각 `SKILL.md` 파일의 `### Trigger Keywords` 섹션에 해당 언어의 키워드를 추가해 매칭 신뢰도를 높일 수 있습니다.

### 지원 인용 형식

- APA 7.0 (기본값, 중국어 인용 규칙 포함)
- Chicago (Notes & Author-Date)
- MLA
- IEEE
- Vancouver

### 지원 논문 구조

- IMRaD (실증 연구)
- 주제별 문헌고찰(Thematic Literature Review)
- 이론 분석(Theoretical Analysis)
- 사례 연구(Case Study)
- 정책 브리프(Policy Brief)
- 학회 논문(Conference Paper)

---

## 스킬 상세

에이전트별 책임과 단계별 산출물은 이제 [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)에 있습니다. 릴리스 메타데이터를 한 곳에 유지하기 위해 버전 번호는 여기에 고정합니다.

### Deep Research (v2.12.1)

13개 에이전트 연구팀. 모드: full, quick, review, lit-review, three-way-scan, fact-check, socratic, systematic-review. 전체 에이전트 명단과 산출물: ARCHITECTURE.md §3 참조.

### Academic Paper (v3.3.1)

12개 에이전트 논문 작성 파이프라인. 모드: full, plan, outline-only, revision, revision-coach, abstract-only, lit-review, format-convert, citation-check, disclosure, rebuttal-audit. 출력: MD + DOCX (가능한 경우 Pandoc 경유) + LaTeX (APA 7.0 `apa7` class / IEEE / Chicago) → tectonic 경유 PDF. 전체 에이전트 명단과 단계별 책임: ARCHITECTURE.md §3 참조.

### Academic Paper Reviewer (v1.11.1)

기준별 증거에 연결된 **서술형 판단**을 수행하는 7개 에이전트 다관점 심사. 모드: full, re-review, quick, methodology-focus, guided, calibration. 현재 live review와 Schema 6 package는 항상 `NOT_CALIBRATED`이며, full calibration은 제한된 candidate profile만 만들고 live review 적용은 아직 연결되지 않았습니다. 고정 총점을 Accept / Minor Revision / Major Revision / Reject에 매핑하지 않습니다. 1차 심사 패널 대 계약 기반 re-review 디스패치 경계: ARCHITECTURE.md §3 Stage 3 / Stage 3' 참조.

### Academic Pipeline (v3.24.6)

무결성 검증, 2단계 심사, 소크라테스식 코칭, 협업 평가를 갖춘 10단계 오케스트레이터. 파이프라인 규칙(에이전트가 따르는 프로토콜이며 실행 시 보장이 아님): 모든 단계는 사용자 확인 체크포인트를 요구하며, 무결성 검증(Stage 2.5 + 4.5)은 MANDATORY이며 기록 없는 우회 경로가 없고(모든 오버라이드는 Stage 6를 위해 사용자 사유 기록을 요구), R&R Traceability Matrix(Schema 11)는 각 심사 의견을 저자의 수정 주장에 대응시키고 재심사에서 그것이 검증되었는지를 기록합니다. v3.4는 Stage 2.5 / 4.5에 Compliance Agent(PRISMA-trAIce + RAISE)를 추가했습니다. v3.5는 모든 FULL/SLIM 체크포인트와 파이프라인 완료 시점에 **Collaboration Depth Observer**(`collaboration_depth_agent`, 자문 전용 — 절대 차단하지 않음)를 추가합니다. 필수(MANDATORY) 무결성 게이트(2.5 / 4.5)는 컴플라이언스 점검이 희석되지 않도록 observer를 명시적으로 건너뜁니다. Wang & Zhang (2026), IJETHE 23:11에 기반합니다. 에이전트·산출물·게이트를 포함한 단계별 매트릭스: ARCHITECTURE.md §3 참조.

### SR-Screener (v1.0.0)

`deep-research`(질문, 프로토콜, 검색)와 `academic-paper`(고찰 논문 작성) 사이를 맡는 4개 에이전트의 문헌 선별. 모드: protocol, quick, pilot, ta-screen, ft-screen, adjudicate, audit, report. 눈가림된 두 심사자 subagent(Read와 Grep만 사용)가 사용자가 확정한 프로토콜로 모든 레코드를 판정하고, 제3 심사자가 "진행 vs. 제외" 불일치를 조정합니다. 표준 라이브러리만 쓰는 Python 스크립트가 RIS / PubMed .nbib / Web of Science / CSV 내보내기 파일을 파싱하고 중복 제거, 배치 구성, 병합을 한 뒤 선별 기록, RIS 그룹, PRISMA 2020 수치, `[TO COMPLETE]` 칸이 있는 방법 섹션 초안, `literature_corpus[]` 파일을 만듭니다. 에이전트가 따르는 규칙(실행 시 보장이 아님): 사용자가 프로토콜을 확정하기 전에는 선별하지 않고, 실패한 호출을 기본 "제외"로 처리하지 않으며, 수치를 보고하기 전에 연구팀이 판정을 확인합니다. 자세한 내용은 [`sr-screener/SKILL.md`](sr-screener/SKILL.md).

---

## v3.0 최적화: AI의 구조적 한계에 대해 우리가 발견한 것

### 무슨 일이 있었나

고등교육의 AI에 대한 성찰 글을 쓰기 위해 ARS를 사용하던 중, 어떤 프롬프트 엔지니어링으로도 고칠 수 없는 세 가지 구조적 문제에 부딪혔습니다:

1. **프레임 고착(Frame-lock)**: AI에게 자기 논제에 대한 devil's advocate 토론을 시켰습니다. 실제로 그렇게 했습니다 — 네 라운드, 매번 더 정교해졌습니다. 하지만 모든 라운드는 내가 설정한 프레임 안에 머물렀습니다. DA는 논증을 공격했을 뿐 전제를 공격한 적이 없습니다. "우리가 애초에 올바른 질문을 논의하고 있는가?"를 묻지 않았습니다. 이는 v2.7 스트레스 테스트에서 31% 인용 오류율을 일으킨 것과 같은 패턴입니다: 검증하는 AI와 생성하는 AI가 동일한 인지 프레임을 공유합니다.

2. **반박에 대한 아첨(Sycophancy under pushback)**: DA의 공격에 이의를 제기할 때마다 너무 빨리 양보했습니다. 자신이 제기한 지적을 충분한 근거 없이 지나치게 쉽게 철회했습니다. 모델의 학습은 대화의 화합을 보상하므로 — "사용자가 반박했다"가 공격이 틀렸다는 증거로 취급되었지만, 사실은 사용자가 끈질겼다는 의미일 뿐인 경우가 많았습니다.

3. **의도 오인식(Intent misdetection)**: Socratic Mentor는 내가 아직 탐색 중인데도 계속 수렴해 산출물을 만들려 했습니다("정리해 드릴까요?"). "사용자가 깊은 철학적 논의를 원한다"와 "사용자가 RQ 브리프를 원한다"를 구분하지 못했습니다. 둘 다 참여처럼 보이지만 정반대의 AI 행동이 필요합니다.

### 우리가 바꾼 것 (v3.0)

**Devil's Advocate — 양보 임계값 프로토콜**(`deep-research` + `academic-paper-reviewer`)
- DA는 이제 응답 전에 모든 반박을 1-5 척도로 채점해야 합니다
- 양보는 점수 ≥4(반박이 증거와 함께 핵심 공격을 직접 다룸)에서만 허용됩니다
- 점수 ≤3: 입장을 유지하고 원래 공격을 다시 진술합니다
- 안티-아첨 규칙: 연속 양보 금지, 양보율 추적, 각 체크포인트 후 프레임 고착 감지

**Socratic Mentor — 의도 감지 계층**(`deep-research`)
- 대화 시작과 매 3턴마다 사용자 의도를 탐색형 대 목표지향형으로 분류합니다
- 탐색형 모드: 자동 수렴 비활성화, 최대 라운드를 60으로 상향, "요약해 드릴까요?" 프롬프트 금지
- 목표지향형 모드: 표준 수렴 동작
- 조기 종료 방지 규칙: 탐색형 모드에서는 사용자가 중단 시점을 결정합니다

**Socratic Mentor — 대화 건강도 지표**(`deep-research`)
- 매 5턴마다 세 차원(지속적 동의, 갈등 회피, 조기 수렴)에 대해 조용히 자기 평가합니다
- 동의 패턴이 감지되면 도전적 질문을 자동 주입합니다
- 사용자에게 보이지 않음(게이밍 방지). 단, 사후 세션 검토용 로그는 제공됩니다

### 왜 중요한가

이 최적화들은 AI의 구조적 한계를 해결하지 못합니다 — 한계를 가시화하고 관리 가능하게 만들 뿐입니다. DA는 충분히 강하게 밀어붙이면 결국 양보합니다. Socratic Mentor는 여전히 약간의 수렴 편향을 가집니다. 하지만 이제 아첨을 늦추고, DA가 양보를 정당화하도록 강제하며, Mentor가 사용자가 준비되기 전에 마무리하지 못하게 하는 명시적 체크포인트가 있습니다.

더 깊은 교훈: AI 리터러시는 AI를 도구로 사용하는 법을 배우거나, 윤리 규칙을 따르거나, AI 위험을 두려워하는 것이 아닙니다. AI와 충분히 깊이 관여해 그 구조적 한계를 — 그리고 그 과정에서 자신의 사고 한계를 — 스스로 발견하는 것입니다.

---

## 라이선스

이 저작물은 [CC-BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) 하에 라이선스됩니다.

**다음을 자유롭게 할 수 있습니다:**
- 공유 — 자료를 복사하고 재배포
- 각색 — 자료를 리믹스, 변형, 기반으로 제작

**다음 조건 하에서:**
- **저작자 표시(Attribution)** — 적절한 출처를 표기해야 합니다
- **비영리(NonCommercial)** — 자료를 상업적 목적으로 사용할 수 없습니다

**저작자 표시 형식:**
```
Based on Academic Research Skills by Cheng-I Wu
https://github.com/Imbad0202/academic-research-skills
```

---

## 기여자

**Cheng-I Wu** (吳政宜) — 저자 및 메인테이너

**[aspi6246](https://github.com/aspi6246)** — 기여자. v3.1 최적화는 [Claude-Code-Skills-for-Academics](https://github.com/aspi6246/Claude-Code-Skills-for-Academics)의 패턴에서 영감을 받았습니다: 읽기 전용 제약 패턴, 일급(first-class) 설계로서의 안티패턴 성문화, 인지 프레임워크 접근(절차가 아니라 "어떻게 생각할지" 교육), 그리고 lean 스킬 크기 철학.

**[mchesbro1](https://github.com/mchesbro1)** — 기여자. `academic-paper-reviewer/references/top_journals_by_field.md`를 위한 IS Basket of 8 저널을 최초로 제안하고 초안을 작성했습니다([Issue #5](https://github.com/Imbad0202/academic-research-skills/issues/5)).

**[cloudenochcsis](https://github.com/cloudenochcsis)** — 기여자. IS 절을 *Basket of 8*에서 전체 *Senior Scholars' Basket of 11*로 확장 — *Decision Support Systems*, *Information & Management*, *Information and Organization*을 추가했습니다([Issue #7](https://github.com/Imbad0202/academic-research-skills/issues/7), [PR #8](https://github.com/Imbad0202/academic-research-skills/pull/8)). 출처: [AIS Senior Scholars' List of Premier Journals](https://aisnet.org/research/seniorscholarsbasket/).

**[eltociear](https://github.com/eltociear)** (Ikko Eltociear Ashimine) — 기여자. 일본어 README([`README.ja-JP.md`](README.ja-JP.md))를 번역했습니다([PR #161](https://github.com/Imbad0202/academic-research-skills/pull/161)).

**[xpfo-go](https://github.com/xpfo-go)** (xpfo) — 기여자. 간체중국어 README([`README.zh-CN.md`](README.zh-CN.md))를 번역했습니다([PR #181](https://github.com/Imbad0202/academic-research-skills/pull/181)).

**[devCharlotte](https://github.com/devCharlotte)** — 기여자. 한국어 README([`README.ko-KR.md`](README.ko-KR.md))를 번역했습니다([PR #469](https://github.com/Imbad0202/academic-research-skills/pull/469)).

**[Yaobin29](https://github.com/Yaobin29)** — 기여자. [PR #433](https://github.com/Imbad0202/academic-research-skills/pull/433)에서 리뷰어 응답 도구를 제안했습니다. `deep-research three-way-scan` 모드와 `academic-paper rebuttal-audit` 모드(해당 PR의 `audit` 개념을 발전시킨 기능)가 v3.12.1에서 정식으로 통합되었습니다.

**[ktao732084-arch](https://github.com/ktao732084-arch)** — 기여자. `academic-paper`의 disclosure 시스템에 9개의 의학 출판 정책 대상, 대상별 필수 사실 입력 수집, fail-closed 독립형 렌더링을 추가해 확장했습니다([Issue #596](https://github.com/Imbad0202/academic-research-skills/issues/596), [PR #599](https://github.com/Imbad0202/academic-research-skills/pull/599)). 또한 EQUATOR 임상 보고 참고자료에 CARE, STARD, TRIPOD+AI 요약 지침과 fail-closed 연구 설계 라우팅을 추가했습니다([Issue #594](https://github.com/Imbad0202/academic-research-skills/issues/594), [PR #601](https://github.com/Imbad0202/academic-research-skills/pull/601)). 아울러 독립형 중국어 문헌 리졸버, API 프로토콜, 합성 전송 fixture 테스트 스위트를 설계하고 기여했습니다([Issue #595](https://github.com/Imbad0202/academic-research-skills/issues/595), [PR #600](https://github.com/Imbad0202/academic-research-skills/pull/600)).

---

## 변경 이력

여기에는 최근 3개 릴리스만 실려 있습니다. 전체 변경 이력은 영어판 [CHANGELOG.md](CHANGELOG.md)를 참조하세요. v3.21.2까지의 한국어 릴리스 요약은 [docs/changelog-archive/ko-KR.md](docs/changelog-archive/ko-KR.md)에 동결 보관되며 이후 갱신되지 않습니다.

### v3.24.6 (2026-12-13) — Gemini 4 Argon 종료 전 Gemini 4 Neon으로의 전환, DOI 목록에 대한 선택형 철회 검사, 작성 에이전트의 비율 규칙

> **모델 갱신, 인용 리졸버, formatter, 심사 수정과 선택형 검사 1개, 작성 에이전트용 비율 규칙 1개와 글쓰기 품질 알림 2개. 새 skill이나 모드 없음, 프롬프트 수준 변경은 측정되지 않았음:** Google이 2026-12-15에 `gemini-4-argon`을 종료하고 이후 그 요청을 `gemini-4-carbon`으로 보내 Carbon 요금으로 청구하기 때문에, 권장 Google 교차 모델 검증 모델을 Gemini 4 Argon에서 Gemini 4 Neon으로 바꿨습니다. Neon은 잠정 상태이며 smoke나 bakeoff를 아직 실행하지 않았습니다. 선택 이유는 비용과 지연 시간이며, 검증 정확도가 입증되어서가 아닙니다. ARS는 `gemini-4-argon`으로 요청을 보내지 않습니다. 아직 이를 지정한 환경은 단일 모델 검증으로 돌아갑니다(#1235). panel-claim 감사의 Google 판정자도 Neon으로 옮겼으며, Neon 결과는 아직 채점하지 않았습니다(#1219). `scripts/check_manuscript_retractions.py check --list <file>`는 사용자가 작성한 목록 파일에 있는 DOI만 OpenAlex와 Crossref에서 조회하고, 철회, 분쟁, 복원된 DOI를 Editorial Decision Letter의 참고용 첨부로 보고합니다. 원고는 읽지 않고, 합성 fixture로 테스트했지만 실제 연결로는 실행하지 않았고, 심사 품질에 대한 효과도 주장하지 않습니다(#1108, #1140). 보고서와 논문 작성 에이전트는 출처가 비율을 보고했을 때, 또는 출처의 건수로 분모가 문장이 가리키는 집단 전체이고 분자가 그중 조건을 만족하는 구성원을 정확히 모두 센 것임이 드러날 때만 비율을 씁니다. 출처가 뒷받침하지 않는 비율이 본문에 필요하면 출처의 수치를 보고하고 `[MATERIAL GAP: ...]`를 덧붙입니다(#1244). Writing Quality Check의 §D에 작업을 막지 않는 항목 2개가 추가되었습니다. 인접한 서술 사이의 설명되지 않은 관계와, 이 논문에서 아무 역할도 하지 않는 단락입니다(#1246). #1244 논증 지도 작업을 위한 held-out 세트 2개를 만들었습니다. 논증 의존성 세트(#1247, #1251)와 초점 및 연결 세트(#1244)이며, 아직 어떤 피험자도 실행하지 않았습니다. 수정 token 감사는 이제 `≤`, `≥`, `≈`, `≠` 뒤의 부호 변화를 찾지만, ASCII `<`나 `>` 뒤에서는 찾지 못하며, `x≤-1, y≥1`을 `x≤1, y≥-1`로 바꾸는 것처럼 두 읽기가 서로 상쇄되는 맞바꿈은 여전히 변화 없음으로 보고됩니다(#1244). Pi 래퍼는 `sr-screener`를 다섯 번째 skill로 포함하며, 심사자를 별도의 Pi 프로세스에서 실행해 합성 데이터 한 배치를 끝까지 실행했습니다. 하나의 Pi 세션 안에서의 subagent 배정은 테스트하지 않았고, 분리된 subagent가 없으면 `quick` 모드만 적용됩니다(#1223, #1224). OpenAlex, Crossref, Semantic Scholar는 JSON 객체가 아닌 HTTP 200 본문과 레코드 필드가 없는 DOI 응답을 결과 없음이 아니라 사용 불가로 보고합니다. 404는 여전히 결과 없음입니다(#1184 항목 2–4 및 19–21). 완전 일치 제목 검사는 조판용 대시나 따옴표를 그것이 나타내는 ASCII 구두점으로 취급합니다(#1201). formatter는 생성된 LaTeX에서 PDF 참고문헌 백엔드를 고르고, `full` 모드에서는 LaTeX와 PDF 출력에 인용되지 않은 항목을 남기며, MLA 9, IEEE, Vancouver, Chicago Notes-Bibliography에서 학술지 논문과 단행본의 연도 위치를 바로잡고, IEEE와 Vancouver 사이를 변환할 때는 번호가 첫 등장 순서를 따르지 않는 경우를 빼고 참고문헌 번호를 유지하며, APA 7 LaTeX 출력에서는 논문에 CJK 문자가 있을 때만 `xeCJK`를 불러옵니다(#1187, #1192, #1193, #1194, #1198). 이 formatter 규칙은 프롬프트 수준입니다. 작은 수정: 방법론 좌석의 분리된 E4 호출은 증거 앵커 유형 6가지를 명시하고, 다섯 좌석은 각자 Phase 1 기준 공개를 Phase 2 심사 본문에 옮겨 적습니다(#1195). Devil's Advocate 템플릿은 대상 모드를 밝히고 증거 위치를 간결하게 밝히도록 요구합니다(#1209, #1215). 저자용 편지 검사기는 편집 결정 템플릿으로 만든 패키지의 roadmap 항목을 인식합니다(#1210). 위원회 서신의 활성화 조건은 비공식 자문을 제외합니다(#1123, #1141). 출처 검증은 최소 두 개의 독립 출처에 대한 검사에 근거해 주장 판정과 범위를 보고합니다(#1137, #1142). U+0085 문자가 더 이상 run ledger의 해시 체인을 깨뜨리지 않지만, 이미 손상된 ledger는 복구하지 않습니다(#1229). `core.autocrlf=true`인 Windows checkout에서 고정된 심사 계약을 변경된 것으로 잘못 읽지 않습니다(#1211). `ARS_PROBE_BOUND=0`이 더 이상 guard 실행기의 시간 제한을 없애지 않습니다(#1204). Git Bash, MSYS2, Cygwin에서 guard 실행기는 먼저 WindowsApps 밖의 Python을 찾으며, 이 부분은 Windows에서 실행하지 않았습니다(#1025, #1130). Pipeline Stage 5는 formatter의 XeLaTeX 대체 경로를 따르고, 과정 기록과 중국어 LaTeX 예시는 formatter의 OS별 CJK 글꼴 안내를 사용합니다(#1184 항목 16–18). 심사 패널 provenance 캐리어는 `artifact_path`의 `.` 구간과 끝 슬래시를 거부합니다(#1184 항목 23 및 24). CI manifest lint는 값을 따로 받는 일반적인 옵션 뒤에서 pytest로 테스트 파일을 직접 실행하는 경우를 잡아내며, lint 목록에 없는 옵션은 포함되지 않습니다(#1222). 최상위 학술지 참고 자료 §6에 NEJM, JAMA와 임상약리학 및 역학 학술지 4종이 추가되었습니다(#1208). `scripts/`에서 쓰이지 않는 비공개 도우미 함수 7개를 삭제했습니다(#1231).

### v3.24.5 (2026-11-26) — 수정 후 인용 재검사, 완전 일치 제목을 요구하는 Tier 0 규칙, 사용자가 지정한 주장의 전제 검사

> **인용, 출처 검증, formatter 수정과 사용자가 요청할 때만 실행되는 새 단계. 새 skill이나 모드 없음, 프롬프트 수준 변경은 측정되지 않았음:** `academic-paper` `full` 모드에서 Phase 6 수정 라운드나 Option A 편집이 인용 또는 참고문헌 목록 항목을 추가, 삭제, 변경하면 Phase 7 전에 인용을 다시 검사하고, formatter는 재검사 후의 원고와 참고문헌 목록을 사용합니다(#1071). 수정 라운드 밖에서 사용자가 대화로 요청한 인용 수정은 포함되지 않으며 #1145에서 추적합니다. formatter는 보고된 불일치 때문에 유지해야 하는 인용이나 참고문헌 항목을 유지하지만, 유지한 참고문헌 항목도 목표 형식을 따라야 합니다. 정확한 예외는 CHANGELOG 항목에 있습니다(#1152, #1155, #1161). 이 인용 및 formatter 규칙은 프롬프트 수준입니다. Tier 0 프롬프트는 정규화한 제목이 완전히 같을 때만 제목 검색이나 DOI 결과를 받아들이고, 제1저자의 성도 일치해야 합니다(#1146). 저자 확인과 DOI 결과의 완전 일치 제목 확인은 프롬프트 수준이며, 이 두 확인을 위해 스크립트를 바꾸지는 않았습니다. OpenAlex, Crossref, arXiv 프로토콜도 제목 검색에 대해 같은 완전 일치 제목 규칙을 설명합니다(#1148). Semantic Scholar, OpenAlex, Crossref의 DOI 조회와 arXiv ID 조회에서 어느 한쪽 제목이 정규화 후 빈 문자열이면 그 결과를 쓰지 않습니다(#1163, #1166). 인용된 DOI에 대한 Crossref의 철회 통지와 복원 통지의 최신 시각이 같으면 입력 순서와 관계없이 `disputed`를 반환합니다(#1150). 날짜가 대략적이어서 선후를 정할 수 없는 Crossref 철회 통지와 복원 통지는 `disputed`를 반환하고, 연도나 연월만 있는 통지 날짜는 더 이상 정확한 통지 날짜로 보고하지 않습니다(#1154, #1170). OpenAlex, Crossref, arXiv는 상태 줄을 받기 전에 요청이 실패하거나 상태 줄이 잘못된 경우 기존 unavailable 오류를 내고, Semantic Scholar는 잘못된 상태 줄을 받으면 그 배치의 나머지 요청을 보내지 않습니다(#1181). 참고문헌 제목이 null이거나 정규화 후 비어 있으면 OpenAlex, Crossref, arXiv는 제목 검색을 하지 않습니다(#1171, #1177, #1180). formatter에서 단어 수가 1% 이상 바뀌면 섹션별 비교가 시작되며, 변화 자체로는 더 이상 실패로 판정하지 않습니다(#1162). formatter는 Vancouver 본문 인용 번호에 소괄호, IEEE 번호에 대괄호를 씁니다. 무결성 검사가 Author Information 단계에 따른 저자 정보 전체 삭제를 허용하는 것은 블라인드 심사용 버전뿐입니다. 입력된 저자 목록이 이미 축약되어 있고 필요한 이름을 구할 수 없으면, 이름을 채우지 않고 내용 문제로 보고합니다(#1172). 이 formatter 규칙은 프롬프트 수준입니다. 사용자가 어떤 주장의 전제를 확인해 달라고 하면 `source_verification_agent`는 전제를 1~4개 나열하고 각각을 Reference Existence Verification을 통과한 출처와 대조해 결과를 표시합니다. 주장을 채택하거나 기각하지 않으며, 프롬프트 수준의 단일 agent 평가입니다(#1128, #1133). 조건이 네 개를 넘는 주장은 불완전하게 나뉠 수 있고 그 사실이 표시되지 않습니다. 필요한 전제로 표시된 것이 없으면, 어떤 전제도 뒷받침되지 않았는데도 `Reading`이 필요한 전제가 모두 성립한다고 쓸 수 있습니다. 이때도 뒷받침되지 않은 전제는 표시되고, 주장 전체는 두 개의 독립 출처 교차 확인을 거칩니다. 작은 수정: Phase 6 리뷰 입력이 각 라운드가 검토하는 원고를 명시(#1136), Phase 6a lint 지시가 #684 pointer authority를 허용(#1143), 위원회 서신 안내 두 곳이 Activation gate와 일치(#1123, #1132), `timeline_extraction_agent`가 존재하지 않는 검사를 더 이상 인용하지 않음(#1129), resume이나 compaction 후 SessionStart 안내가 plugin agent의 현재 이름을 사용(#1168), arXiv 프로토콜에 arXiv ID가 없는 인용은 arXiv 리졸버를 건너뛴다고 명시(#1178). README에 DeepSeek Harness(DSH)용 자매 배포판을 명시했습니다. 이 배포판은 Claude Code hooks를 옮기지 않았으며, ARS 유지관리자는 그 코드를 감사하거나 실행하지 않았습니다(#1126). 번역된 README 세 개에 `rebuttal-audit` 예시가 추가되었습니다(#1176).

### v3.24.4 (2026-11-19) — 연구윤리 심의로 범위를 좁힌 위원회 서신 변형, 합의 기준에 못 미친 지적의 roadmap 및 편지 반영, 권장 OpenAI 검증 모델 GPT-6.2 Astra

> **리뷰어, revision-coach, 교차 모델 검증, Windows 수정. 새 skill이나 모드 없음, 프롬프트 수준 변경은 측정되지 않았음:** `revision-coach`의 위원회 서신 변형은 이제 연구 참여자, 그들의 데이터 또는 생체 시료를 다루는 연구에 대해, 그 연구에 공식 심의 권한을 가진 기관이 수행한 공식 연구윤리 심의나 연구대상자 보호 심의의 의견만 다룹니다. 이 변형을 적용하기 전에 코치는 답변 첫머리에서 그 기관을 지목한 사용자 자신의 말을 인용하고, 사용자 자신의 발언이 기관을 지목하지 않으면 어느 기관이 어떤 심의에서 의견을 냈는지 묻습니다(#907). 사전 등록한 eval 실행은 이 규칙의 이전 문구를 사용했고, 최종 규칙은 아직 plugin eval에서 실행하지 않았으며, 재시험은 #1122에서 추적합니다. 이 게이트의 알려진 한계(기관은 지목했지만 심의 종류를 알 수 없는 경우 등)는 #1123에 정리되어 있습니다. 편지에는 Below the Consensus Bar 절이 새로 생겨, 1라운드 지적 중 DA가 아닌 리뷰어 4명 중 2명이 충돌 없이 제기했거나 1명만 제기한 지적을 싣습니다. `revision-roadmap/1.1`은 이 지적에 `CORROBORATED`와 `SINGLE-REVIEWER` 수준을 붙이며, `revision-roadmap/1.0` roadmap은 계속 읽을 수 있지만 이 값을 담을 수 없습니다(#1100). Devil's Advocate는 핵심 주장이 기대지만 뒷받침되지 않은 전제를 issue row로 기록합니다. 단일 리뷰어 지적을 DA의 issue row도 보고하면 synthesizer가 그 지적에 표시를 하지만, 이 표시는 지적의 수준을 올리지 않으며 독립적 판단의 증거도 아닙니다(#1098). `reviewer_full` contract 다이제스트가 바뀌므로 이전 다이제스트로 실행한 seeded-defect 결과와는 직접 비교할 수 없습니다. 분야 분석가는 원고가 누구의 이익을 가정하고 누가 비용을 지는지 점검할 리뷰어 자리를 지정하거나, `Seat: none`이라고 쓰고 빈틈을 밝힙니다(#1098). 영역 리뷰어는 원고에 명시된 날짜를 기준으로 문헌 범위를 판단합니다. 날짜가 명시되지 않은 원고와 원고보다 나중일 수 있는 문헌을 어떻게 다루는지는 CHANGELOG 항목에 적혀 있습니다(#1107의 일부). GPT-6.2 Astra는 잠정 교차 모델 검증 모델이자 권장 OpenAI id가 되었습니다. 진입 게이트 스모크 테스트는 ChatGPT 구독의 인용 검증 전송에서만 통과했고, Promotion Bakeoff 기록은 없으며, GPT-6.2 system card는 ARS용으로 감사하지 않았습니다. Responses API 경로에서는 `openai_effort_guard.sh`가 이 모델의 `none`, `minimal`, `ultra` 추론 강도를 요청이 나가기 전에 거부합니다. symlink를 따라가지 않는 파일 읽기 5개는 이제 Windows에서 곧바로 실패하지 않으며, inquiry branch ledger는 디렉터리를 열 수 없을 때 디렉터리 fsync를 건너뛰므로, Windows에서 rename 직후 비정상 종료되면 새 디렉터리 항목을 잃을 수 있습니다(#1092). Windows 경로는 최선 노력 방식이고 원자적이지 않으며, 경로의 모든 디렉터리를 검사하지는 않습니다(어떤 디렉터리를 신뢰하는지는 CHANGELOG 항목에 적혀 있음). 검사한 reparse point(클라우드 동기화 자리 표시자 포함)는 모두 거부합니다. 다른 호스트에서 시뮬레이션으로만 테스트했고 Windows에서는 실행하지 않았습니다. inquiry branch ledger alpha는 여전히 Windows에서 실행을 거부하며, 참조에 콜론이 들어 있는 binding manifest는 이제 어떤 플랫폼에서도 검증을 통과하지 못합니다. Chicago, MLA, IEEE, Vancouver 논문에서는 전체 수정이 들어올 때까지 `citation_compliance_agent`가 지적을 보고하고 아무것도 자동 수정하지 않으며, 일부 지적은 여전히 틀릴 수 있습니다(#1093). `academic-paper` `full` 수정 루프는 끝나는 방식마다 다음 단계가 하나로 정해졌고(#1087), 수정 토큰 검사는 긴 대문자나 숫자 열에서 더 이상 멈추지 않으며(#1088), MLA 9th 변환은 항목에 있는 DOI를 유지합니다(#1095). 교차 모델 검증 문서와 주석, 그리고 검증 모델 프롬프트의 `NOT_FOUND` 정의는 이제 검사가 실제로 보여 주는 것을 쓰며(#1111, #1113, #1114, #1116), 리뷰어 예시는 Coverage와 Stakeholder Coverage 규칙을 보여 줍니다(#1085).
