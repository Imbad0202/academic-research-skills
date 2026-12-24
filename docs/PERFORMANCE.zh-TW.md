# ARS 效能說明

> **建議模型：Claude Opus 5.6 或 Claude Fable 5.2**（以撰寫當下為準），搭配 **Max plan**（或同等配置）。Claude Code 在 Pro、Max、Ultra、Team 方案、Anthropic API 與多數雲端供應商預設使用 Opus 5.6。Enterprise 方案預設是 Opus 5.5，要先由組織開放才能用 Opus 5.6；Microsoft Foundry 預設是 Sonnet 5.6（[預設模型](https://code.claude.com/docs/en/model-config#default-model-setting)）。要用 Opus 5.6，請執行 `/model opus`（需要 Claude Code v2.1.354 以上）；要用 Fable 5.2，請執行 `/model fable`（需要 v2.1.321 以上）。在 Claude apps gateway 裡，`opus` 指哪個版本由 gateway 決定，`fable` 則是 Fable 5，請改用 `/model claude-fable-5-2`。想確認 session 用的是哪個模型，請執行 `/model`。兩個模型預設都需要資料保留；採用零資料保留（zero data retention）的組織，要經 Anthropic 同意才能使用（[說明](https://code.claude.com/docs/en/zero-data-retention#model-availability-under-zdr)）。兩個模型沒有誰全面勝出。Opus 5.6 每個 token 的價格是 Fable 5.2 的一半；在 Opus 5.6 system card 的能力總表上，有 18 列同時列出兩者的分數，其中 15 列 Opus 5.6 較高（我們自己數的，第 218-219 頁；除表中另有註明外，有回報推理強度的分數取自各模型的最高強度）。另外 3 列是 Fable 5.2 較高：不用工具的 Humanity's Last Exam Diamond，以及兩項文件工作評比 GDPval-AA（1833 對 1766）與 AA-Briefcase（1776 對 1758）。這兩項評比 Opus 5.5 都高於兩者（1866 與 1789）。ARS 沒有在自己的階段上比較過這些模型。Opus 5.5 與 Fable 5.1 仍可使用：在 Anthropic 各方案與 Anthropic API，請執行 `/model claude-opus-5-5` 或 `/model claude-fable-5-1`；在其他供應商，請改用該供應商的模型 ID。使用者設定裡存的 `claude-fable-5-1`，在更新 Claude Code 後可能改成 `fable` 別名，也就是 Fable 5.2。現行 Claude 模型採用 adaptive thinking，不需要手動指定 thinking budget。
>
> **用 Opus 5.6 與 Fable 5.2 時請調整推理強度（effort）。** Claude Code 讓這兩個模型以 `medium` 起跑，而且每個模型各自記住你選的強度，所以替 Opus 5.5 存過的強度不會套用到 Opus 5.6。跑重度任務前（`/ars-full`、`/ars-reviewer`、`/ars-revision-coach`，或直接用文字啟動的 `deep-research`），請確認推理強度至少是 `high`：低於 `high` 時，用 `/effort high` 或 `/effort xhigh` 調高（在 `/effort` 後面直接打 `low` 到 `xhigh`，也會存成這個模型之後的預設；`max` 只在當次 session 有效）；原本就用 `xhigh` 或 `max` 的話維持不變。對 Fable 5.2，這項建議的依據是 card 的兩項研究測驗：DRACO（深度研究）與 WANDR（廣域搜尋）在 `medium` 為 82.2／73.6，`high` 為 84.1／79.3，`xhigh` 為 85.2／80.6（Fable 5.2 card 第 219、221 頁）。對 Opus 5.6，這是保守做法：它的 card 沒有 DRACO 一節，Anthropic 建議從 `medium` 開始、再用自己的任務測試其他強度，ARS 也沒有量過差別。不論用哪一級強度，都請在每個檢核點確認該階段做的是你要求的事。Opus 5.6 card 記錄了一個早期版本：使用者要它再做一次深入搜尋，它改做較快、較不徹底的搜尋，幾個小時後才說明（第 119 頁）。Fable 5.2 card 用 Claude Mythos 5.2 重播寫程式工作階段（Mythos 5.2 與 Fable 5.2 是同一個底層模型，防護措施不同），在 `medium` 到 `xhigh`，有 6% 到 13% 的工作階段留下做得到、也被要求做的工作沒做（Fable 5.2 card 第 34 頁）。ARS 刻意不在指令 frontmatter 固定推理強度：固定之後，自己選了 `xhigh` 或 `max` 的使用者也會被壓回來。
>
> **第三方文字盡量存成檔案再交給 ARS。** 你貼進自己訊息裡的文字可能藏有指令，有些模型會照做。Opus 5.5 比先前的模型更容易照做（Opus 5.5 card §6.5.1）；與 Fable 5.2 同一個底層模型的 Claude Mythos 5.2，在寫程式測試中有 0.3% 到 0.5% 的嘗試照做（Fable 5.2 card 第 133 頁）。在這兩份 card 的測試中，同一段文字若經由工具進來（例如讀檔），105 次中 0 次被照做。Anthropic 用 Opus 5.5 card 的同一項測試重測 Opus 5.6，沒有任何一次照做（Opus 5.6 card 第 137 頁）。ARS 沒有在自己的階段上測過，所以不論用哪個模型，建議都不變。Claude Code 會替模型標記大段貼上的文字，但有些情況不會標記，例如安裝後的第一個 session（[貼上文字說明](https://code.claude.com/docs/en/terminal-config#how-claude-treats-pasted-text)）。
>
> 完整學術 pipeline（10 階段）會消耗**大量 token** — 單次完整執行可能超過 200K 輸入 + 100K 輸出 token，視論文長度和修訂輪數而定。請依預算斟酌使用。
>
> 單獨使用個別 skill（如只用 `deep-research` 或 `academic-paper-reviewer`）的消耗明顯較少。

## 各模式 Token 消耗估算

| Skill / 模式 | 輸入 Token | 輸出 Token | 估算費用 |
|---|---|---|---|
| `deep-research` socratic | ~30K | ~15K | ~$0.60 |
| `deep-research` full | ~60K | ~30K | ~$1.20 |
| `deep-research` systematic-review | ~100K | ~50K | ~$2.00 |
| `academic-paper` plan | ~40K | ~20K | ~$0.80 |
| `academic-paper` full | ~80K | ~50K | ~$1.80 |
| `academic-paper-reviewer` full | ~50K | ~30K | ~$1.10 |
| `academic-paper-reviewer` quick | ~15K | ~8K | ~$0.30 |
| **完整 pipeline（10 階段）** | **~200K+** | **~100K+** | **~$4-6** |
| + 跨模型驗證 | 由第二供應商計費 | 由第二供應商計費 | [+~$3.20-7.00](../shared/cross_model_verification.md#cost-considerations) |

*以 ~15,000 字論文、~60 篇引用為基準估算。實際消耗隨論文長度、修訂輪數、對話深度而異。費用以 Opus 4.x 實測、Anthropic API 2026 年 4 月定價計算；換用更新模型時請當成數量級參考，不是精確報價。*

> **2026-12 牌價換算。** 以 2026-12 的牌價換算，上表完整 pipeline 的 token 數（約 200K 輸入 + 100K 輸出）每次約為：Claude Opus 5.6 **~$2.80**（每百萬輸入／輸出 token 各 US$4／US$20；Opus 5.5 價格相同）；Claude Fable 5.2 **~$5.60**（各 US$8／US$40）；Claude Fable 5.1 **~$7**（各 US$10／US$50）。以上都尚未計入 cache 折扣（[模型價格](https://platform.claude.com/docs/en/about-claude/models/overview)）。這是用 token 欄位算出來的數字，不是重新實測：沒有任何 pipeline 在這些模型上重跑計時。這些模型都一律會推理（thinking 無法關閉），所以對話密集的模式可能比 Opus 4.x 列多用一些輸出 token；調高推理強度也可能再增加用量。

> **v3.11 引用查驗（#182）。** 確定性引用存在性 gate 呼叫的是外部書目 API（Semantic Scholar / OpenAlex / Crossref / arXiv；DOI 另查 doi.org，由 DataCite 或 JaLC 登錄者再查該機構），不是 LLM，因此**不增加上表的 Claude token 成本**，只在連線查詢時有網路延遲。持久化 SQLite cache（`~/.cache/ars/verification.db`，90 天 TTL）讓查驗過的論文可以跨草稿重用。設定 `ARS_CACHE_REVALIDATE=1` 時，較舊的紀錄會重新連線查驗。見 [SETUP](SETUP.zh-TW.md#引用查驗-cachev311182)。

## 建議 Claude Code 設定

| 設定 | 功能說明 | 啟用方式 | 官方文件 |
|---|---|---|---|
| **Agent Team**（選用） | 啟用 `TeamCreate` / `SendMessage` tools 做手動多 agent 協作。**ARS 內部平行化不需要這個 flag** — skills 透過內建 `Agent` tool 直接 spawn subagent。僅在你想手動跨 session 協作持久 team 時有用。 | 設定 `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`（研究預覽） | 實驗性功能 — 尚無穩定文件 |
| **Auto 模式**（建議） | 自動接受大多數工具動作，讓長時間 pipeline 大幅減少中斷；同時由伺服器端 classifier 擋下超出你請求範圍的危險動作（例如部署到 production、force-push 或直接 push main、資料外洩）。明確的 ask 規則與 classifier 攔截仍可能跳出確認。是「手動逐項確認」與「完全不檢查」之間的折衷。 | 啟動時加上 `claude --permission-mode auto`（若可用），或在 `~/.claude/settings.json` 設定 `"permissions": { "defaultMode": "auto" }`；啟動後確認當前模式（研究預覽） | [Permission modes](https://code.claude.com/docs/en/permission-modes) |
| **Skip Permissions** | 跳過例行的工具使用確認，且不做任何安全檢查。比 auto 模式更快，但移除所有護欄。設計用途是用完即拋、無網路連線的隔離沙箱，不適合真實開發機器。 | 啟動時加上 `claude --dangerously-skip-permissions`（等同 `--permission-mode bypassPermissions`） | [Permission modes](https://code.claude.com/docs/en/permission-modes) |

> **⚠️ 模式選擇**：想讓長時間的 pipeline 少跳出授權確認時，建議使用 auto 模式。pipeline 仍會在每個檢查點停下，等你回答。auto 模式讓長時間執行大幅減少中斷，同時由 classifier 擋下超出你請求範圍的危險動作，但 ask 規則與 classifier 攔截仍可能跳出確認。auto 模式是研究預覽：它不保證安全，也不能取代敏感操作的人工審查，且行為可能變動。Skip Permissions 則完全移除這層安全網，僅應在無網路連線的隔離沙箱中使用，且你要確定可以接受 Claude 在無檢查的情況下執行檔案讀寫與 shell 指令。

### v3.7.0 Plugin agent 與模型路由

當 ARS 以 Claude Code plugin 方式安裝（`/plugin install academic-research-skills`）時，會把四個 agent 暴露為 plugin-shipped subagent。`screening-reviewer-agent` 只能讀取（`Read, Grep`），模型由 `sr-screener` 的 `screening_config.json` 決定。另外三個是下游 worker：`synthesis-agent`、`research-architect-agent`、`report-compiler-agent`（#1037 之前是底線名稱）。這三個 agent 的 frontmatter 都標 `model: inherit`，意思是它們**繼承派工 session 的模型**而非寫死特定 floor：

- Opus session 跑完整 pipeline 時 agent 是 Opus，保留這三個 agent 設計的整合深度。
- Sonnet session 取得 Sonnet agent，跟主 session cost / latency 對齊。
- Agent 永遠不會默默掉到 Haiku — `inherit` 走的是主 session 模型，主 session 本身又被「ARS 全程不用 Haiku」政策守住。

自 #514（於 #521 出貨）起，這三個 agent 的 frontmatter 同時帶固定的 tools 白名單——`tools: Read, Write, Edit, Grep, Glob`，無 shell、無網路抓取——派工當下即是最小權限；白名單內容由 `scripts/check_tools_allowlist.py`（#524）在 CI 鎖定。

意涵：**plugin agent 的 token 成本完全跟著上表各模式估算走，沒有額外加減**（`ARS_MODEL_TIERING` 未設定時）。dispatched agent 跟主 session 同一個模型，主 session 已經付的成本沒有再多一層 plugin agent 收費。設定 `ARS_MODEL_TIERING=economy` 時，plugin 暴露的 execution 型 agent（如 `report-compiler-agent`）改走分層規則——比 session model 低一階、樓地板 Opus 級（見 `shared/model_tiering.md`）。如果 pipeline 中途換模型（例如 revision pass 改用 Sonnet 省成本），下一輪 agent 派工自動跟上。

其他 ARS agent（`bibliography_agent`、`literature_strategist_agent` 等）在 v3.7.0 不暴露為 plugin agent；它們仍是 in-skill prompt template，由主 session 內聯執行，**預設**沒有獨立的模型路由層。Opt-in 的 `ARS_MODEL_TIERING`（#517）在其上加了一層 dispatch 時的路由規則：當分層方向適用於某角色時，session 會把該角色以子代理形式派發、鎖定目標層級（內聯角色也一樣——「派發為子代理」正是其機制）；flag 未設定時，本段描述的行為完全不變。見 `shared/model_tiering.md`。

**Opus 5.6 與 Fable 系列的分層（2026-12）。** 分層階梯把 Fable 系列排在 Opus 5.6 之上，是因為原廠的產品排序如此，不是因為 Fable 每項任務都比較強（見本頁開頭的模型說明）。在 Opus 5.6 session 上，`quality-boost` 會把檢核點的呼叫送到最前沿那一層。執行環境把那一層解析成 Fable 5.2 時，每個 token 的牌價是 Opus 5.6 的 2 倍，換來的效益 ARS 沒有量測過；你可以先試著調高 session 的推理強度。兩種做法哪一種花費較少，ARS 沒有量測過：`quality-boost` 只提高檢核點呼叫的單價，調高推理強度則可能讓 session 裡每一次呼叫都多用 token。在 Fable session 上，`economy` 會把執行型 agent 送到 Opus 級。`opus` 別名在 Anthropic API 與多數雲端供應商指的是 Opus 5.6，但有些環境會給較舊的 Opus（[別名說明](https://code.claude.com/docs/en/model-config#model-aliases)）；這筆取捨對品質的影響，ARS 同樣沒有量測過。兩個方向都一樣：派到另一個模型的 subagent 不會沿用你替 session 選的推理強度（[subagent 的推理強度](https://code.claude.com/docs/en/model-config#effort-level-of-subagents-and-teammates)）。

## 長時間 session 管理

完整 pipeline 設計為 human-in-the-loop，每個階段都需使用者確認。實務上一次完整執行會跨越數小時到數天，遠長於 Anthropic 的 prompt cache TTL（5 分鐘）。兩項結果：

1. **階段間 cache miss 是常態。** 當 stage checkpoint 停留超過 5 分鐘，下一階段會以未快取狀態讀取 context。這是 human-paced pipeline 不可避免的成本。
2. **跨 session 續跑依賴 Material Passport。** 要在新 session 續跑，請提供 Material Passport，以及放在它旁邊的執行紀錄檔（`<passport-stem>_run_ledger.yaml`，內含你先前的回答）；orchestrator 讀取 `compliance_history[]` 與階段完成標記定位中斷點。

### v3.6.2 Sprint Contract 審稿成本（`full` / `methodology-focus` 模式必跑）

Schema 13 sprint contract 把每個 reviewer agent 切成 Phase 1（不見論文、先承諾評分準則）+ Phase 2（看論文做審稿）兩階段。已 ship template 的兩個模式（`full` panel 5 + `methodology-focus` panel 2）下，每位 reviewer 約等於跑兩個 LLM turn。`calibration`、`guided`、`quick` 不使用這份契約。`re-review` 有自己的契約，分三次呼叫（`shared/contracts/re_review/`）。

| Skill / 模式 | Token 影響 | 備註 |
|---|---|---|
| `academic-paper-reviewer full` | 每位 reviewer 約 +30-40% input + 小幅 output × 5 位 | Phase 1 讀 contract template + 論文 metadata；Phase 2 讀完整論文 |
| `academic-paper-reviewer methodology-focus` | 同上 shape，panel 2 | Journal-Fit Reviewer + methodology 兩位 reviewer 各跑兩階段 |
| Synthesizer（固定一個）| +~2-3K input | 讀 contract + 各 reviewer 輸出，跑三步機械協議 |

實測待真實大規模審稿後校準。兩階段架構是 gated mode 的不可選 overhead，不是 tunable。

### v3.4.0 compliance agent 成本

在 Stage 2.5 與 Stage 4.5 加上 mode-aware `compliance_agent` 會讓 SR 全 pipeline token 多出：

| Skill / 模式 | 輸入 Token | 輸出 Token | 估算費用 |
|---|---|---|---|
| 僅 Stage 2.5 的檢查 | +~5–8K | +~3–5K | +~$0.15 |
| 全 pipeline SR（2.5 + 4.5）| +~10–15K | +~5–8K | +~$0.30 |
| `academic-paper full`（pre-finalize）| +~3–5K | +~2–3K | +~$0.08 |

以上為既有 per-skill 成本之上的額外增量（與上表共用 15,000 字 / 60 篇引用基準，見上表下方 footnote）。跨模型驗證成本（若啟用）維持不變。

### v3.6.3 Passport 重置邊界（opt-in）

設定 `ARS_PASSPORT_RESET=1` 後，每個 FULL 與 MANDATORY checkpoint 變成 context 重置邊界。預期工作流程：

1. Session A 跑完一個 stage 到 FULL checkpoint。
2. 從 checkpoint 通知抄下 `[PASSPORT-RESET: hash=<hash>, stage=<completed>, next=<next>]` tag。
3. 開新的 Claude Code session（session B），貼入 `resume_from_passport=<hash>`。支援可選覆蓋：`resume_from_passport=<hash> stage=<n> mode=<m>`。
4. Session B 只讀 passport ledger，不重播 session A 的對話。Orchestrator 找到相符的 `kind: boundary` entry，append 一個 `kind: resume` entry 完成消費，然後繼續。若 boundary 帶 `pending_decision`，orchestrator 一定會先詢問該項決定，即使你已附上 `stage=`。之後依下列順序決定繼續的 stage：resume 指令附上的 `stage=`、所選選項的 `next_stage`，最後才是記錄的 `next` 欄位。所有選項都終止時，`next` 可以是 `null`。

**何時重置比延續划算：**

- 長 pipeline，session A 累積 >100K input token，下個 stage 不需要這些上下文。
- `systematic-review` 模式，stage 獨立性由 Material Passport 精確界定。
- 撞到 5 分鐘 prompt cache TTL：重置讓下個 stage 重新起算，不用在臃腫 context 上付 cache miss。

**何時延續仍然比較好：**

- 短 pipeline（end-to-end < 30K input token）。
- Stage 有 in-session 隱含狀態、passport 沒帶的情況（例如使用者想保溫的 Socratic 對話分支）。
- Flag OFF 時，延續是不變的 pre-v3.6.3 預設。

**Passport 檔案位置規約：**

Orchestrator 預設在目前工作目錄下尋找 `./passports/<slug>/` 或 `./material_passport*.yaml`。將 hash 解析到磁碟上的 passport 檔案是整合方的責任，orchestrator 載入呼叫端工具提供的 passport。預設位置見上方 `./passports/<slug>/` 規約。

Resume 指令只定義 hash 與可選的 stage/mode 覆蓋：

```
resume_from_passport=<hash> [stage=<n>] [mode=<m>]
```

Resume 指令本身沒有路徑語法。客製 passport 位置在專案的 `CLAUDE.md` 設定，或由整合方的工具在呼叫 orchestrator 前處理。

**實測 token 節省：** 尚待真實 `systematic-review` 搭配儀器化測量。取得實測資料後會回填本節。目前不做任何數值宣稱。完整協議見 [`../academic-pipeline/references/passport_as_reset_boundary.md`](../academic-pipeline/references/passport_as_reset_boundary.md)。

## 文獻語料庫導入（v3.6.4+）

Material Passport 的 `literature_corpus[]` 欄位由你執行的 adapter 產出，或由 `sr-screener` 的 `report` 模式產出。v3.6.4 附三個 reference adapter：`scripts/adapters/folder_scan.py`、`scripts/adapters/zotero.py`、`scripts/adapters/obsidian.py`。執行方式與自行撰寫 adapter 的指引見 [`scripts/adapters/README.md`](../scripts/adapters/README.md)。

### 效能定位

- Adapter 在 ARS session 之外執行（跑 ARS 前跑）；執行時間由使用者自行負責，不進 ARS 的時間預算。
- Adapter 必須具備 determinism：同一份 input 重跑產出 byte-identical 輸出（時間戳除外）。
- `literature_corpus[]` 依 `citation_key` 排序；`rejection_log.rejected[]` 依 `source` 排序。
- Adapter 輸出大小與語料庫大小線性成長。500 筆 Zotero 書目約產出 300 KB 的 passport YAML。大型語料庫建議 ARS 消費端採 lazy load。

### 導入層邊界

- 不讀 PDF 內容、不做文字抽取、不跑 OCR。
- 不呼叫 Zotero Web API、Notion API 或任何遠端服務。
- 不抓付費牆後內容、不用使用者憑證連線機構圖書館。

這些邊界是刻意的，反映 ARS 的 data-layer 定位：ARS 是 writing / review layer 的框架，語料整合留在 user-owned code。如需 API-based live-sync adapter，由使用者以三個 reference adapter 為起點自行撰寫。

### 消費端整合

v3.6.5 起，兩個文獻 agent 透過 **corpus-first、search-fills-gap** 流程讀取 `literature_corpus[]`：`deep-research/agents/bibliography_agent.md`（Phase 2）與 `academic-paper/agents/literature_strategist_agent.md`（Phase 1）。兩者走相同的五步流程與四條 Iron Rule（Same criteria / No silent skip / No corpus mutation / Graceful fallback on parse failure）。Search Strategy 報告新增 PRE-SCREENED 可重現區塊，列出已納入／排除／略過的 corpus entry，並含 F3 zero-hit 與 F4 provenance 報告。消費端啟動採 presence-based — passport 帶非空 `literature_corpus[]` 且解析成功時自動進入；解析失敗時 fallback 到 external-DB-only flow，並 surface `[CORPUS PARSE FAILURE]`。

完整 consumer 協定見 [`academic-pipeline/references/literature_corpus_consumers.md`](../academic-pipeline/references/literature_corpus_consumers.md)。`citation_compliance_agent` 的 corpus 整合已延後，目標版本未定（v3.8 之後）。

### v3.6.5 corpus consumer 成本（presence 觸發）

Material Passport 帶非空 `literature_corpus[]` 時，這兩個 agent 的讀取量隨 corpus 大小線性增長。PRE-SCREENED block 的 emit 本身屬 prompt-layer（成本可忽略）；LLM 成本來自 Step 1 pre-screening — 對每筆 corpus entry 套用當前 Inclusion / Exclusion 條件，比對 `title`（一定有）與已填的選填欄位（`abstract` / `tags`）。

| Corpus 規模 | Step 1 pre-screening（每位 consumer）| 備註 |
|---|---|---|
| 空 / 不存在 | 0 | external-DB-only flow 維持原樣 |
| ~50 筆（典型 Zotero 子集）| +~3-5K input + ~1-2K output | title + abstract 掃描 |
| ~200 筆 | +~10-15K input + ~3-5K output | title-only 掃描為主，abstract 視填充情況 |
| ~500 筆（大型文獻庫）| +~25-40K input + ~8-12K output | passport emit 前考慮先精簡 corpus |

Step 2 search-fills-gap 在 `uncovered_topics` 小（case A）時會降低 external-DB 成本，可部分抵銷 Step 1。淨效應實測待真實 SR run instrumentation 後校準；目前不下總體數字結論。Parse 失敗約一個短 turn 成本（parse + emit `[CORPUS PARSE FAILURE]` + fallback）。
