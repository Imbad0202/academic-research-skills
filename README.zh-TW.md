# Academic Research Skills for Claude Code

[![Version](https://img.shields.io/badge/version-v3.24.7-blue)](https://github.com/Imbad0202/academic-research-skills/releases/tag/v3.24.7)
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.20696614-blue)](https://doi.org/10.5281/zenodo.20696614)
[![License: CC BY-NC 4.0](https://img.shields.io/badge/license-CC%20BY--NC%204.0-lightgrey)](https://creativecommons.org/licenses/by-nc/4.0/)
[![Sponsor](https://img.shields.io/badge/sponsor-Buy%20Me%20a%20Coffee-orange?logo=buy-me-a-coffee)](https://buymeacoffee.com/crucify020v)

[English](README.md) | [简体中文版](README.zh-CN.md) | [日本語版](README.ja-JP.md) | [한국어](README.ko-KR.md) | [Español](README.es-ES.md) | [Português](README.pt-BR.md) | [Bahasa Indonesia](README.id-ID.md)

ARS 由五個 Claude Code skill 組成，協助你進行研究、撰寫論文、審查與修訂。

> **AI 是你的副駕駛，不是機長。** 繁瑣的工作交給它，例如找文獻、整理引用格式、核對數字與論證是否一致。界定問題、選擇方法，以及「我認為」後面要接什麼，都由你決定。

- **由你決定。** 流程設計要求每個階段都暫停，等你確認。研究問題、研究方法與結果詮釋都由你定奪，送出的每一項主張也由你負責。
- **檢查自己的產出。** 完整流程包含兩次誠信檢查，一次在審查前，一次在定稿前。依規則，若要略過任一次，都必須留下理由。
- **會提出質疑。** 魔鬼代言人會挑戰你的論點；依規則，在沒有證據時不得讓步。修訂後，複審會逐項核對審查意見，確認你所說的修改是否已寫進稿件。
- **明確說明查不到什麼。** 採用結果前，請先閱讀[ARS 不能告訴你什麼](#ars-不能告訴你什麼)。

ARS 不會幫你隱瞞使用 AI。它能從你提供的文章學習你的行文語氣，標出讀起來像機器寫的句子，也能依投稿對象草擬 AI 使用聲明。這些做法背後的研究，請見[ARS 為什麼這樣設計](docs/DESIGN_RATIONALE.zh-TW.md)。

## 安裝

開啟 Claude Code（CLI、VS Code 或 JetBrains），在其中輸入這兩行指令：

```text
/plugin marketplace add Imbad0202/academic-research-skills
/plugin install academic-research-skills
```

安裝完成後，執行 `/ars-plan` 並說明你正在撰寫的論文，ARS 會透過對話引導你規劃章節。

使用前，請先準備較新版本的 [Claude Code](https://docs.claude.com/en/docs/claude-code/setup) 並完成設定與登入，即可輸出 Markdown。其他工具皆為選用：輸出 Word 檔需要 Pandoc；輸出 PDF 需要 tectonic，含中文、日文或韓文時還需要字型；至於正式的文獻篩選、少數額外指令，以及限制部分代理程式可寫入檔案範圍的防護，則需要 Python。這些工具與其他安裝方式，請參考[安裝指南](docs/SETUP.zh-TW.md)。

| 使用平台 | 做法 |
|---|---|
| claude.ai 或 Claude Desktop（付費方案） | 將這個 repository 加為 plugin 市集，再從市集安裝 `academic-research-skills`（[步驟](docs/SETUP.zh-TW.md#從-claudeai-或-claude-desktop-安裝帳號市集)）。在一般對話中仍可使用 skill，但自動防護（hook）與 plugin 代理程式不會執行。 |
| Codex CLI | 安裝 [Codex 版](https://github.com/Imbad0202/academic-research-skills-codex)。 |
| Pi | 安裝社群維護的 [Pi 版](pi/README.md)，安裝前請先閱讀其限制。 |
| DeepSeek Harness 與其他平台 | 請見 [THIRD_PARTY.md](THIRD_PARTY.md)（英文）。維護者不為這些版本背書，也未稽核其程式碼。DeepSeek 版不包含自動防護。 |
| 獨立版 Claude Science 應用程式 | 已停止服務，Enterprise 至 2027 年 1 月 8 日為止。[安裝指南的方法五](docs/SETUP.zh-TW.md)說明如何搬移先前匯入的 skill。ARS 尚未測試過搬移，也不確定搬移後的 skill 能否在 Claude 內的 Claude Science 執行。 |

## 包含哪些功能

你可以單獨使用任一個 skill，也可以執行完整流程。只要用日常語句說出需求，ARS 就會選擇合適的 skill 與模式。若啟動的功能不符需求，可以改用指令，例如 `/ars-reviewer` 或 `/ars-revision`。

| Skill | 功能說明 | 可以這樣說 |
|---|---|---|
| **Deep Research** v2.12.1 | 蒐集資料、查核來源，並協助釐清研究問題。共 8 種模式，包括文獻回顧、系統性回顧與事實查核。 | 「引導我研究 X」 |
| **Academic Paper** v3.3.1 | 規劃、起草與修訂論文，也能檢查引用並轉換格式。共 11 種模式。 | 「引導我寫論文」或「我有初稿，這是審稿意見」 |
| **Academic Paper Reviewer** v1.11.1 | 模擬同儕審查（Journal-Fit Reviewer + 3 位動態審查者 + 魔鬼代言人）。共 6 種模式。 | 「審查這篇論文」 |
| **SR-Screener** v1.0.0 | 依你的納入與排除條件篩選檢索結果。正式篩選由兩位 AI 審查者各自判讀每一筆紀錄，意見分歧時由第三位裁決；快速模式則只有一位審查者。共 8 種模式。 | 「把我的計畫書轉成篩選規則」 |
| **Academic Pipeline** v3.24.7 | 執行下方的完整流程，並在每個階段請你確認。 | 「我想做一篇完整的研究論文」 |

```text
研究 → 撰寫 → 誠信檢查 → 審查 → 修訂 → 複審 → 再修訂 → 最終誠信檢查 → 定稿 → 過程紀錄
```

ARS 可使用繁體中文或英文撰寫，並提供雙語摘要。Deep Research 的蘇格拉底模式與 Academic Paper 的規劃模式也接受其他語言。若用你的語言提出需求時沒有啟動 skill，請改用指令。引用格式支援 APA 7（預設）、Chicago、MLA、IEEE 與 Vancouver；輸出格式包含 Markdown、DOCX（Pandoc 可用時）、LaTeX 與 PDF。各模式的常用說法，請見[使用方式](docs/USAGE.zh-TW.md)。

若以一篇約 15,000 個英文單字的論文執行完整流程，依 2026 年 12 月牌價，估計約需 2.80 至 7 美元，未計入快取折扣，實際金額視所選模型而定。細節與建議設定，請見[效能與費用](docs/PERFORMANCE.zh-TW.md)。

ARS 不會執行實驗。若論文需要實驗，請在研究階段結束後暫停，可搭配 [Experiment Agent](https://github.com/Imbad0202/experiment-agent) 或自行完成，再於開始撰寫前帶回結果（[做法](docs/USAGE.zh-TW.md#搭配工具experiment-agent)）。ARS 會核對論文陳述與你回報的結果是否一致，但不會判斷實驗本身是否正確。

## ARS 不能告訴你什麼

ARS 檢查的對象是稿件內容與你回報的研究過程，包括引用是否存在、來源是否支持論文陳述，以及所述方法、結果與圖表是否一致。部分檢查僅採抽樣，或由 AI 判斷。另有一項更完整的稽核，會逐條讀取論文陳述所引用的來源。這項稽核預設關閉，負責判定的 AI 也尚未經過校準。若要開啟，請依[安裝指南](docs/SETUP.zh-TW.md#選用環境變數v351)設定 `ARS_CLAIM_AUDIT=1`。

- **不能證明研究確實做過。** ARS **不能**證明程序確實執行、原始資料真實，或結果可以重現。捏造的內容只要前後一致，仍可能通過檢查。詳見[完整的檢查範圍](POSITIONING.md#integrity-checks-and-the-empirical-work-boundary)（英文）。
- **審查意見可能有錯。** AI 審查者可能誤讀稿件，也可能太快讓步，或與撰寫的 AI 有相同的盲點。ARS 會查詢推薦的文獻是否存在，並把審查提出的缺點拿回稿件核對，但不檢查文獻是否適合，這些檢查的準確度也尚未量測。採納意見前，請自行確認。目前實際執行的審查仍為 `NOT_CALIBRATED`（未經校準），也就是還沒有人量測過它們的正確率，請勿視為期刊決定的預測。
- **規則是指示，而非保證。** 多數規則是提供給 AI 遵守的提示文字，其中許多尚未量測過效果。
- **篩選結果僅供輔助。** 發表數字前，須由你的研究團隊查核。

你的部分文字與引用資料可能會離開你的電腦。只有在你完成設定，並在每次對話中同意之後，才會使用其他公司的模型進行檢查。[資料流向](docs/DATA_FLOWS.md)說明會送出哪些內容、送到哪裡、哪些資料存在你的電腦，以及如何關閉。[風險登錄表](docs/RISK_REGISTER.md)列出已知風險，[控制機制對照表](docs/CONTROL_AVAILABILITY.md)則說明你採用的安裝方式具備哪些防護。以上三份文件皆為英文。

## 實際產出

你可以[查看一次實際執行的檔案](examples/showcase/)，內容包含[完稿論文](examples/showcase/full_paper_zh_apa7.pdf)、審查報告與誠信報告。

這次執行於 2026 年 3 月以早期版本完成，不代表目前版本的表現。這份範例也呈現了工具的限制：經過三輪誠信檢查後，[另一次稽核](examples/showcase/post_publication_audit_2026-03-09.pdf)仍在最後 68 筆引用中發現 21 筆有問題。現行檢查機制尚未在這篇論文上量測過。

這篇論文將 Claude（Anthropic）列為作者，是因為研究者在該次實驗中如此要求。這並非 Anthropic 的出版品，ARS 也不主張作者身分。

## 更多文件

- **運作方式：** [架構](docs/ARCHITECTURE.md)、[所有模式](MODE_REGISTRY.md)、[定位與範圍](POSITIONING.md)（英文）
- **導讀文章：** [學術寫作不該是一個人的事](https://open.substack.com/pub/edwardwu223235/p/ai?r=4dczl&utm_medium=ios)，另有[英文版](https://open.substack.com/pub/edwardwu223235/p/academic-writing-shouldnt-be-a-solo?r=4dczl&utm_medium=ios)
- **專案資訊：** [治理方式](GOVERNANCE.md)、[資安](SECURITY.md)、[如何貢獻](CONTRIBUTING.md)（英文）

## 更新紀錄

此處僅列出最近三個版本，完整紀錄請見 [CHANGELOG.md](CHANGELOG.md)（英文）。v3.21.2 以前的中文摘要，則保存在[封存檔](docs/changelog-archive/zh-TW.md)。

### v3.24.7（2026-12-22）

**若你會用到需要 Python 的功能，請自行更新 PyYAML。** 6.0.5 之前的版本存在資安漏洞（CVE-2026-142207）。更新 ARS 不會一併更新 PyYAML，腳本也不會提醒你版本過舊。請在終端機執行 `python3 -m pip install --upgrade "PyYAML>=6.0.5"`（需要 Python 3.10 以上）。本版也修正多種格式的引用檢查，以及 Zotero、Obsidian 與 Covidence 的匯入問題。重新匯入後，部分引用鍵可能會變動，請檢查用到這些引用鍵的草稿。

### v3.24.6（2026-12-13）

新增選用的撤稿查核功能，可檢查你列出的 DOI。發布時只用合成資料測試過，還沒有實際連線查詢。由於 Google 已停用 Gemini 4 Argon，跨模型檢查建議使用的 Google 模型已改為 Gemini 4 Neon。這項暫定選擇依據的是成本與速度，而非已量測的準確度。若設定中仍填寫 Argon，ARS 只會以單一模型進行檢查。

### v3.24.5（2026-11-26）

使用 Academic Paper 撰寫完整論文時，若在修訂回合更動了引用或參考文獻清單，ARS 會重新檢查；在修訂回合以外、於對話中要求的更動，則不在此範圍。查詢來源時，標題必須相符（不計大小寫與標點符號），第一作者也必須相符。你也可以請 ARS 檢查某項主張所依據的前提，最多四項。ARS 不判斷主張本身是否成立，主張較複雜時也可能漏掉部分前提。請閱讀每一項結果，因為即使沒有任何前提獲得支持，摘要仍可能寫成必要前提全部成立。

## 貢獻者

作者與維護者：**吳政宜**（Cheng-I Wu）。[CONTRIBUTORS.md](CONTRIBUTORS.md)（英文）列有為 ARS 貢獻 skill、翻譯、修正與構想的人士。

## 授權條款

本作品採用 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) 授權。你可在非商業用途下分享與改作，但須標示出處：

```text
Based on Academic Research Skills by Cheng-I Wu
https://github.com/Imbad0202/academic-research-skills
```
