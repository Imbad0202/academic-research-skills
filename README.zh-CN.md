# Academic Research Skills for Claude Code

[![Version](https://img.shields.io/badge/version-v3.24.7-blue)](https://github.com/Imbad0202/academic-research-skills/releases/tag/v3.24.7)
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.20696614-blue)](https://doi.org/10.5281/zenodo.20696614)
[![License: CC BY-NC 4.0](https://img.shields.io/badge/license-CC%20BY--NC%204.0-lightgrey)](https://creativecommons.org/licenses/by-nc/4.0/)
[![Sponsor](https://img.shields.io/badge/sponsor-Buy%20Me%20a%20Coffee-orange?logo=buy-me-a-coffee)](https://buymeacoffee.com/crucify020v)

[English](README.md) | [繁體中文版](README.zh-TW.md) | [日本語版](README.ja-JP.md) | [한국어](README.ko-KR.md) | [Español](README.es-ES.md) | [Português](README.pt-BR.md) | [Bahasa Indonesia](README.id-ID.md)

ARS 是一套包含五个 Claude Code skill 的工具集，协助您完成学术论文的研究、撰写、评审与修订。

> **AI 是您的副驾驶，而不是机长。** 它负责繁琐的执行工作：查找参考文献、规范引用格式，以及核对数据与论证是否一致。研究问题由您界定，研究方法由您选定，“本文认为”之后的内容也由您决定。

- **由您决策。** 整个流程设计为在每个阶段暂停，等待您的确认。您选择问题与方法，您阐释研究结果，您也对提交的每一项主张负责。
- **它会自查。** 完整流程包含两次学术诚信核查，一次在评审前，一次在定稿前，且规则禁止跳过任何一次。如果核查未通过，由您决定如何处理，您的决定也会被记录下来。
- **它会反驳您。** 魔鬼代言人会质疑您的论证，并被要求在没有证据时不得让步。在您修订后，复审会逐条对照审稿意见，检查您所述的修改是否真正落实到了稿件中。
- **它会说明自身局限。** 采信任何结果之前，请先阅读 [ARS 无法告诉您的事](#ars-无法告诉您的事)。

ARS 不会帮您掩盖使用 AI 的事实。它可以根据您提供的范文学习您的行文风格，标出读起来像机器生成的语句，并能按照目标期刊或会议的政策起草 AI 使用声明。[ARS 的设计理念](docs/DESIGN_RATIONALE.md)（英文）介绍了这些设计背后的研究依据。

## 安装

打开 Claude Code（CLI、VS Code 或 JetBrains），输入以下两条命令：

```text
/plugin marketplace add Imbad0202/academic-research-skills
/plugin install academic-research-skills
```

接着运行 `/ars-plan`，并描述您正在撰写的论文。ARS 会开启引导式对话，协助您规划各章节结构。

您需要安装较新版本的 [Claude Code](https://docs.claude.com/en/docs/claude-code/setup)，完成基本配置并登录。这样就足以输出 Markdown 文档。其余组件均为可选：如需输出 Word 文件，可安装 Pandoc；如需生成 PDF，可安装 tectonic 等 LaTeX 引擎及相应字体；如需使用修订模式、快速模式以外的文献筛选、部分自动核查（例如检索审稿人推荐的参考文献）、少数扩展命令，以及限制特定 Agent 仅能写入指定文件的安全防护机制，则需要安装 Python。[安装指南](docs/SETUP.md)（英文）涵盖了以上各项及其他安装方式。

| 使用平台 | 操作方式 |
|---|---|
| claude.ai 或 Claude Desktop（付费方案） | 将本仓库添加为 plugin marketplace，再从中安装 `academic-research-skills`（[操作步骤](docs/SETUP.md#install-from-claudeai-or-claude-desktop-account-marketplace)）。在普通对话中，这些 skill 可以运行，但自动安全防护（hooks）和 plugin agents 不会运行。 |
| Codex CLI | 安装 [Codex 版本](https://github.com/Imbad0202/academic-research-skills-codex)。 |
| Pi | 安装社区维护的 [Pi wrapper](pi/README.md)，安装前请先阅读其功能限制。 |
| DeepSeek Harness 及其他平台 | 请见 [THIRD_PARTY.md](THIRD_PARTY.md)。本项目维护者不对这些移植版本背书，也未审计其代码。DeepSeek 移植版本不包含自动安全防护。 |
| 独立版 Claude Science 应用 | 该应用现已关闭，仅 Enterprise 版例外（将于 2027 年 1 月 8 日关闭）。[Method 5](docs/SETUP.md#method-5-claude-science-import-v3140) 说明了如何迁移曾导入其中的 skill。ARS 未测试过该迁移流程，也未测试这些 skill 能否在 Claude 内置的 Claude Science 中运行。 |

## 功能一览

您可以单独使用某一个 skill，也可以运行完整流程。只需用自然语言说明需求，ARS 就会自动选择合适的 skill 与模式；如果需求不够明确，它会先向您确认。如果启动了错误的 skill，可以直接输入命令，例如 `/ars-reviewer` 或 `/ars-revision`。

| Skill | 主要功能 | 您可以这样说 |
|---|---|---|
| **Deep Research** v2.12.1 | 检索并核查文献来源，协助您凝练研究问题。共 8 种模式，包括文献综述、系统综述与事实核查。 | “引导我研究 X 主题”或“引用前评估这篇文献” |
| **Academic Paper** v3.3.1 | 规划大纲、撰写并修订论文、检查引用以及转换文档格式。共 11 种模式。 | “引导我写一篇论文”或“根据这些审稿意见修改我的初稿” |
| **Academic Paper Reviewer** v1.11.1 | 模拟同行评审（Journal-Fit Reviewer + 3 位动态审查者 + 魔鬼代言人）。共 6 种模式。 | “评审这篇论文” |
| **SR-Screener** v1.0.0 | 按您设定的纳入与排除标准筛选检索结果。完整筛选模式下，由两位 AI 审查者分别独立判断每条记录；若一方建议纳入、另一方建议排除，默认由第三位审查者裁决。快速模式仅使用一位审查者。共 8 种模式。 | “把我的研究计划转成筛选方案” |
| **Academic Pipeline** v3.24.7 | 按下方完整路径运行，并在每个阶段征求您的确认。 | “我想写一篇完整的研究论文” |

```text
研究 → 撰写 → 学术诚信核查 → 评审 → 修订 → 复审 → 再修订 → 最终学术诚信核查 → 定稿 → 过程摘要
```

是否进入修订阶段取决于评审结论，过程摘要为可选项。

Academic Paper 支持以繁体中文、英文或中英双语起草论文；除非您只指定一种语言，否则会自动撰写双语摘要。Deep Research 的苏格拉底引导模式与 Academic Paper 的规划模式也支持其他语言。如果用您的母语提出请求未能触发对应 skill，请改用命令或直接写明 skill 名称。ARS 支持 APA 7（默认）、Chicago、MLA、IEEE 与 Vancouver 五种引用格式，并支持输出 Markdown、DOCX（Pandoc 可用时）、LaTeX 与 PDF。[使用指南](docs/USAGE.md)（英文）列出了每种模式的常用指令与说法。

以一篇 15,000 个英文单词的论文为例，按 2026 年 12 月的官方标价估算，跑完一次完整流程的费用约为 US$2.80 至 US$7（视所选模型而定，未计入缓存折扣）。实际费用可能会更高。详情与推荐配置见 [性能与费用](docs/PERFORMANCE.md)。

ARS 从不执行实验。如果您的论文需要实验，请在研究阶段结束后暂停，使用配套的 [Experiment Agent](https://github.com/Imbad0202/experiment-agent) 或自行完成实验，并在开始撰写前带回结果与记录（[操作方法](docs/USAGE.md#companion-experiment-agent)）。ARS 仅依据您报告的结果来核对您的主张，而不会检验实验本身。

## ARS 无法告诉您的事

ARS 只核查您的稿件和您所报告的过程：包括参考文献是否真实存在、文献来源是否支持相应主张，以及文中报告的方法、结果与图表是否前后一致。部分核查采用抽样方式或依赖 AI 判断。更全面的主张审计（逐条比对主张与所引文献，超过 100 条引用时默认抽样）默认关闭，且其 AI 评判模块尚未经过校准。开启后，凡被判定为缺乏支撑的主张，都会阻止生成最终文件。如需开启，请按照[安装指南](docs/SETUP.md#optional-environment-flags-v351)的说明设置 `ARS_CLAIM_AUDIT=1`。

- **它不能证明研究确实发生过。** ARS 并**不能**证实实验或调研步骤实际执行过、原始数据真实可靠，或研究结果可以复现。只要编造的内容在报告中前后一致，仍可能通过核查。完整边界说明见[定位与边界](POSITIONING.md#integrity-checks-and-the-empirical-work-boundary)。
- **评审意见可能会出错。** AI 审稿人可能误读您的稿件，也可能轻易让步，或与作者存在同样的盲区。在完整评审中，ARS 会检索其中两位审稿人推荐的文献是否存在，并由另一项 AI 核查比对审稿指出的缺陷与您的稿件内容。但系统不会判断推荐文献是否切题，且这两项核查的准确率目前均未经测量。采纳任何一条意见前，请务必自行核实。当前的实际评审仍处于 `NOT_CALIBRATED` 状态，请勿将其视为对期刊审稿结果的预测。
- **规则只是指令，并非保证。** 大多数规则本质上是供 AI 遵循的提示指令，其中许多规则的实际效果尚未经过测量。
- **筛选结果仅作辅助。** 在正式报告任何筛选数据之前，仍须由您的综述团队进行复核。

ARS 运行在 Claude 之上，并通过公开学术数据库检索文献。由其他公司模型执行的核查均为可选项，仅在您完成配置并明确同意后才会运行。[数据流向说明](docs/DATA_FLOWS.md)（英文）详述了 ARS 自带脚本会发送与存储哪些数据，以及如何关闭各项功能。[风险登记表](docs/RISK_REGISTER.md)列出了已知风险，[控制机制可用性](docs/CONTROL_AVAILABILITY.md)则说明了您的安装方式实际启用了哪些安全防护。

## 输出示例

[查看一次实际运行的完整文件](examples/showcase/)，其中包括[最终论文](examples/showcase/full_paper_apa7.pdf)、评审报告和学术诚信核查报告。

该示例生成于 2026 年 3 月，使用的是早期版本，因此不能代表当前性能，同时也直观反映了系统的局限。即便经过了三轮学术诚信核查，[一项独立审计](examples/showcase/post_publication_audit_2026-03-09.pdf)仍在最终的 68 条参考文献中发现了 21 条存在问题。当前版本的核查机制尚未在这篇论文上进行过实测。

该论文将 Claude (Anthropic) 列为作者，是研究者在该次实验中的明确要求。该文并非 Anthropic 的官方出版物，ARS 亦不主张任何署名权。

## 更多文档

- **工作原理：** [系统架构](docs/ARCHITECTURE.md)、[全部模式清单](MODE_REGISTRY.md)与[适用范围与定位](POSITIONING.md)
- **导读文章：** [Academic Writing Shouldn't Be a Solo Act](https://open.substack.com/pub/edwardwu223235/p/academic-writing-shouldnt-be-a-solo?r=4dczl&utm_medium=ios)（英文完整导览），另有[中文版](https://open.substack.com/pub/edwardwu223235/p/ai?r=4dczl&utm_medium=ios)
- **项目信息：** [项目治理](GOVERNANCE.md)、[安全政策](SECURITY.md)与[参与贡献](CONTRIBUTING.md)

## 更新纪录

以下为最近三个版本。完整更新历史见 [CHANGELOG.md](CHANGELOG.md)（英文）。较旧版本（v3.21.2 及更早）的简体中文摘要保存在 [归档文件](docs/changelog-archive/zh-CN.md)。

### v3.24.7（2026-12-22）

**如果您使用了需要 Python 的功能，请自行更新 PyYAML。** 6.0.5 之前的版本存在安全漏洞（CVE-2026-142207）。更新 ARS 并不会同时更新 PyYAML，相关脚本也不会对旧版本发出警告。请在终端中运行 `python3 -m pip install --upgrade "PyYAML>=6.0.5"`（需要 Python 3.10 及以上版本）。本版本还修正了多种引用格式的引用核查，并修复了 Zotero、Obsidian 与 Covidence 的导入问题。重新导入时部分引用键（citation key）可能会发生变化，请检查引用了这些条目的文稿。

### v3.24.6（2026-12-13）

新增可选的撤稿核查功能，用于检查您提供的 DOI 列表。核查时会将这些 DOI 发送至 OpenAlex 与 Crossref。在评审过程中，系统会先向您展示列表，再由您决定是否运行。发布时该功能仅在虚构数据上测试过，尚未经过真实在线检索测试。由于 Google 已停用 Gemini 4 Argon，跨模型核查的推荐 Google 模型现调整为 Gemini 4 Neon。这一选择为暂行方案，主要基于成本与速度，而非实测准确率。如果您的配置中仍指定 Argon，ARS 将只使用单一模型进行核查。

### v3.24.5（2026-11-26）

当 Academic Paper 的 `full` 模式在其自身修订轮次中改动引用时，会重新核查引用。您在对话中直接要求进行的修改不在覆盖范围内。按照规则，Deep Research 的首次文献检索现要求标题除细微格式差异外完全一致，且第一作者姓氏一致。您还可以要求 ARS 对指定主张背后的最多四项前提进行核查。前提核查不会评判主张本身（主张本身仍会接受单独的交叉核查），也可能遗漏复杂主张的部分前提。请逐条阅读核查结果，因为即便没有任何前提获得支撑，摘要仍可能显示所有必要前提均成立。

## 贡献者

本项目由 **Cheng-I Wu**（吳政宜）创建并维护。[CONTRIBUTORS.md](CONTRIBUTORS.md) 列出了贡献 skill、翻译、修复与构想的各位协作者。

## 许可协议

[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)。只要注明出处，您可以在非商业用途下共享和改编 ARS：

```text
Based on Academic Research Skills by Cheng-I Wu
https://github.com/Imbad0202/academic-research-skills
```
