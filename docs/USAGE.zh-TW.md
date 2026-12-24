# ARS 使用方式

本文件說明各模式的輸入語句、支援的語言與格式，以及帶入實驗結果的方式。各模式及其產出，請參閱 [MODE_REGISTRY.md](../MODE_REGISTRY.md)（英文）。各階段的代理程式、產出與檢核，請參閱 [ARCHITECTURE.md](ARCHITECTURE.md)（英文）。

## 使用方式

### 快速開始

```
# 啟動完整研究 pipeline
你: "請執行完整研究流程，主題是 AI 對高教品保的影響"

# 蘇格拉底引導模式
你: "引導我研究 AI 在教育評鑑中的應用"

# 引導式論文撰寫
你: "引導我寫一篇關於少子化影響的論文"

# 審查現有論文
你: "幫我審查這篇論文"（接著提供論文）

# 查看 pipeline 進度
你: "進度" 或 "status"
```

### 個別 skill 使用

#### Deep Research（深度研究，8 種模式）

```
"研究 AI 對高等教育的影響"                    → full mode（完整研究）
"給我一份 X 的快速摘要"                       → quick mode（快速研究摘要）
"幫我做 X 的系統性文獻回顧，含 PRISMA"        → systematic-review mode
"引導我研究 X"                                → socratic mode（蘇格拉底引導）
"幫我查核這些說法"                            → fact-check mode（事實查核）
"幫我做文獻回顧"                              → lit-review mode（文獻回顧）
"用 WHY/HOW/WHAT 比較這幾篇論文"              → three-way-scan mode（三段式文獻比較）
"我想引用這篇，先評估它的研究品質"            → review mode（來源評估）
```

#### Academic Paper（學術論文撰寫，11 種模式）

```
"幫我寫一篇論文"                              → full mode（完整撰寫）
"引導我寫論文"                                → plan mode（引導規劃）
"先幫我搭論文大綱"                            → outline-only mode（只做大綱）
"請依這些審查意見修訂我的初稿"                → revision mode（修訂）
"幫我整理這些審稿意見成修訂路線圖"            → revision-coach mode
"幫我寫這篇的摘要"                            → abstract-only mode（摘要）
"把這批資料寫成文獻回顧論文"                  → lit-review mode（文獻回顧論文）
"轉換成 LaTeX" / "引用格式轉 IEEE"            → format-convert mode（格式轉換）
"檢查引用與參考文獻"                          → citation-check mode（引用檢核）
"幫我生成 NeurIPS 的 AI 使用揭露"             → disclosure mode（AI 揭露）
"請根據審稿意見，逐點檢查我的回覆草稿"        → rebuttal-audit mode
```

#### Academic Paper Reviewer（論文審查，6 種模式）

```
"審查這篇論文"                                → full mode（Journal-Fit Reviewer + R1/R2/R3 + 魔鬼代言人）
"快速評估這篇論文"                            → quick mode（快速評估）
"引導我改進這篇論文"                          → guided mode（引導改進）
"檢查研究方法"                                → methodology-focus mode（方法論聚焦）
"驗收修訂"                                    → re-review mode（再審驗收）
"用我的 gold set 校準 reviewer"               → calibration mode（校準）
```

> 複審會將修訂稿與第一輪審查比對。請保留原稿、修訂稿、修訂路線圖，以及您對各項意見的回應。

#### Academic Pipeline（完整流程）

```
"我想做一篇完整的研究論文"                    → 從 Stage 1 開始完整 pipeline
"用我現有的論文啟動完整流程"                  → 從 Stage 2.5 進入（先做研究誠信檢核）
"啟動完整流程，依這些審查意見修訂"            → 從 Stage 4 進入
resume_from_passport=<hash>                   → 接續先前的執行（見 MODE_REGISTRY）
```

> Stage 5 完成後，可由 ARS 產出 **Stage 6** 論文撰寫過程紀錄，也可選擇不產出。該紀錄包含六個面向的協作品質評估，各為 1 至 100 分。

#### SR-Screener（研究篩選，8 種模式）

