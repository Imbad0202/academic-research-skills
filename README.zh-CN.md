# Academic Research Skills for Claude Code

[![Version](https://img.shields.io/badge/version-v3.24.6-blue)](https://github.com/Imbad0202/academic-research-skills/releases/tag/v3.24.6)
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.20696614-blue)](https://doi.org/10.5281/zenodo.20696614)
[![License: CC BY-NC 4.0](https://img.shields.io/badge/license-CC%20BY--NC%204.0-lightgrey)](https://creativecommons.org/licenses/by-nc/4.0/)
[![Sponsor](https://img.shields.io/badge/sponsor-Buy%20Me%20a%20Coffee-orange?logo=buy-me-a-coffee)](https://buymeacoffee.com/crucify020v)

[English](README.md) | [繁體中文版](README.zh-TW.md) | [日本語版](README.ja-JP.md) | [한국어](README.ko-KR.md) | [Español](README.es-ES.md) | [Português](README.pt-BR.md)

一套完整的学术研究 Claude Code 技能包，涵盖从研究到论文出版的全流程。

**30 秒安装**（Claude Code CLI / VS Code / JetBrains，v3.7.0+）：

```text
/plugin marketplace add Imbad0202/academic-research-skills
/plugin install academic-research-skills
```

安装后运行 `/ars-plan`，ARS 会用苏格拉底式对话帮你规划章节结构。需要前置条件或传统 symlink 安装，请看 [快速安装](#快速安装)。

> **AI 是你的副驾驶，不是机长。** 它可以起草文字，full mode 甚至会起草整篇论文；但决定权在你，pipeline 每个阶段都会停下来等你确认。它处理繁琐工作（搜文献、排格式、验数据、查逻辑一致性），让你专注在真正需要思考的事上：定义问题、选择方法、解读数据意义、决定「我认为」后面要接什么。作者是你，提交的每一个主张都由你负责。
>
> 和 humanizer 不同，这个工具不是帮你隐藏使用 AI 协作的事实，而是帮你把关文章质量。风格校准会从你过去的文章中学习你的声音，写作质量检查会识别让文字读起来像机器生成的模式。目标是质量，不是掩饰。

### 为什么选「人机协作」而不是「全自动」？

Lu 等人（2026，*Nature* 651:914-919）发表的 **The AI Scientist** 是第一个端到端全自动的 AI 研究系统，其生成的论文通过 ICLR 2025 workshop 的盲审（评分 6.33/10，workshop 平均 4.87）。他们自己的 Limitations 段落也列出了这类系统会遇到的结构性失败模式：实现错误、幻觉实验结果、取巧特征依赖、实现错误被包装成「意外发现」、方法论伪造、框架锁定、引用幻觉。

ARS 建立在这个前提上：**人类研究者 + AI 的组合，比纯自动或纯人工更能避开这些失败模式**。Stage 2.5 与 Stage 4.5 学术诚信闸门运行 7 类阻断式检查清单（见 [`academic-pipeline/references/ai_research_failure_modes.md`](academic-pipeline/references/ai_research_failure_modes.md)），reviewer 也提供 opt-in 的 calibration mode 用用户提供的 gold set 测量 FNR/FPR。

[**Zhao 等人**](https://arxiv.org/abs/2605.07723)（2026-05）盘点了 arXiv、bioRxiv、SSRN、PMC 上 250 万篇论文中的 1.11 亿条引用，保守估计 2025 年单年就有 146,932 条幻觉引用，并观察到 2024 年中是上升的拐点；bioRxiv-to-PMC 这条配对的「预印本进入正式发表版本」幻觉存活率达 85.3%。他们把「真实引用被用来支撑被引文献其实没有提出的主张」描述为当前未解的问题。ARS v3.7.1 为来源 provenance 加上 trust-chain frontmatter，v3.7.3 为未来的 claim-level 审计铺设 locator 基础设施（三层引用 anchor），并在引用阶段呈现 advisory 风险信号（ARS 内部把这条 claim-faithfulness 缺口标记为「L3」，此为 ARS 的用词，不是论文的用词）。v3.7.x 的设计动机来自 Zhao 等人的 corpus-scale 发现；ARS 本身的 corpus-scale 评估仍是未来工作。

v3.8 补上 L3 缺口的另一半。v3.7.3 让每一条引用都带 locator anchor，v3.8 在这个基础上加一道 opt-in 审计（`ARS_CLAIM_AUDIT=1`）：获取每个 anchor 指向的原始文本，判断论文里的 claim 是否真有被该引用支撑。五类新的 HIGH-WARN annotation（claim-not-supported、negative-constraint-violation、fabricated-reference、anchorless、constraint-violation-uncited）会在 formatter terminal hard gate 直接阻止输出。Calibration runner 随 release 附一组 25 条的合成 gold set，采用 FNR<0.15、FPR<0.10 双阈值。随附的测试使用直接返回标准答案的替身裁判，所以它验证的是工具本身，不是真正的 AI 裁判；目前还没有真实裁判的 calibration 结果，正式放大投入要等这份证据（v3.8 spec §5）。

v3.3 的灵感来自 [**PaperOrchestra**](https://arxiv.org/abs/2604.05018)（Song, Song, Pfister & Yoon, 2026, Google）：Semantic Scholar API 验证、反泄露协议、VLM 图表验证、修订轨迹追踪。ARS 当前以分类式、证据锚定的准则轨迹实现最后一项，不计算分数差。

---

## 架构与 pipeline

**👉 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)** — 完整 pipeline 视图：流程图、阶段 × 维度矩阵、数据访问流、skill 依赖图、质量闸门、模式清单。

这份架构文档取代了原本散在 README 各处的 pipeline 描述。关于「哪个阶段跑什么」的所有信息都集中在一个地方。

## 快速安装

**前置条件**

- [Claude Code](https://docs.claude.com/en/docs/claude-code/setup)（建议最新版；plugin packaging 需要近期版本）
- 已导出 `ANTHROPIC_API_KEY`，或在第一次运行 `claude` 时设置
- *选用：* Pandoc 用于 DOCX 输出，tectonic + 思源宋体 TC 用于 APA 7.0 PDF（纯 Markdown 输出不需要这两者）

**Plugin 安装（v3.7.0+，推荐）：**

```text
/plugin marketplace add Imbad0202/academic-research-skills
/plugin install academic-research-skills
```

**验证可用：** 运行 `/ars-plan` 并描述你正在写的论文，ARS 会用苏格拉底式对话帮你规划章节结构。如果想做单次测试，可以运行 `/ars-lit-review "你的主题"`。

**👉 [docs/SETUP.md](docs/SETUP.md)** — 完整指南：安装 Claude Code、设置 API key、选用的 Pandoc/tectonic（DOCX/PDF）、跨模型验证（`ARS_CROSS_MODEL`）、六种安装方式，编号与该指南一致（Method 0 Plugin（Claude Code／claude.ai／Claude Desktop）、Method 1 项目 skills（含安装到 `~/.claude/skills/` 的全局做法）、Method 2 作为独立项目 repo clone、Method 3 Claude Cowork（桌面版）、Method 4 claude.ai（网页版）Project、Method 5 Claude Science 导入，其中包含 Claude Science 应用导入的说明）。

> **你的安装渠道实际启用哪些控制机制？** 可用性因安装渠道而异，请查逐渠道对照表：[docs/CONTROL_AVAILABILITY.md](docs/CONTROL_AVAILABILITY.md)（英文）。

**👉 [docs/DATA_FLOWS.md](docs/DATA_FLOWS.md)** — 哪些数据会离开你的电脑（书目 resolver、可选且需明确同意的跨模型调用、更新检查）、本地缓存存什么与存多久、每条路径怎么关闭。（英文）

**用过独立版 Claude Science 应用？** Anthropic 将于 2026 年 12 月 16 日（Enterprise 为 2027 年 1 月 8 日）结束该应用的访问。Claude Science 会在 Claude 里继续提供。如果你曾在应用里从 GitHub 导入 ARS 的 skill，可以选择在 [claude.ai/move-claude-science](https://claude.ai/move-claude-science) 把它们搬过去。在 Team 与 Enterprise，可能需要管理员允许，你的组织也可能还不能使用。Anthropic 的[迁移 FAQ](https://claude.com/docs/claude-science/migration-faq) 把 GitHub 导入列在会搬过去的自定义 skill 里。搬过去的 skill 保留原本的指示，可能处于关闭状态。ARS 没有测试过这次迁移，也没有测试过 ARS 能否在 Claude 里的 Claude Science 加载或运行。要在 claude.ai 或 Claude Desktop 新装，请用 [docs/SETUP.md](docs/SETUP.md) Method 0 的账号 marketplace。细节见 Method 5。

**使用 Pi？** 运行 `pi install git:github.com/Imbad0202/academic-research-skills` 安装仓库内的社区维护 wrapper。它继续以原始 ARS 内容为准，并记录 Pi 在编排和 hooks 方面的限制。详见 [`pi/README.md`](pi/README.md)。

**用 Codex CLI？** 请安装姐妹版：[`Imbad0202/academic-research-skills-codex`](https://github.com/Imbad0202/academic-research-skills-codex)。同一套 workflow 内容，Codex 原生打包为单一 `$academic-research-suite` skill，提供 `ars-*` 别名。

## 性能与费用

**👉 [docs/PERFORMANCE.md](docs/PERFORMANCE.md)** — 各模式 token 预算、完整 pipeline 估算（一篇 15k 字论文，按 2026-09 牌价约 US$3–7，未计 cache 折扣），以及建议的 Claude Code 设置（Auto 模式；Agent Team 选用）。

## 使用指南与文章

- [学术写作不该是一个人的事：一套开源 AI 协作工具如何改变研究者的工作流](https://open.substack.com/pub/edwardwu223235/p/ai?r=4dczl&utm_medium=ios) — 完整使用指南（繁体中文）
- [Academic Writing Shouldn't Be a Solo Act](https://open.substack.com/pub/edwardwu223235/p/academic-writing-shouldnt-be-a-solo?r=4dczl&utm_medium=ios) — Full pipeline walkthrough (English)

---

## 功能特色一览

- **Deep Research** — 13 个 Agent 的研究团队，支持苏格拉底引导、PRISMA 系统性回顾、意图检测、对话健康度监控、可选跨模型 DA、Semantic Scholar API 验证。
- **Academic Paper** — 12 个 Agent 的论文撰写团队，含风格校准、写作质量检查、LaTeX 输出强化、可视化、修订教练、引用格式转换、反泄露协议、VLM 图表验证。
- **Academic Paper Reviewer** — 7 个 Agent 的多视角同行评审，采用逐准则、证据锚定的叙事判断（Journal-Fit Reviewer + 3 位动态审查者 + 魔鬼代言人），含让步门槛协议、攻击强度保持、可选跨模型 DA critique / calibration、R&R 追溯矩阵、只读约束。目前 live review 一律为 `NOT_CALIBRATED`；完整 calibration 只产生有界候选 profile，尚未接入 live review。
- **Academic Pipeline** — 10 阶段全流程调度器，含自适应 checkpoint、主张验证、材料护照、可选 `repro_lock`、可选跨模型学术诚信验证、中途强化机制，以及逐项准则的叙事退步检查（typed trajectory 尚未实现）。
- **SR-Screener** — 系统综述、范围综述与快速综述的研究筛选，按用户确认的筛选规则执行：两位盲审 AI 审查者加第三位裁决者、按固定顺序的排除代码、不预设任何决定、可续跑的批次、质量检查（种子研究、近似排除复查、kappa 与 PABAK）、PRISMA 2020 数字、EndNote/Zotero RIS 分组，以及交给 `academic-paper` 的 `literature_corpus[]`。AI 的决定只是辅助，最终由研究团队核查。
- **数据访问层级标注**（v3.3.2+）— 每个 skill 声明 `data_access_level`（`raw` / `redacted` / `verified_only`），由 `scripts/check_data_access_level.py` 强制执行。设计灵感来自 Anthropic 的 automated-w2s-researcher（2026）。详见 [`shared/ground_truth_isolation_pattern.md`](shared/ground_truth_isolation_pattern.md)。
- **任务类型标注**（v3.3.2+）— 每个 skill 声明 `task_type`（`open-ended` 或 `outcome-gradable`）。目前 ARS 所有 skills 皆为 `open-ended`。
- **Benchmark 报告 Schema**（v3.3.5+）— JSON Schema + lint script，要求诚实的 benchmark 比较报告。详见 [`shared/benchmark_report_pattern.md`](shared/benchmark_report_pattern.md)。
- **Artifact 可复现性 Lockfile**（v3.3.5+）— Material Passport 添加可选 `repro_lock` 子区块。**是配置文档化，不是重播保证** — LLM 输出不是逐字节可复现。详见 [`shared/artifact_reproducibility_pattern.md`](shared/artifact_reproducibility_pattern.md)。
- **实验来源凭证登录**（#260）— Material Passport 可选的 `experiment_provenance[]` 记录研究者在**外部**跑过的实验（ARS 从不执行实验），论文主张通过 `claim_intent_manifest.planned_experiment_ids[]` 与之 join。诚信 gate（Stage 2.5/4.5）逐条比对实验支撑型主张与登录凭证 — `ALIGNED` / `OVERSTATED` / `NOT_SUPPORTED_BY_PROVENANCE` / `PROVENANCE_INSUFFICIENT` — **但不判定实验本身是否正确**。fail-closed 的 `experiment_intake_declaration` 让「有没有跑实验」成为 Stage 1 明确决定。详见 [`shared/handoff_schemas.md`](shared/handoff_schemas.md)。

**诚信与验证边界：**ARS 检查的是论文与所报告的研究过程，包括引用是否存在、主张与来源是否一致、所述方法、已登记实验结果与论文主张的一致性、图表忠实度，以及报告／流程／提交包的一致性；部分检查采用抽样或由 LLM 判断。ARS **不能**证明程序确实执行、原始数据真实，或结果可复现；如果捏造内容被前后一致地报告，仍可能通过这些检查。详见 [POSITIONING.md〈Integrity checks and the empirical-work boundary〉](POSITIONING.md#integrity-checks-and-the-empirical-work-boundary)。

---

## 实际产出展示

查看一次完整 pipeline 运行的实际产出，包含**同行评审报告、学术诚信验证报告、完稿论文**：

> **这是 2026 年 3 月的记录，不代表现在的表现。** 这次运行（2026-03-07 至 03-08）使用的是 academic-pipeline v2.3，当时 ARS 还没有在 v3.3 加入 Semantic Scholar 核对，也还没有在 v3.11 加入确定性的四索引引用闸门。这里的数字描述的是那个版本，现行闸门还没有在这篇论文上测量过。作者栏写 Claude（Anthropic），是因为研究者在这次实验中这样要求。这篇论文不是 Anthropic 的出版物；ARS 的定位是工具不取代研究者，也不主张作者身份（见 [POSITIONING.md](POSITIONING.md#what-this-is-not)）。

**[浏览所有 pipeline 产出 →](examples/showcase/)**

| 产出物 | 说明 |
|---|---|
| [完稿论文（英文）](examples/showcase/full_paper_apa7.pdf) | APA 7.0 格式，LaTeX 编译 |
| [完稿论文（中文）](examples/showcase/full_paper_zh_apa7.pdf) | 中文版，APA 7.0 |
| [学术诚信报告 — 审稿前](examples/showcase/integrity_report_stage2.5.pdf) | Stage 2.5：标出 15 条有问题的引用（8 条书目错误、6–8 条疑似虚构）+ 3 个统计错误 |
| [学术诚信报告 — 最终](examples/showcase/integrity_report_stage4.5.pdf) | Stage 4.5：确认零回归 |
| [同行评审第一轮](examples/showcase/stage3_review_report.pdf) | Journal-Fit Reviewer + 3 审查者 + 魔鬼代言人 |
| [再审](examples/showcase/stage3prime_rereview_report.pdf) | 修订后验证审查 |
| [同行评审第二轮](examples/showcase/stage3_review_report_r2.pdf) | 跟踪审查 |
| [回复审查意见](examples/showcase/response_to_reviewers_r2.pdf) | 逐点回复 |
| [出版后审计报告](examples/showcase/post_publication_audit_2026-03-09.pdf) | 另行用 Claude Code + WebSearch 审计全部引用：经过 3 轮学术诚信审查后，最后 68 条引用中仍有 21 条有问题 |

---

## 搭配工具：Experiment Agent

如果你的研究需要在写作前做实验（代码或人工研究），[Experiment Agent](https://github.com/Imbad0202/experiment-agent) 技能填补 ARS Stage 1（研究）和 Stage 2（写作）之间的空缺。

```
ARS Stage 1 研究      →  RQ Brief + Methodology Blueprint
        ↓
  experiment-agent     →  运行/管理实验 → 验证结果
        ↓
ARS Stage 2 写作      →  用验证过的实验结果撰写论文
```

**功能**：执行代码实验（Python、R 等）并实时监控、管理人工研究 protocol 与 IRB 伦理审查、11 种统计谬误检测、可复现性验证。

**搭配使用方式**：ARS pipeline 完成 Stage 1 后暂停，在另一个 experiment-agent session 中执行实验，完成后将结果（含 Material Passport）带回 ARS Stage 2。ARS 不需要任何修改。详见 [experiment-agent README](https://github.com/Imbad0202/experiment-agent)。

---

## 使用方式

### 快速开始

```
# 启动完整研究 pipeline
你: "我想做一篇关于 AI 对高等教育质量保障影响的研究论文"

# 苏格拉底引导模式
你: "引导我研究 AI 在教育评估中的应用"

# 引导式论文撰写
你: "引导我写一篇关于少子化影响的论文"

# 审查现有论文
你: "帮我审查这篇论文"（接着提供论文）

# 查看 pipeline 进度
你: "进度" 或 "status"
```

### 个别 Skill 使用

#### Deep Research（深度研究，8 种模式）

```
"研究 AI 对高等教育的影响"                    → full mode（完整研究）
"给我一份 X 的快速摘要"                       → quick mode（快速简报）
"帮我做 X 的系统性文献回顾，含 PRISMA"        → systematic-review mode
"引导我研究 X"                                → socratic mode（苏格拉底引导）
"帮我核查这些说法"                            → fact-check mode（事实核查）
"帮我做文献回顾"                              → lit-review mode（文献回顾）
"审查这篇论文的研究质量"                      → review mode（论文审查）
```

#### Academic Paper（学术论文撰写，11 种模式）

```
"帮我写一篇论文"                              → full mode（完整撰写）
"引导我写论文"                                → plan mode（引导规划）
"先帮我搭论文大纲"                            → outline-only mode（只做大纲）
"我有初稿，这是审稿意见"                      → revision mode（修订）
"帮我整理这些审稿意见成修订路线图"            → revision-coach mode
"帮我写这篇的摘要"                            → abstract-only mode（摘要）
"把这批数据写成文献回顾论文"                  → lit-review mode（文献回顾论文）
"转换成 LaTeX" / "引用格式转 IEEE"            → format-convert mode（格式转换）
"检查引用格式"                                → citation-check mode（引用检查）
"帮我生成 NeurIPS 的 AI 使用声明"             → disclosure mode（AI 使用声明）
"请根据审稿意见，逐条检查我的回复草稿"        → rebuttal-audit mode
```

#### Academic Paper Reviewer（论文审查，6 种模式）

```
"审查这篇论文"                                → full mode（Journal-Fit Reviewer + R1/R2/R3 + 魔鬼代言人）
"快速评估这篇论文"                            → quick mode（快速评估）
"引导我改进这篇论文"                          → guided mode（引导改进）
"检查研究方法"                                → methodology-focus mode（方法论聚焦）
"验收修订"                                    → re-review mode（再审验收）
"用我的 gold set 校准 reviewer"               → calibration mode（校准）
```

#### Academic Pipeline（全流程调度器）

```
"我想做一篇完整的研究论文"                    → 从 Stage 1 开始完整 pipeline
"我已经有论文，帮我审查"                      → 从 Stage 2.5 进入（先做学术诚信审查）
"我收到审稿意见了"                            → 从 Stage 4 进入
```

> Pipeline 结束时自动产出 **Stage 6：过程记录** — 含论文创建过程记录与 6 维度协作质量评估（1–100 分）。

#### SR-Screener（研究筛选，8 种模式）

```
"把我的计划书转成筛选规则"                    → protocol mode
"这篇摘要符合我的综述纳入条件吗？"            → quick mode（单一审查者初筛）
"先用种子研究试跑筛选"                        → pilot mode
"筛选这些数据库导出文件"                      → ta-screen mode
"筛选晋级记录的全文"                          → ft-screen mode
"裁决我 Rayyan 导出文件中的冲突"              → adjudicate mode
"帮我复查排除的记录"                          → audit mode
"给我这次筛选的 PRISMA 数字"                  → report mode
```

### 支持语言

- **繁体中文** — 用户以中文对话时默认使用
- **English** — 用户以英文对话时默认使用
- 学术论文自动产出双语摘要（中文 + English）

> **使用其他语言？** 苏格拉底模式（deep-research）和 Plan 模式（academic-paper）采用**意图匹配**启动 — 检测你的请求含义，而非比对特定关键字。这代表它们**支持任何语言**，无需额外设置。
>
> 不过，一般的 `Trigger Keywords` 区块（决定 skill 是否被启动）仍以英文和繁体中文为主。如果你发现 skill 在你的语言下触发不稳定，可以在各 `SKILL.md` 的 `### Trigger Keywords` 区块中加入你的语言的关键字，提高匹配信心。

### 支持引用格式

- APA 7.0（默认，含中文引用规则）
- Chicago（Notes & Author-Date）
- MLA
- IEEE
- Vancouver

### 支持论文结构

- IMRaD（实证研究）
- 主题式文献回顾
- 理论分析
- 个案研究
- 政策简报
- 研讨会论文

---

## Skill 详细信息

各 agent 的职责与各阶段产出物现已移至 [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)。版本号保留在此以维持 release metadata 集中管理。

### Deep Research (v2.12.1)

13 个 Agent 的研究团队。模式：full、quick、review、lit-review、three-way-scan、fact-check、socratic、systematic-review。完整 agent 名单与产出物：见 ARCHITECTURE.md §3。

### Academic Paper (v3.3.1)

12 个 Agent 的论文撰写 pipeline。模式：full、plan、outline-only、revision、revision-coach、abstract-only、lit-review、format-convert、citation-check、disclosure、rebuttal-audit。输出：MD + DOCX（Pandoc 可用时）+ LaTeX（APA 7.0 `apa7` class / IEEE / Chicago）→ tectonic 编译 PDF。完整 agent 名单与各 phase 职责：见 ARCHITECTURE.md §3。

### Academic Paper Reviewer (v1.11.1)

7 个 Agent 的多视角审查，采用 **逐准则、证据锚定的叙事判断**。模式：full、re-review、quick、methodology-focus、guided、calibration。目前 live review 与 Schema 6 package 一律为 `NOT_CALIBRATED`；完整 calibration 可产生有界候选 profile，但尚未接入 live review。不得以固定总分映射接受、小修、大修或退稿。第一轮审查面板 vs. 契约治理再审调度的分界：见 ARCHITECTURE.md §3 Stage 3 / Stage 3'。

### Academic Pipeline (v3.24.6)

10 阶段调度器，含学术诚信验证、两阶段审查、苏格拉底指导、协作质量评估。Pipeline 规则（由 agent 按流程遵守，不是运行时保证）：每个阶段都需用户确认 checkpoint；学术诚信验证（Stage 2.5 + 4.5）为 MANDATORY 且没有不留记录的绕过路径（所有覆写都须记录用户理由、供 Stage 6 使用）；R&R 追溯矩阵（Schema 11）把每一项审查意见对应到作者的修订主张，并记录复审是否验证通过。v3.4 添加 Compliance Agent（PRISMA-trAIce + RAISE）于 Stage 2.5 / 4.5。v3.5 添加 **协作深度观察员**（`collaboration_depth_agent`，仅咨询性质、永不阻挡流程）于每一次 FULL/SLIM checkpoint 与 pipeline 完成时。MANDATORY 学术诚信闸门（2.5 / 4.5）明确跳过观察员，避免稀释合规检查。理论基础：Wang & Zhang (2026), IJETHE 23:11。逐阶段矩阵（agent、产出物、闸门）：见 ARCHITECTURE.md §3。

### SR-Screener (v1.0.0)

4 个 agent 的研究筛选，位于 `deep-research`（问题、计划书、检索）与 `academic-paper`（撰写综述）之间。模式：protocol、quick、pilot、ta-screen、ft-screen、adjudicate、audit、report。两位盲审的审查者 subagent（只能用 Read 与 Grep）按用户确认的筛选规则审每一条记录，第三位审查者裁决"晋级 vs. 排除"的冲突；只用标准库的 Python 脚本负责解析 RIS / PubMed .nbib / Web of Science / CSV 导出文件、去重、分批、合并，并产出筛选记录表、RIS 分组、PRISMA 2020 数字、含 `[TO COMPLETE]` 字段的方法段草稿，以及 `literature_corpus[]` 文件。Agent 遵守的规则（不是运行时保证）：用户确认筛选规则前不筛任何记录、失败的调用不会被当成默认"排除"、数字发表前由研究团队核查决定。详见 [`sr-screener/SKILL.md`](sr-screener/SKILL.md)。

---

## v3.0 优化：我们发现了 AI 的哪些结构性限制

在使用 ARS 撰写一篇关于 AI 与高等教育的反思文章时，我们遇到了三个结构性问题：

1. **框架锁定**：AI 在给定框架内越来越精致，但无法质疑框架本身
2. **谄媚倾向**：每次挑战魔鬼代言人的攻击，它都让步得太快
3. **意图检测错误**：苏格拉底模式在用户仍在探索时就急着收敛

### 改了什么

- **魔鬼代言人让步门槛**：反驳必须评分 1-5，≥4 才允许让步。不允许连续让步。框架锁定检测。
- **苏格拉底意图检测**：检测用户是「探索型」还是「目标型」。探索型模式停用自动收敛。
- **对话健康度指针**：每 5 轮后台自检，检测持续同意、回避冲突、过早收敛。
- **跨模型验证**：设置 `ARS_CROSS_MODEL` 激活第二 AI 模型独立审查。详见 [docs/SETUP.md](docs/SETUP.md)。
- **AI 自我反思报告**：Pipeline 结束后自动产出 AI 行为自评。

这些优化不能完全解决 AI 的结构性限制——它们让限制变得可见、可追踪、可被人类介入。

---

## 授权条款

本作品采用 [CC-BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) 授权。

**你可以自由：**
- 分享 — 复制并分发本作品
- 改编 — 重混、转换、以本作品为基础进行创作

**但须遵守以下条件：**
- **署名** — 你必须给予适当署名
- **非商业性** — 你不得将本作品用于商业目的

**署名格式：**
```
Based on Academic Research Skills by Cheng-I Wu
https://github.com/Imbad0202/academic-research-skills
```

---

## 贡献者

**吴政宜** (Cheng-I Wu) — 作者与维护者

**[aspi6246](https://github.com/aspi6246)** — 贡献者。v3.1 优化灵感来自 [Claude-Code-Skills-for-Academics](https://github.com/aspi6246/Claude-Code-Skills-for-Academics)：只读约束模式、Anti-Pattern 作为一等公民设计、认知框架方法（教「如何思考」而非只有步骤）、精简 skill 体量理念。

**[mchesbro1](https://github.com/mchesbro1)** — 贡献者。最初提出并撰写了 IS Basket of 8 期刊清单（[Issue #5](https://github.com/Imbad0202/academic-research-skills/issues/5)）。

**[cloudenochcsis](https://github.com/cloudenochcsis)** — 贡献者。将 IS 章节从 *Basket of 8* 扩充为完整的 *Senior Scholars' Basket of 11*，补上 *Decision Support Systems*、*Information & Management*、*Information and Organization*（[Issue #7](https://github.com/Imbad0202/academic-research-skills/issues/7)、[PR #8](https://github.com/Imbad0202/academic-research-skills/pull/8)）。数据源：[AIS Senior Scholars' List of Premier Journals](https://aisnet.org/research/seniorscholarsbasket/)。

**[eltociear](https://github.com/eltociear)**（Ikko Eltociear Ashimine）— 贡献者。翻译了日文版 README（[`README.ja-JP.md`](README.ja-JP.md)）（[PR #161](https://github.com/Imbad0202/academic-research-skills/pull/161)）。

**[xpfo-go](https://github.com/xpfo-go)**（xpfo）— 贡献者。翻译了简体中文版 README（[`README.zh-CN.md`](README.zh-CN.md)）（[PR #181](https://github.com/Imbad0202/academic-research-skills/pull/181)）。

**[ktao732084-arch](https://github.com/ktao732084-arch)** — 贡献者。扩展了 `academic-paper` 披露系统，新增九个医学出版政策目标、按目标收集必需事实的流程，以及 fail-closed 的独立披露渲染（[Issue #596](https://github.com/Imbad0202/academic-research-skills/issues/596)、[PR #599](https://github.com/Imbad0202/academic-research-skills/pull/599)）；扩充 EQUATOR 临床报告参考，加入 CARE、STARD 和 TRIPOD+AI 的精简指引，以及 fail-closed 的研究设计路由流程（[Issue #594](https://github.com/Imbad0202/academic-research-skills/issues/594)、[PR #601](https://github.com/Imbad0202/academic-research-skills/pull/601)）；并设计及贡献独立的中文文献解析器、API 协议和合成传输 fixture 测试套件（[Issue #595](https://github.com/Imbad0202/academic-research-skills/issues/595)、[PR #600](https://github.com/Imbad0202/academic-research-skills/pull/600)）。

---

## 更新纪录

这里只列最近三个版本。完整更新记录在英文版 [CHANGELOG.md](CHANGELOG.md)。到 v3.21.2 为止的简体中文版本摘要已冻结存放于 [docs/changelog-archive/zh-CN.md](docs/changelog-archive/zh-CN.md)，之后不再更新。

### v3.24.6（2026-12-13）— Argon 停用前改为推荐 Gemini 4 Neon、针对 DOI 列表的可选撤稿核查，以及写作代理的比例规则

> **模型更新、引用解析器、formatter 与审稿修复，一项可选核查，以及给写作代理的一条比例规则与两项写作质量提醒；没有新 skill 或模式，提示层的改动未经测量：** Gemini 4 Neon 取代 Gemini 4 Argon，成为推荐的 Google 跨模型核查模型，因为 Google 在 2026-12-15 停用 `gemini-4-argon`，之后会把它的请求转给 `gemini-4-carbon`，并按 Carbon 的费率计费。Neon 仍是暂定，没有跑过 smoke 或 bakeoff；选它是看成本与延迟，不是看已证实的核查准确度。ARS 不会以 `gemini-4-argon` 发送任何请求：仍配置它的环境会退回单模型核查（#1235）。panel-claim 审计的 Google 评审也改用 Neon，Neon 的结果尚未评分（#1219）。GPT-6.3 Astra 取代 GPT-6.2 Astra，成为推荐的 OpenAI 模型 id。它在 ChatGPT 订阅的引用传输上有入门 smoke 通过记录，API 路径的 smoke 与 Promotion Bakeoff 都没有运行记录，所以在两种传输上仍是暂定，ARS 也尚未审阅它的 system card（#1263）。`scripts/check_manuscript_retractions.py check --list <file>` 在 OpenAlex 与 Crossref 查询时，只查用户自己写入列表文件的 DOI，并把撤稿、有争议与恢复的 DOI 列为 Editorial Decision Letter 的参考附件。审稿时，用户会先看到核查将发送的 DOI（`--dry-run`），再决定何时运行。它不读取稿件，用合成测试数据验证过、没有实际联网运行过，也不声称对审稿质量有任何效果（#1108、#1140）。报告与论文写作代理只在来源本身报告了比例，或来源的计数显示分母是句子所指的整个群体、分子恰好计入其中符合条件的所有成员时，才写出比例。正文需要一个来源无法支持的比例时，改为报告来源给出的数字，并加上 `[MATERIAL GAP: ...]`（#1244）。Writing Quality Check 的 §D 新增两项不阻断的提醒：相邻陈述之间没有说明的关系，以及对这篇论文不起作用的段落（#1246）。#1244 论证地图工作的两组 held-out 题集已建立：论证依赖题集（#1247、#1251）与重心和衔接题集（#1244），尚无任何受测者运行过。修稿 token 审计现在能发现紧接在 `≤`、`≥`、`≈` 或 `≠` 之后的数字正负号变化，但紧接在 ASCII 的 `<` 或 `>` 之后仍发现不了；像 `x≤-1, y≥1` 改为 `x≤1, y≥-1` 这种对调，用两种读法分别检查都发现不了变化，仍会报告为未改变（#1244）。Pi 封装把 `sr-screener` 纳为第五个 skill，用一批合成数据完整运行过一次，各审稿者在各自的 Pi 进程中运行；同一个 Pi session 内派发 subagent 尚未测试，没有隔离的 subagent 时只适用 `quick` 模式（#1223、#1224）。OpenAlex、Crossref 与 Semantic Scholar 收到能解析为 JSON、但不是对象的 HTTP 200 响应，或缺少记录字段的 DOI 响应时，报告为不可用，而不是查无结果；404 仍算查无结果（#1184 第 2–4 项与第 19–21 项）。完全标题比对把排版用的破折号或引号，当作它所代表的 ASCII 标点（#1201）。formatter 根据生成的 LaTeX 选择 PDF 的参考文献后端；在 `full` 模式中，LaTeX 与 PDF 输出会保留未引用的条目；修正 MLA 9、IEEE、Vancouver 与 Chicago Notes-Bibliography 中期刊论文与图书的年份位置；在 IEEE 与 Vancouver 之间转换时保留参考文献编号，除非编号没有按首次出现的顺序排列；APA 7 的 LaTeX 输出只在论文含有中日韩文字时才加载 `xeCJK`（#1187、#1192、#1193、#1194、#1198）。这些 formatter 规则属于提示层。E4 与 Devil's Advocate 审稿提示、作者信检查器、委员会来函门槛、来源核查、run ledger、Windows 上的审稿契约检查、write-scope guard 启动器、Pipeline Stage 5、审稿小组 provenance 载体、CI manifest lint 与顶级期刊参考资料的其他变更，以及删除七个无人使用的辅助函数，详见 [CHANGELOG](CHANGELOG.md) 的 3.24.6 条目（#1195、#1209、#1210、#1215、#1123、#1141、#1137、#1142、#1229、#1211、#1204、#1025、#1130、#1184、#1222、#1208、#1231）。

### v3.24.5（2026-11-26）— 修稿后重新核查引用、Tier 0 改用完全相符的标题规则，以及检查用户指定主张的前提

> **引用、来源核查与 formatter 修复，加上一个用户要求才会执行的新步骤；没有新 skill 或模式，提示层的改动未经测量：**在 `academic-paper` `full` 模式中，Phase 6 的修稿轮次或 Option A 修改只要新增、删除或改动了引用或参考文献条目，Phase 7 前就会重新核查引用，formatter 改用重新核查后的稿件与参考文献列表（#1071）。用户在修稿轮次以外、在对话中要求的引用修改不在此范围，记录在 #1145。formatter 会保留已报告的不一致所要求保留的引用或参考文献条目，但保留的条目仍须符合目标格式；确切的例外规则见 CHANGELOG 条目（#1152、#1155、#1161）。这些引用与 formatter 规则属于提示层。Tier 0 提示只在规范化后的标题完全相同时，才接受标题搜索或 DOI 找到的结果，并另外要求第一作者姓氏相符（#1146）。作者比对，以及 DOI 结果的完全标题比对，都属于提示层；脚本没有为这两项比对修改。OpenAlex、Crossref 与 arXiv 的协议文档现在说明同一条标题搜索的完全标题规则（#1148）。Semantic Scholar、OpenAlex 与 Crossref 的 DOI 查询，以及 arXiv ID 查询，任一方标题规范化后为空字符串，就不采用该结果（#1163、#1166）。针对受查 DOI 的 Crossref 撤稿与恢复通知，最新时间相同时，无论输入顺序都返回 `disputed`（#1150）。日期粗略到无法排出先后的 Crossref 撤稿与恢复通知返回 `disputed`；只有年份或年月的通知日期，也不再作为确切的通知日期报告（#1154、#1170）。OpenAlex、Crossref 与 arXiv 在收到状态行之前请求就失败，或状态行格式错误时，抛出原有的 unavailable 错误；Semantic Scholar 收到格式错误的状态行后，同一批次不再发送请求（#1181）。参考文献标题为 null 或规范化后为空时，OpenAlex、Crossref 与 arXiv 不做标题搜索（#1171、#1177、#1180）。formatter 的词数（word count）变化达到 1% 以上时会触发逐节比对，变化本身不再判定不通过（#1162）。formatter 的 Vancouver 文中引用编号使用圆括号，IEEE 使用方括号；只有在盲审版本中，完整性检查才允许按 Author Information 步骤删除全部作者信息；输入的作者名单已经截短、又无法取得必须列出的姓名时，formatter 不自行补上，而是提出内容问题（#1172）。这些 formatter 规则属于提示层。用户要求检查某个主张的前提时，`source_verification_agent` 会列出一到四个前提，逐一对照通过 Reference Existence Verification 的来源并标记结果；它不判定主张成立与否，属于提示层的单一 agent 评估（#1128、#1133）。条件超过四个的主张可能拆分不完整，而且不会标示拆分不完整；没有任何前提被标为必要时，`Reading` 可能写出所有必要前提都成立，即使没有任何前提获得支持；没有支持的前提仍会被标出，整个主张也仍要经过两个独立来源的交叉核查。较小的修复：Phase 6 的审查输入写明每一轮审的是哪份稿件（#1136）；Phase 6a 的 lint 指示允许 #684 的 pointer authority（#1143）；两处委员会来函的指引改为与 Activation gate 一致（#1123、#1132）；`timeline_extraction_agent` 不再引用不存在的检查（#1129）；resume 或 compaction 之后，SessionStart 公告改用 plugin agent 当前的名称（#1168）；arXiv 协议文档写明，没有 arXiv ID 的引用会跳过 arXiv resolver（#1178）。README 列出给 DeepSeek Harness（DSH）用的姊妹发行版，它没有移植 Claude Code hooks，ARS 维护者也没有审计或运行它的代码（#1126）；三份翻译版 README 补上 `rebuttal-audit` 示例（#1176）。

### v3.24.4（2026-11-19）— 委员会来函变体只限研究伦理审查、未达共识门槛的意见进入 roadmap 与信件，以及 GPT-6.2 Astra 成为推荐的 OpenAI 核查模型

> **审查、revision-coach、跨模型核查与 Windows 修复；没有新 skill 或模式，提示层的改动未经测量：**`revision-coach` 的委员会来函变体现在只处理一种意见：研究涉及人类参与者、其数据或其生物样本，而由对该研究有正式审查权的机构，在正式的研究伦理审查或人类受试者保护审查中提出的意见。教练采用这个变体前，回复开头先引用用户指名该机构的原话；用户自己的发言没有指名时，教练会先问是哪个机构、在什么审查中提出（#907）。预先登记的 eval 运行用的是这些规则较早的文字，最终规则还没在 plugin eval 中运行过，重测记录在 #1122。这道关卡的已知限制（例如用户指名了机构、但审查性质不明）列在 #1123。信件新增 Below the Consensus Bar 一节，列出第一轮中四位非 DA 审查者有两位提出且无冲突、或只有一位提出的意见；`revision-roadmap/1.1` 给这些意见 `CORROBORATED` 与 `SINGLE-REVIEWER` 两个等级，`revision-roadmap/1.0` 的 roadmap 仍可读取，但无法记录这两个值（#1100）。Devil's Advocate 会把核心主张所依赖、却没有支持的前提列为一条 issue row；单一审查者的意见也出现在 DA 的 issue row 时，synthesizer 会加上标记，这个标记不会提高该意见的等级，也不代表有独立判断（#1098）。`reviewer_full` contract 的摘要值改变，所以旧摘要值下的 seeded-defect 运行结果不能直接比较。领域分析者会指出由哪个审查席位检查稿件假设谁受益、谁承担代价，或写 `Seat: none` 并说明缺口（#1098）。领域审查者以稿件标明的日期判断文献覆盖；稿件没有标明日期、以及文献可能晚于稿件时怎么处理，CHANGELOG 条目有说明（#1107 的一部分）。GPT-6.2 Astra 成为暂定的跨模型核查模型，也是推荐的 OpenAI id；它只在 ChatGPT 订阅的引文核查传输上通过入门冒烟测试，没有 Promotion Bakeoff 记录，GPT-6.2 的 system card 也还没为 ARS 审计。在 Responses API 路径上，`openai_effort_guard.sh` 会在请求发出前拒绝它的 `none`、`minimal` 与 `ultra` 推理强度。五个不跟随 symlink 的文件读取器在 Windows 上不再直接失败；inquiry branch ledger 在无法打开目录时会跳过目录 fsync，所以在 Windows 上 rename 后立刻崩溃，可能丢失新的目录项（#1092）。Windows 路径是尽力而为、不是原子操作，不会检查路径上的每一层目录（信任哪些目录见 CHANGELOG 条目），检查到的 reparse point 一律拒绝（包括云同步的占位文件），而且只在其他主机上以模拟方式测试，没有在 Windows 上实际运行过。inquiry branch ledger alpha 仍拒绝在 Windows 上运行；引用中含冒号的 binding manifest 现在在任何平台上都无法通过验证。Chicago、MLA、IEEE 与 Vancouver 格式的论文，`citation_compliance_agent` 在完整修正上线前报告问题、不自动修正，部分报告仍可能有误（#1093）。`academic-paper` `full` 修稿循环的每种结束方式现在都有一个明确的下一步（#1087），修稿 token 检查遇到很长的一串大写字母或数字不再卡住（#1088），MLA 9th 转换会保留条目已有的 DOI（#1095）。跨模型核查的文档、注释，以及核查模型提示中的 `NOT_FOUND` 定义，现在写的是检查实际显示的结果（#1111、#1113、#1114、#1116）；审查示例也展示了 Coverage 与 Stakeholder Coverage 规则（#1085）。
