# Academic Research Skills for Claude Code

[![Version](https://img.shields.io/badge/version-v3.24.7-blue)](https://github.com/Imbad0202/academic-research-skills/releases/tag/v3.24.7)
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.20696614-blue)](https://doi.org/10.5281/zenodo.20696614)
[![License: CC BY-NC 4.0](https://img.shields.io/badge/license-CC%20BY--NC%204.0-lightgrey)](https://creativecommons.org/licenses/by-nc/4.0/)
[![Sponsor](https://img.shields.io/badge/sponsor-Buy%20Me%20a%20Coffee-orange?logo=buy-me-a-coffee)](https://buymeacoffee.com/crucify020v)

[English](README.md) | [简体中文版](README.zh-CN.md) | [繁體中文版](README.zh-TW.md) | [日本語版](README.ja-JP.md) | [Español](README.es-ES.md) | [Português](README.pt-BR.md) | [Bahasa Indonesia](README.id-ID.md)

ARS는 학술 논문의 연구, 집필, 심사, 수정을 돕는 다섯 가지 Claude Code 스킬 모음입니다.

> **AI는 기장이 아니라 부기장입니다.** 참고문헌을 찾고, 인용 형식을 정리하며, 수치와 논지가 일치하는지 확인하는 실무는 AI가 맡습니다. 연구 질문을 세우고, 연구 방법을 고르며, "본 연구에서는 ~라고 주장한다"에 담길 핵심 논지를 결정하는 일은 연구자의 몫입니다.

- **결정은 연구자가 내립니다.** 파이프라인은 모든 단계에서 멈추어 사용자의 확인을 기다리도록 설계되어 있습니다. 연구 질문과 방법을 선택하고, 결과를 해석하며, 투고하는 모든 주장에 책임을 지는 주체는 연구자입니다.
- **스스로 결과물을 점검합니다.** 전체 파이프라인을 실행하면 심사 전과 최종본 완성 전에 각각 한 번씩, 총 두 차례의 무결성 검사를 거칩니다. 규칙상 어느 한쪽도 건너뛸 수 없습니다. 검사를 통과하지 못하면 어떻게 처리할지 사용자가 결정하며, 그 결정은 기록으로 남습니다.
- **비판적으로 반박합니다.** Devil's Advocate가 사용자의 논지를 집중적으로 공격하며, 근거 없이는 물러서지 않도록 지시받습니다. 원고를 수정한 뒤 진행하는 재심사에서는 심사자의 지적 사항을 하나씩 대조하며, 사용자가 반영했다고 적은 수정 내용이 실제 원고에 들어 있는지 확인합니다.
- **확인할 수 없는 한계를 밝힙니다.** 결과에 의존하기 전에 [ARS가 알려 줄 수 없는 것](#ars가-알려-줄-수-없는-것)을 먼저 확인하시기 바랍니다.

ARS는 AI 사용 사실을 숨기는 도구가 아닙니다. 사용자가 제공한 글에서 고유한 문체를 학습하고, 기계가 쓴 것처럼 어색한 문장을 표시해 주며, 투고할 학술지나 학회의 규정에 맞춘 AI 활용 고지문 초안을 작성할 수 있습니다. 이러한 설계의 근거가 된 연구 배경은 [ARS의 설계 원칙](docs/DESIGN_RATIONALE.md)(영어)에서 확인할 수 있습니다.

## 설치

Claude Code(CLI, VS Code 또는 JetBrains)를 열고 다음 두 명령을 입력하십시오.

```text
/plugin marketplace add Imbad0202/academic-research-skills
/plugin install academic-research-skills
```

설치가 끝나면 `/ars-plan`을 실행하고 작업 중인 논문을 설명하십시오. ARS가 안내형 대화를 시작하여 논문의 장 구성을 함께 설계해 줍니다.

설치와 로그인이 완료된 비교적 최근 버전의 [Claude Code](https://docs.claude.com/en/docs/claude-code/setup)가 필요합니다. Markdown 출력만 사용한다면 이것만으로 충분합니다. 나머지는 모두 선택 사항입니다. Word 파일 출력에는 Pandoc이 필요하고, PDF 출력에는 tectonic 같은 LaTeX 엔진과 글꼴이 필요합니다. Python은 수정 모드, 빠른(quick) 모드 외의 문헌 선별, 일부 자동 검사(예: 심사자가 추천한 참고문헌의 실재 여부 조회), 몇 가지 추가 명령, 그리고 일부 에이전트가 쓸 수 있는 파일을 제한하는 보호 장치를 사용할 때 필요합니다. 자세한 내용과 다른 설치 방법은 [설치 가이드](docs/SETUP.md)(영어)를 참조하십시오.

| 사용 환경 | 설치 및 이용 방법 |
|---|---|
| claude.ai 또는 Claude Desktop (유료 요금제) | 이 저장소를 플러그인 마켓플레이스로 추가한 뒤, 그 안에서 `academic-research-skills`를 설치하십시오([절차 안내](docs/SETUP.md#install-from-claudeai-or-claude-desktop-account-marketplace)). 일반 채팅에서도 스킬은 작동하지만, 자동 보호 장치(hooks)와 플러그인 에이전트는 실행되지 않습니다. |
| Codex CLI | [Codex 에디션](https://github.com/Imbad0202/academic-research-skills-codex)을 설치하십시오. |
| Pi | 커뮤니티에서 유지보수하는 [Pi wrapper](pi/README.md)를 설치하고, 먼저 제한 사항을 확인하십시오. |
| DeepSeek Harness 및 기타 플랫폼 | [THIRD_PARTY.md](THIRD_PARTY.md)를 참조하십시오. 메인테이너는 이러한 이식판을 보증하거나 코드를 감사하지 않습니다. DeepSeek 이식판에는 자동 보호 장치가 포함되어 있지 않습니다. |
| 단독 Claude Science 앱 | Enterprise(2027년 1월 8일)를 제외하고 서비스가 종료되었습니다. 이 앱에 가져왔던 스킬을 옮기는 방법은 [Method 5](docs/SETUP.md#method-5-claude-science-import-v3140)에서 안내합니다. ARS는 이 이전 절차나 Claude 내의 Claude Science에서 스킬이 정상 작동하는지 테스트하지 않았습니다. |

## 구성 요소

개별 스킬을 단독으로 사용할 수도 있고, 전체 파이프라인을 한 번에 실행할 수도 있습니다. 원하는 작업을 일상적인 말로 입력하면 ARS가 알맞은 스킬과 모드를 선택하며, 요청이 모호할 때는 먼저 되묻습니다. 의도와 다른 스킬이 실행되면 `/ars-reviewer`나 `/ars-revision` 같은 명령어를 직접 입력하십시오.

| 스킬 | 역할 | 입력 예시 |
|---|---|---|
| **Deep Research** v2.12.1 | 출처를 찾아 검증하고 연구 질문을 구체화하도록 돕습니다. 문헌고찰, 체계적 문헌고찰, 사실 확인 등 8개 모드를 제공합니다. | "X에 대한 연구 방향을 잡아 줘" 또는 "인용하기 전에 이 출처를 평가해 줘" |
| **Academic Paper** v3.3.1 | 논문 기획, 초안 작성, 수정, 인용 확인, 형식 변환을 수행합니다. 11개 모드를 제공합니다. | "논문 작성을 단계별로 안내해 줘" 또는 "이 심사 의견을 반영해 초안을 수정해 줘" |
| **Academic Paper Reviewer** v1.11.1 | 모의 동료 심사를 진행합니다(Journal-Fit Reviewer + 동적 리뷰어 3명 + Devil's Advocate). 6개 모드를 제공합니다. | "이 논문을 심사해 줘" |
| **SR-Screener** v1.0.0 | 검색 결과를 선정 기준에 따라 선별합니다. 전체 선별에서는 두 명의 AI 리뷰어가 각 문헌을 독립적으로 판정합니다. 한쪽은 포함하고 다른 쪽은 제외하려 할 때는 기본적으로 세 번째 리뷰어가 최종 판정합니다. 빠른(quick) 모드에서는 리뷰어 한 명만 참여합니다. 8개 모드를 제공합니다. | "내 연구 계획서를 문헌 선별 프로토콜로 만들어 줘" |
| **Academic Pipeline** v3.24.7 | 아래의 전체 단계를 순서대로 실행하며, 각 단계마다 사용자의 확인을 받습니다. | "완성된 연구 논문을 한 편 쓰고 싶어" |

```text
연구 → 집필 → 무결성 검사 → 심사 → 수정 → 재심사 → 재수정 → 최종 무결성 검사 → 마무리 → 과정 요약
```

수정 단계의 진행 여부는 심사 판정에 따라 달라지며, 과정 요약은 선택 사항입니다.

Academic Paper는 번체 중국어, 영어 또는 두 언어 모두로 초안을 작성하며, 한 언어만 지정하지 않으면 초록을 두 언어로 함께 작성합니다. Deep Research의 소크라테스식 모드와 Academic Paper의 기획(plan) 모드는 다른 언어도 지원합니다. 한국어로 요청했을 때 스킬이 자동으로 실행되지 않으면 명령어를 사용하거나 스킬 이름을 직접 언급하십시오. ARS는 APA 7(기본값), Chicago, MLA, IEEE, Vancouver 인용 양식을 지원하며, Markdown, DOCX (가능한 경우 Pandoc 경유), LaTeX, PDF 형식으로 출력합니다. 각 모드별 요청 문구는 [ARS 사용법](docs/USAGE.md)(영어)에서 확인할 수 있습니다.

15,000단어 분량의 논문으로 전체 파이프라인을 실행할 경우, 2026년 12월 정가 기준(캐시 할인 적용 전)으로 모델에 따라 약 US$2.80에서 US$7 정도의 비용이 드는 것으로 추정됩니다. 실제 비용은 이보다 더 높을 수 있습니다. 세부 내역과 권장 설정은 [성능 및 비용](docs/PERFORMANCE.md)에 정리되어 있습니다.

ARS는 실험을 직접 수행하지 않습니다. 논문에 실험이 필요하다면 연구 단계를 마친 뒤 잠시 멈추고, 연계 도구인 [Experiment Agent](https://github.com/Imbad0202/experiment-agent)를 사용하거나 직접 실험을 진행하십시오. 그다음 실험 결과와 기록을 가져온 뒤 집필 단계를 시작하면 됩니다([진행 방법](docs/USAGE.md#companion-experiment-agent)). ARS는 실험 자체를 검증하는 것이 아니라, 사용자가 보고한 결과와 본문의 주장이 일치하는지를 확인합니다.

## ARS가 알려 줄 수 없는 것

ARS는 원고와 사용자가 보고한 연구 과정을 점검합니다. 인용 문헌이 실제로 존재하는지, 출처가 주장을 뒷받침하는지, 그리고 보고된 방법·결과·그림·표가 서로 일치하는지를 확인합니다. 일부 점검은 표본 추출이나 AI의 판단에 의존합니다. 주장이 인용 출처에 의해 실제로 뒷받침되는지 판정하는 보다 정밀한 감사 기능(기본적으로 인용이 100건을 넘으면 표본을 추출하여 검사)은 기본적으로 꺼져 있으며, 이를 수행하는 AI 판정기는 보정되지 않았습니다. 이 기능을 켜면 근거가 부족하다고 판정된 주장이 있을 때 최종 파일 생성이 차단됩니다. 기능을 켜려면 [설치 가이드](docs/SETUP.md#optional-environment-flags-v351)의 안내에 따라 `ARS_CLAIM_AUDIT=1`을 설정하십시오.

- **연구가 실제로 수행되었음을 증명하지 않습니다.** ARS는 연구 절차가 실제로 실행되었는지, 원자료가 진본인지, 결과가 재현되는지를 입증하지 **않습니다**. 앞뒤가 일관되게 꾸며진 조작 데이터도 검사를 통과할 수 있습니다. 자세한 범위는 [검증의 경계 전문](POSITIONING.md#integrity-checks-and-the-empirical-work-boundary)을 참조하십시오.
- **심사 의견이 틀릴 수 있습니다.** AI 심사자는 원고를 잘못 이해할 수 있으며, 쉽게 양보하거나 저자와 같은 맹점을 공유할 수도 있습니다. 전체 심사에서는 두 명의 심사자가 추천한 문헌의 실재 여부를 ARS가 조회하고, 지적된 약점이 실제 원고와 부합하는지 AI가 대조합니다. 그러나 추천된 문헌이 논문에 적절한지는 확인하지 않으며, 두 점검 모두 정확도가 측정되지 않았습니다. 심사 의견을 반영하기 전에 반드시 직접 확인하십시오. 현재 실제 심사 결과는 여전히 `NOT_CALIBRATED` 상태입니다. 이를 학술지의 게재 판정 예측으로 받아들이지 마십시오.
- **규칙은 지침일 뿐 보장이 아닙니다.** 규칙의 대부분은 AI가 따르는 프롬프트이며, 그중 상당수는 실제 효과가 측정되지 않았습니다.
- **문헌 선별 판정은 보조 자료입니다.** 최종 수치를 보고하기 전에 연구팀이 직접 검증해야 합니다.

ARS는 Claude 위에서 동작하며 공개 학술 데이터베이스에서 인용 정보를 조회합니다. 타사 모델을 이용한 교차 점검은 선택 사항이며, 사용자가 직접 설정하고 동의한 경우에만 실행됩니다. ARS 자체 스크립트가 어떤 데이터를 전송하고 저장하는지, 그리고 각 기능을 끄는 방법은 [데이터 흐름](docs/DATA_FLOWS.md)에서 확인할 수 있습니다. 알려진 위험 목록은 [위험 등록부](docs/RISK_REGISTER.md)에, 설치 환경별 보호 장치 작동 여부는 [제어 기능 가용성](docs/CONTROL_AVAILABILITY.md)에 정리되어 있습니다.

## 출력 예시

[실제 실행 결과 파일](examples/showcase/)에서 [최종 논문](examples/showcase/full_paper_apa7.pdf), 심사 보고서, 무결성 보고서를 확인할 수 있습니다.

이 결과물은 2026년 3월에 초기 버전으로 생성한 것이므로 현재 성능을 대표하지 않으며, 동시에 도구의 한계도 보여 줍니다. 세 차례의 무결성 검사를 거친 뒤에도 [별도 감사](examples/showcase/post_publication_audit_2026-03-09.pdf)에서 최종 참고문헌 68건 중 21건에 문제가 있는 것으로 확인되었습니다. 현재 버전의 검사 기능은 이 논문을 대상으로 성능을 측정하지 않았습니다.

이 논문에 Claude (Anthropic)가 저자로 기재된 것은 해당 실험에서 연구자가 그렇게 요청했기 때문입니다. Anthropic의 공식 출판물이 아니며, ARS는 저자 자격을 주장하지 않습니다.

## 추가 문서

- **작동 방식:** [아키텍처](docs/ARCHITECTURE.md), [전체 모드 목록](MODE_REGISTRY.md), [적용 범위와 포지셔닝](POSITIONING.md)
- **해설 글:** [Academic Writing Shouldn't Be a Solo Act](https://open.substack.com/pub/edwardwu223235/p/academic-writing-shouldnt-be-a-solo?r=4dczl&utm_medium=ios)(전체 워크스루, 영어), [중국어판](https://open.substack.com/pub/edwardwu223235/p/ai?r=4dczl&utm_medium=ios)
- **프로젝트 안내:** [거버넌스](GOVERNANCE.md), [보안 정책](SECURITY.md), [기여 안내](CONTRIBUTING.md)

## 변경 이력

최근 세 차례의 릴리스 내용입니다. 전체 이력은 [CHANGELOG.md](CHANGELOG.md)(영어)에 있습니다. 이전 버전(v3.21.2 이하)의 한국어 요약은 [변경 이력 보관본](docs/changelog-archive/ko-KR.md)에 저장되어 있습니다.

### v3.24.7 (2026-12-22)

**Python이 필요한 기능을 사용하신다면 PyYAML을 직접 업데이트하십시오.** 6.0.5 미만 버전에는 보안 취약점(CVE-2026-142207)이 있습니다. ARS를 업데이트해도 PyYAML은 자동으로 업데이트되지 않으며, 스크립트가 구버전에 대한 경고를 띄우지도 않습니다. 터미널에서 `python3 -m pip install --upgrade "PyYAML>=6.0.5"`를 실행하십시오(Python 3.10 이상 필요). 이번 릴리스에서는 여러 인용 양식의 인용 검사 오류를 수정하고, Zotero, Obsidian, Covidence 가져오기 기능도 복구했습니다. 다시 가져오기를 실행하면 일부 인용 키(citation key)가 바뀔 수 있으므로, 이를 인용한 초안을 반드시 확인하십시오.

### v3.24.6 (2026-12-13)

사용자가 제공한 DOI 목록에 대해 논문 철회 여부를 확인하는 선택 기능을 추가했습니다. 이 검사는 해당 DOI를 OpenAlex와 Crossref로 전송합니다. 심사 도중에는 먼저 목록을 보여 준 뒤 실행 여부를 묻습니다. 릴리스 시점에는 실제 조회가 아닌 가상 데이터로만 테스트되었습니다. Google이 Gemini 4 Argon을 종료함에 따라 교차 모델 검사의 권장 Google 모델이 Gemini 4 Neon으로 변경되었습니다. 이 선택은 측정된 정확도가 아니라 비용과 속도를 바탕으로 한 임시 결정입니다. 기존 설정에 여전히 Argon이 지정되어 있다면 ARS는 단일 모델로만 검사를 진행합니다.

### v3.24.5 (2026-11-26)

Academic Paper의 `full` 모드에서 자체 수정 라운드 도중 인용이 변경되면 인용 검사를 다시 수행합니다. 채팅으로 직접 요청한 수정 사항은 이 대상에 포함되지 않습니다. Deep Research의 1차 출처 조회 규칙도 강화되어, 사소한 서식 차이를 제외한 동일한 제목과 제1저자의 성(姓)이 모두 일치해야 합니다. 또한 사용자가 지정한 주장의 배경이 되는 전제를 최대 4개까지 점검하도록 요청할 수 있습니다. 전제 점검은 주장 자체의 진위를 판정하지 않으며(주장 자체는 별도의 교차 점검을 거칩니다), 복잡한 주장에서는 일부 전제를 놓칠 수 있습니다. 근거가 전혀 없는 경우에도 요약문에는 필요한 전제가 모두 성립한다고 표시될 수 있으므로, 개별 점검 결과를 반드시 직접 읽으십시오.

## 기여자

**Cheng-I Wu**(吳政宜)가 개발하고 유지보수합니다. 스킬, 번역, 오류 수정, 아이디어를 기여해 주신 분들은 [CONTRIBUTORS.md](CONTRIBUTORS.md)에 기록되어 있습니다.

## 라이선스

[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). 출처를 표시하면 비상업적 목적으로 ARS를 공유하고 수정할 수 있습니다.

```text
Based on Academic Research Skills by Cheng-I Wu
https://github.com/Imbad0202/academic-research-skills
```