```
"把我的計畫書轉成篩選規則"                    → protocol mode
"這篇摘要符合我的回顧納入條件嗎？"            → quick mode（單一審查者初篩）
"先用種子研究試跑篩選"                        → pilot mode
"篩選這些資料庫匯出檔"                        → ta-screen mode
"篩選通過初篩紀錄的全文"                      → ft-screen mode
"裁決我 Rayyan 匯出檔中的衝突"                → adjudicate mode
"幫我複查排除的紀錄"                          → audit mode
"給我這次篩選的 PRISMA 數字"                  → report mode
```

> 正式篩選標題與摘要前，研究團隊須先標記一批試篩資料供比對。ARS 會先列出預估的代理程式呼叫次數，待使用者同意後才執行。

### 支援語言

- ARS 會依使用者的語言對話，例如繁體中文或英文。
- Academic Paper 可用繁體中文、英文或雙語撰寫論文。摘要預設為雙語，也可只選一種語言。
- 同儕審查報告依稿件語言撰寫，也可另行指定。
- SR-Screener 的篩選規則、判定與理由以英文記錄。若篩選計畫另有規定，則依該計畫為準。

> **使用其他語言？** 蘇格拉底模式（deep-research）與 Plan 模式（academic-paper）依使用者表達的**意圖**啟動，不比對特定關鍵字。因此，這兩種模式能以**任何語言**啟動。
>
> 不過，skill 是否啟動，取決於其描述與 `Trigger Keywords` 區塊。多數 skill 列有英文、繁體中文、韓文與西班牙文關鍵字，但各 skill 涵蓋的語言不同。若 skill 在您使用的語言中觸發不穩定，可在各 `SKILL.md` 的 `### Trigger Keywords` 區塊加入該語言的關鍵字，以提高辨識準確度。

### 支援引用格式

- APA 7.0（預設，含中文引用規則；Deep Research 報告僅使用 APA）
- Chicago（註釋與書目制、作者年代制）
- MLA 9
- IEEE
- Vancouver

### 支援論文結構

- IMRaD（實證研究）
- 主題式文獻回顧
- 理論分析
- 個案研究
- 政策簡報
- 研討會論文

## 搭配工具：Experiment Agent

若研究須在撰寫前執行實驗（包含程式實驗或人類參與者研究），可使用 [Experiment Agent](https://github.com/Imbad0202/experiment-agent) skill，銜接 ARS 的 Stage 1（研究）與 Stage 2（撰寫）。

```
ARS Stage 1 研究      →  RQ Brief + Methodology Blueprint
        ↓
  experiment-agent     →  執行或管理實驗 → 驗證結果
        ↓
ARS Stage 2 撰寫      →  依帶回的實驗結果撰寫論文
```

**功能**：可執行程式碼實驗（Python、R 等）並即時監控。同時能管理人類參與者研究計畫書，並提供 IRB 倫理檢核表。此外，也能解讀統計結果、偵測 11 種統計謬誤，並驗證可重現性。實際的倫理審查仍由所屬機構辦理。

**搭配使用方式**：ARS 完成 Stage 1 後先暫停，再於另一個 experiment-agent 工作階段執行實驗。實驗完成後，請將結果連同 Material Passport 及 Stage 1 其他交接資料帶回 ARS Stage 2。上述交接資料包含預先登錄的收據檔。ARS 不需要任何修改。設定方式請參閱 [experiment-agent README](https://github.com/Imbad0202/experiment-agent)。

**實驗情形聲明（#260、#925）**：在 Stage 1 完成後的確認點，或從 Stage 1 之後進入時，ARS 會詢問論文是否報告您自行執行的實驗或資料分析。您的回覆會以原話記錄在 Material Passport 的 `experiment_intake_declaration`。ARS 不會從稿件推斷答案。若有實驗，須為每項實驗填寫一筆 `experiment_provenance[]`，並將聲明設為 `experiments_declared`。若沒有實驗，則設為 `no_experiments_declared`。純文獻研究也須聲明。`experiment_id` 會在此時定案。此步驟於 Stage 2 開始撰寫前結束。若後續沒有 Stage 2，則於第一次研究誠信檢核前結束。因此，您可在 Stage 1 後暫停並執行實驗，返回時再登錄。

**教學端搭配工具**：[Teaching Skills](https://github.com/YujxZJCN/teaching-skills) 將 ARS 架構應用於教學，涵蓋課程設計、教案、評量、授課與反思。其 `sotl` 模式可將課堂研究交由 ARS 的 deep-research 與 academic-paper 完成發表。
