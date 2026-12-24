# Academic Research Skills for Claude Code

[![Version](https://img.shields.io/badge/version-v3.24.7-blue)](https://github.com/Imbad0202/academic-research-skills/releases/tag/v3.24.7)
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.20696614-blue)](https://doi.org/10.5281/zenodo.20696614)
[![License: CC BY-NC 4.0](https://img.shields.io/badge/license-CC%20BY--NC%204.0-lightgrey)](https://creativecommons.org/licenses/by-nc/4.0/)
[![Sponsor](https://img.shields.io/badge/sponsor-Buy%20Me%20a%20Coffee-orange?logo=buy-me-a-coffee)](https://buymeacoffee.com/crucify020v)

[English](README.md) | [简体中文版](README.zh-CN.md) | [日本語版](README.ja-JP.md) | [한국어](README.ko-KR.md) | [Español](README.es-ES.md) | [Português](README.pt-BR.md) | [Bahasa Indonesia](README.id-ID.md)

ARS 由五個 Claude Code skill 組成，協助研究者從事研究、撰寫論文、審查與修訂。

> **AI 是您的副駕駛，不是機長。** 文獻檢索、整理引用格式、核對數字與論證是否一致等繁瑣工作，可交由 AI 處理。界定研究問題、選擇研究方法，以及提出個人論點，則由研究者決定。

- **決策權屬於研究者。** 流程設計要求每個階段都暫停，待使用者確認後再繼續。研究問題、研究方法與結果詮釋均由研究者定奪。送出的每一項主張，也由研究者負責。
- **檢核自身產出內容。** 完整流程包含兩次研究誠信檢核，分別安排在審查前與定稿前。依規則，兩次檢核均不得略過。若檢核未通過而仍要繼續，須由研究者明確決定，並留下紀錄。
- **對論點提出質疑。** 魔鬼代言人會挑戰研究者的論點；依規則，缺乏證據時不得讓步。修訂後，複審會逐項核對審查意見，確認研究者說明的修改是否已寫入稿件。
- **明列無法檢核的範圍。** 採用產出結果前，請先閱讀[使用限制](#使用限制)。

ARS 不會協助隱瞞使用人工智慧（AI）工具。系統可從使用者提供的文章學習行文語氣，並標出讀起來像機器撰寫的語句。此外，也能依投稿對象的規定草擬 AI 使用聲明。相關設計的研究依據，請參閱[設計理念說明](docs/DESIGN_RATIONALE.zh-TW.md)。

## 安裝方式

開啟 Claude Code（CLI、VS Code 或 JetBrains），輸入下列兩行指令：

```text
/plugin marketplace add Imbad0202/academic-research-skills
/plugin install academic-research-skills
```

安裝完成後，執行 `/ars-plan` 並說明正在撰寫的論文。ARS 會透過對話引導您規劃章節。

使用前，請先安裝較新版本的 [Claude Code](https://docs.claude.com/en/docs/claude-code/setup) 並完成設定與登入。完成後即可輸出 Markdown。其他工具均為選用項目。輸出 Word 檔需要 Pandoc。輸出 PDF 需要 LaTeX 編譯工具，建議使用 tectonic，也可使用 XeLaTeX；若含中文、日文或韓文，還需要字型。Python 用於修訂模式、快速模式以外的文獻篩選、部分自動檢核（例如查詢審查者推薦的文獻）、少數額外指令，以及限制部分代理程式可寫入檔案範圍的防護。上述工具與其他安裝方式，請參閱[安裝指南](docs/SETUP.zh-TW.md)。

| 使用平台 | 安裝與使用方式 |
|---|---|
| claude.ai 或 Claude Desktop（付費方案） | 將本專案的儲存庫（repository）新增為 plugin 市集，再從市集安裝 `academic-research-skills`（詳見[安裝步驟](docs/SETUP.zh-TW.md#從-claudeai-或-claude-desktop-安裝帳號市集)）。一般對話中仍可使用 skill，但自動防護（hook）與 plugin 代理程式不會執行。 |
| Codex CLI | 安裝 [Codex 版](https://github.com/Imbad0202/academic-research-skills-codex)。 |
| Pi | 安裝社群維護的 [Pi 版](pi/README.md)，安裝前請先閱讀該版本的限制。 |
| DeepSeek Harness 與其他平台 | 請參閱 [THIRD_PARTY.md](THIRD_PARTY.md)（英文）。維護者對這些版本不背書，也未稽核程式碼。DeepSeek 版不包含自動防護。 |
| 獨立版 Claude Science 應用程式 | 已停止服務，Enterprise 至 2027 年 1 月 8 日為止。[安裝指南的方法五](docs/SETUP.zh-TW.md)說明如何移轉先前匯入的 skill。ARS 尚未測試此項移轉，也尚未測試 ARS 的 skill 能否在 Claude 內的 Claude Science 執行。 |

## 功能概覽

使用者可單獨使用任一 skill，也可執行完整流程。只要以一般語句說明需求，ARS 會選擇合適的 skill 與模式；需求不明確時，會先詢問使用者。若啟動的功能不符需求，可改用指令，例如 `/ars-reviewer` 或 `/ars-revision`。

| Skill | 功能說明 | 輸入語句範例 |
|---|---|---|
| **Deep Research** v2.12.1 | 蒐集資料、查核來源，並協助釐清研究問題。共 8 種模式，包含文獻探討、系統性回顧與事實查核。 | 「引導我研究 X」 |
| **Academic Paper** v3.3.1 | 規劃、起草與修訂論文，並提供引用檢核與格式轉換。共 11 種模式。 | 「引導我寫論文」或「請依這些審查意見修訂我的初稿」 |
| **Academic Paper Reviewer** v1.11.1 | 模擬同儕審查（Journal-Fit Reviewer + 3 位動態審查者 + 魔鬼代言人）。共 6 種模式。 | 「審查這篇論文」 |
| **SR-Screener** v1.0.0 | 依據研究者設定的納入與排除條件篩選檢索結果。正式篩選由兩位 AI 審查者分別判讀每筆紀錄。一位主張保留、另一位主張排除時，預設由第三位裁決。快速模式僅使用一位審查者。共 8 種模式。 | 「把我的計畫書轉成篩選規則」 |
| **Academic Pipeline** v3.24.7 | 執行下方完整流程，並於每個階段請使用者確認。 | 「我想做一篇完整的研究論文」 |

```text
研究 → 撰寫 → 研究誠信檢核 → 審查 → 修訂 → 複審 → 再修訂 → 最終研究誠信檢核 → 定稿 → 過程紀錄
```

各修訂階段是否執行，視審查結果而定；過程紀錄可選擇不產出。

Academic Paper 可用繁體中文、英文或雙語撰寫論文，摘要預設為雙語，也可只選一種語言。Deep Research 的蘇格拉底模式與 Academic Paper 的規劃模式也接受其他語言。若以您慣用的語言提出需求時未啟動 skill，請改用指令，或直接指明 skill 名稱。引用格式支援 APA 7（預設）、Chicago、MLA、IEEE 與 Vancouver。輸出格式包含 Markdown、DOCX（Pandoc 可用時）、LaTeX 與 PDF。各模式的常用輸入語句，請參閱[使用方式](docs/USAGE.zh-TW.md)。

若以一篇約 15,000 個英文單字的論文執行完整流程，費用估計約 2.80 至 7 美元。此估算依 2026 年 12 月牌價計算，未計入快取折扣，實際金額視所選模型而定。此數字由先前的用量推算，實際費用可能更高。相關細節與建議設定，請參閱[效能與費用](docs/PERFORMANCE.zh-TW.md)。

ARS 不會執行實驗。若論文需要實驗，請在研究階段結束後暫停。研究者可搭配 [Experiment Agent](https://github.com/Imbad0202/experiment-agent) 或自行完成，再於開始撰寫前將結果與相關紀錄帶回（詳見[操作說明](docs/USAGE.zh-TW.md#搭配工具experiment-agent)）。ARS 會核對論文陳述與回報內容是否一致，但無法確認實驗是否確實依所述方式執行，也無法確認實驗本身是否正確。

## 使用限制

ARS 的檢核對象為稿件內容與研究者回報的研究過程。檢核項目涵蓋引用是否存在、來源是否支持論文陳述，以及所述方法、結果與圖表是否一致。部分檢核僅採抽樣方式，或由 AI 判定。系統另有一項更完整的稽核功能，可對照所引用的來源，判斷論文陳述是否獲得支持；引用超過 100 筆時，改採抽樣。此項稽核預設關閉，負責判定的 AI 也尚未經過校準。開啟後，經判定未獲來源支持的陳述會阻擋最終檔案輸出。若需開啟，請依[安裝指南](docs/SETUP.zh-TW.md#選用環境變數v351)設定 `ARS_CLAIM_AUDIT=1`。

- **不能證明研究確實執行。** ARS **不能**證明程序確實執行、原始資料真實，或研究結果可以重現。捏造的內容只要前後一致，仍可能通過檢核。詳情請參閱[完整檢核範圍說明](POSITIONING.md#integrity-checks-and-the-empirical-work-boundary)（英文）。
- **審查意見可能有誤。** AI 審查者可能誤讀稿件、過早讓步，或與撰寫稿件的 AI 有相同盲點。執行完整審查時，ARS 會查詢其中兩位審查者推薦的文獻是否存在，並由 AI 將審查指出的缺點與稿件核對；任一項未執行時，決定信會註明。系統不檢核文獻是否適切，上述檢核的準確度也尚未量測。採納審查意見前，請研究者自行確認。目前實際執行的審查仍為 `NOT_CALIBRATED`（未經校準），請勿視為投稿期刊決定的預測。
- **規則為指示，而非保證。** 多數規則是提供給 AI 遵循的提示文字，當中許多項目的效果尚未量測。
- **篩選結果僅供輔助。** 報告數字前，須由研究團隊查核。

ARS 在 Claude 上執行，並透過公開的學術資料庫查詢引用文獻。使用其他公司的模型檢核屬選用功能，須先完成設定並取得使用者同意。[資料流向](docs/DATA_FLOWS.md)說明各項功能傳送與留存的資料，以及關閉方式。[風險登錄表](docs/RISK_REGISTER.md)列出已知風險，[控制機制對照表](docs/CONTROL_AVAILABILITY.md)則說明所採安裝方式具備哪些防護機制。以上三份文件均為英文。

## 執行範例

使用者可參閱[一次實際執行所產出的檔案](examples/showcase/)，內容包含[完稿論文](examples/showcase/full_paper_zh_apa7.pdf)、審查報告與研究誠信報告。

此範例於 2026 年 3 月以早期版本執行完成，不代表現行版本的表現。此範例也呈現工具的限制。經過三輪研究誠信檢核後，[另一次稽核](examples/showcase/post_publication_audit_2026-03-09.pdf)仍在最終參考文獻清單的 68 筆文獻中，發現 21 筆有問題。現行檢核機制尚未在這篇論文上量測過。

該篇論文將 Claude（Anthropic）列為作者，是因為研究者在該次實驗中如此要求。此論文並非 Anthropic 的出版品，ARS 也不主張作者身分。

## 相關文件

- **系統運作與架構：** [系統架構](docs/ARCHITECTURE.md)、[模式清單](MODE_REGISTRY.md)、[定位與適用範圍](POSITIONING.md)（英文）
- **導讀文章：** [學術寫作不該是一個人的事](https://open.substack.com/pub/edwardwu223235/p/ai?r=4dczl&utm_medium=ios)，另有[英文版](https://open.substack.com/pub/edwardwu223235/p/academic-writing-shouldnt-be-a-solo?r=4dczl&utm_medium=ios)
- **專案治理與規範：** [治理方式](GOVERNANCE.md)、[資訊安全](SECURITY.md)、[貢獻指南](CONTRIBUTING.md)（英文）

## 更新紀錄

此處僅列示最近三個版本，完整紀錄請參閱 [CHANGELOG.md](CHANGELOG.md)（英文）。v3.21.2 以前的中文摘要，則保存於[歷史紀錄封存檔](docs/changelog-archive/zh-TW.md)。

### v3.24.7（2026-12-22）

**若會使用需要 Python 的功能，請自行更新 PyYAML。** 早於 6.0.5 的版本存在資安漏洞（CVE-2026-142207）。更新 ARS 不會一併更新 PyYAML，腳本也不會提示版本過舊。請於終端機執行 `python3 -m pip install --upgrade "PyYAML>=6.0.5"`（需搭配 Python 3.10 以上版本）。本版本也修正多種格式的引用檢核，並修復 Zotero、Obsidian 與 Covidence 的匯入問題。重新匯入後，部分引用鍵可能變動，請檢查使用這些引用鍵的草稿。

### v3.24.6（2026-12-13）

新增選用的撤稿查核功能，可檢核使用者列出的 DOI。查核時會將這些 DOI 傳送至 OpenAlex 與 Crossref。若於審查時使用，使用者會先看到清單，再決定是否執行。此功能於發布時僅以合成資料測試，尚未實際連線查詢。由於 Google 已停用 Gemini 4 Argon，跨模型檢核建議使用的 Google 模型已改為 Gemini 4 Neon。此項暫定選擇依據成本與速度，而非已量測的準確度。若設定中仍填寫 Argon，ARS 將僅以單一模型執行檢核。

### v3.24.5（2026-11-26）

使用 Academic Paper 撰寫完整論文時，若在修訂回合或增列研究限制時，更動引用或參考文獻清單，ARS 會重新檢核。在修訂回合以外、於對話中要求的更動，則不在此範圍內。依規則，Deep Research 初次查詢來源時，標題除細微格式差異外須完全相符，第一作者的姓氏也須相符。使用者也可請 ARS 檢核某項主張所依據的前提，最多四項。前提檢核不判斷主張本身是否成立，主張仍會另行交叉查核；主張較複雜時，也可能遺漏部分前提。請逐項閱讀檢核結果。即使沒有任何前提獲得支持，摘要仍可能寫成必要前提全部成立。

## 貢獻者

作者與維護者：**吳政宜**（Cheng-I Wu）。為 ARS 貢獻 skill、翻譯、修正與構想的人士名單，請參閱 [CONTRIBUTORS.md](CONTRIBUTORS.md)（英文）。

## 授權條款

本作品採用 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) 授權。使用者可在非商業用途下分享與改作，但須標示出處：

```text
Based on Academic Research Skills by Cheng-I Wu
https://github.com/Imbad0202/academic-research-skills
```
