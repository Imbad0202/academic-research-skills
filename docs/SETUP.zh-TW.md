# ARS 安裝設定

Academic Research Skills 的前置需求與選用設定。只需要 Markdown 輸出與預設 Claude pipeline（繼承 session 模型）的人，大部分內容可以略過。請見下方「最小可行設定」。

---

## 最小可行設定

1. 安裝 Claude Code（見下方）。
2. 設定 `ANTHROPIC_API_KEY`。
3. 在這個 repo（或任何把 ARS 放在 `.claude/skills/` 下的專案）執行 `claude`。

這樣就夠了。可得到 Markdown 輸出與 DOCX 轉換說明。以下其他內容都是選用。

## Python（選用）

核心 skill（研究、寫作、審查）由 prompt 驅動，沒有 Python 也能啟動與執行，但其中部分檢查是腳本，沒有 Python 就不會執行。下列情況需要一個**真正的 Python 直譯器**：`PreToolUse` 寫入範圍 guard（選用的 subagent 強化；找不到真正的 Python 時它會安靜地不作用，核心 skill 不受影響），以及會呼叫 Python 腳本的功能與檢查，例如：`sr-screener` 除 `quick` 模式以外的模式、以修補檔套用修改的修訂模式、隨審查或草稿附上的檢查（推薦文獻、審查者主張、縮寫，以及選用的撤稿查核），還有少數選用功能：submission-package 驗證器、`/ars-cache-invalidate`、`/ars-mark-read`、`/ars-unmark-read` 三個指令。

Windows 使用者請注意：`python3` 常常是 Microsoft Store 的無功能占位程式，不是真正的 Python。請從 python.org 或用 `winget` 安裝，啟動器才找得到可用的直譯器。guard 啟動器是 POSIX shell script，`hooks.json` 透過 `bash` 呼叫它，所以 Windows 需要 **Git Bash**（Git for Windows 內含）。有 Git Bash 而沒有真正的 Python 時，guard 會安靜地不作用。沒有 Git Bash 時，Claude Code 會退回 PowerShell，而 PowerShell 跑不了 `.sh` 啟動器：guard 不作用，且 `PreToolUse` hook 每次呼叫都會記一筆錯誤，不會安靜略過（這是接受的降級：guard 是選用的，永遠不會擋你的寫入，代價是裝好 Git Bash 之前 hook 會有雜訊）。

---

---

## 安裝 Claude Code

**建議：原生安裝程式**（不需要 Node.js，自動更新）：

```bash
# macOS / Linux
curl -fsSL https://claude.ai/install.sh | bash

# Windows (PowerShell)
irm https://claude.ai/install.ps1 | iex
```

**平台支援。** macOS 與 Linux 是經過測試的平台，CI 只在 Ubuntu 上執行。Windows 屬盡力支援：會鎖檔的 script 共用一個 helper（`scripts/file_lock.py`），內含 `msvcrt` 後端；沒有 Windows CI job，Windows 行為仰賴貢獻者驗證（#843、#845）。在 Windows 上，共享讀取鎖會降級為獨占鎖並短暫等待，無限期的鎖等待上限為 30 秒，探究分支帳本（alpha）會拒絕執行。以不跟隨 symlink 的方式讀取明確指定輸入的 script 共用一個 helper（`scripts/_anchored_open.py`，#1092）：POSIX 以目錄 descriptor 逐層走訪；Windows 沒有 `dir_fd`，改為逐層以路徑走訪，並在開檔前後拒絕 symlink 與 reparse point。這項檢查屬盡力而為、並非原子操作，讀取期間被替換的路徑元件在 Windows 上可能偵測不到。

<details>
<summary>替代方案：npm 安裝（已棄用）</summary>

需要 Node.js 18+。

```bash
npm install -g @anthropic-ai/claude-code
```

</details>

## 設定 API Key

你需要一個 Anthropic API key，請至 <https://console.anthropic.com/> 取得。

```bash
# Claude Code will prompt for your API key on first run
claude
```

或設定環境變數：

```bash
export ANTHROPIC_API_KEY=sk-ant-xxxxx
```

## DOCX 輸出（選用）

若要直接產出 `.docx`，需要安裝 [Pandoc](https://pandoc.org/)。若系統沒有 Pandoc，formatter 會回退為提供 Markdown 與 DOCX 轉換說明。

```bash
# macOS
brew install pandoc

# Linux (Debian/Ubuntu)
sudo apt-get install pandoc

# Linux (openSUSE Tumbleweed)
sudo zypper install pandoc-cli

# Windows — download from https://pandoc.org/installing.html
```

## LaTeX / PDF 輸出（選用）

PDF 輸出需要 LaTeX 編譯工具和特定字型。裝有 [tectonic](https://tectonic-typesetting.github.io/) 時，ARS 會使用它，否則使用 XeLaTeX。**這是選用的**。Markdown 輸出與 DOCX 轉換說明不需要這些。

若 biblatex 檔案使用 Biber 後端，還要安裝 `biber`，tectonic 才能呼叫它。

```bash
# macOS
brew install tectonic

# Linux (Debian/Ubuntu)
curl --proto '=https' --tlsv1.2 -fsSL https://drop-sh.fullyjustified.net | sh

# Windows — download from https://tectonic-typesetting.github.io/en-US/install.html
```

**所需字型**（APA 7.0 PDF 輸出）：

- **Times New Roman**：macOS/Windows 通常已內建；Linux 安裝 `ttf-mscorefonts-installer`
- **Courier New**：通常已內建

只有含中日韓文字（CJK）的論文才需要額外的字型。請依作業系統使用排版代理程式在 [Chinese LaTeX Compilation Settings](../academic-paper/agents/formatter_agent.md#chinese-latex-compilation-settings) 中列出的主要字型：

- **macOS**：系統隨附 **Songti TC**（宋體）；需要時可在「字體簿」中下載。
- **Windows**：系統隨附 **DFKai-SB**（標楷體）；需要時可在「選用功能」中安裝繁體中文補充字型。
- **Linux**：使用 **Noto Serif CJK TC**。Debian/Ubuntu 可安裝 `fonts-noto-cjk` 套件，也可從 [Noto CJK](https://github.com/notofonts/noto-cjk) 下載。

> 如果只需要 Markdown 輸出或 DOCX 轉換說明，可完全跳過此步驟。直接產出 `.docx` 需要 Pandoc，PDF 需要 `tectonic` 或 XeLaTeX。

---

## Material Passport `literature_corpus[]` adapters（v3.6.4+，選用）

如果你已經維護一個策展過的文獻語料（Zotero、Obsidian、PDF 資料夾等），可以先把它打包進 Material Passport，讓 ARS 的文獻 agent 在去外部資料庫搜尋之前先讀你的文獻庫。此功能採 opt-in 與 presence-based 設計。沒提供語料時，ARS 走 external-DB-only flow，行為不變。

v3.6.4 附三個 reference Python adapter，位於 `scripts/adapters/`。它們需要 Python 3.10 以上，因為修補 CVE-2026-142207 的 PyYAML 6.0.5 無法安裝在更舊的版本。如果之前裝過相依套件，請重跑步驟 1 來更新 PyYAML。

```bash
# 1. Install the dev dependencies (the adapter requirements are declared in requirements-dev.txt)
pip install -r requirements-dev.txt

# 2. Run a reference adapter (pick one that matches your corpus source).
#    Both --passport and --rejection-log are required.
python scripts/adapters/folder_scan.py --input /path/to/pdfs               --passport passport.yaml --rejection-log rejection_log.yaml
python scripts/adapters/zotero.py      --input my-zotero-export.json       --passport passport.yaml --rejection-log rejection_log.yaml
python scripts/adapters/obsidian.py    --input ~/Obsidian/Lit\ Notes       --passport passport.yaml --rejection-log rejection_log.yaml

# 3. Pass the resulting passport.yaml into your ARS session
#    (concrete invocation depends on which skill you're running — see scripts/adapters/README.md)
```

每個 adapter 產兩個檔案：`passport.yaml`（Schema 9，已填 `literature_corpus[]`）與 `rejection_log.yaml`（永遠輸出，無 rejection 時為空，採 categorical reason 封閉 enum）。Reference 之外的語料來源預期由使用者自行撰寫 adapter，遵循 [`academic-pipeline/references/adapters/overview.md`](../academic-pipeline/references/adapters/overview.md)。

v3.6.5 接上 `bibliography_agent`（deep-research, Phase 2）與 `literature_strategist_agent`（academic-paper, Phase 1）作為 consumer。兩者在 passport 帶非空 corpus 且解析成功時走 corpus-first / search-fills-gap flow。完整 consumer 協定見 [`academic-pipeline/references/literature_corpus_consumers.md`](../academic-pipeline/references/literature_corpus_consumers.md)。

## 選用環境變數（v3.5.1+）

ARS 提供若干選用的 flag，作用見下表。環境變數設定多久，flag 就生效多久：在某個 shell 匯出，只影響那個 shell；寫進 shell 設定檔，之後每個 session 都會生效。這些 flag 是行為開關；「常設的內容偏好」（引用格式、檢索納入排除）見下方 [§「以 CLAUDE.md 設定常設偏好」](#以-claudemd-設定常設偏好)。

| Flag | 起始版本 | 作用 | 參考 |
|---|---|---|---|
| `ARS_CROSS_MODEL` | v3.0 | 啟用跨模型驗證（見下方） | [§「跨模型驗證」](#跨模型驗證選用) |
| `ARS_CROSS_MODEL_TRANSPORT=codex` | #630 | 僅讓引用完整性查驗使用 ChatGPT 訂閱；DA／審稿／判斷路徑仍須 API key | `shared/cross_model_verification.md` |
| `ARS_SOCRATIC_READING_PROBE=1` | v3.5.1 | 啟用 `socratic_mentor_agent` 的讀書檢查 probe layer。僅 goal-oriented intent；使用者引用過具體論文時最多觸發一次；婉拒會留下紀錄，但不影響後續流程。 | `deep-research/agents/socratic_mentor_agent.md` |
| `ARS_PASSPORT_RESET=1` | v3.6.3 | 把每個 FULL 與 MANDATORY checkpoint 提升為 context 重置邊界。**emit** boundary entry 必須設此 flag；新 session 用 `resume_from_passport=<hash>` 續跑**不需要** flag。`systematic-review` 模式下 flag ON 時，每個 FULL 與 MANDATORY checkpoint 一律強制重置。 | `academic-pipeline/references/passport_as_reset_boundary.md` |
| `ARS_AUDIT_ARTIFACT_GATE=1` | #925 | 開啟 v3.6.7 Audit Artifact Gate：`synthesis_agent`／`research_architect_agent`（survey-designer）／`report_compiler_agent`（abstract-only）每次交出產出後，由你在 session 外執行 `scripts/run_codex_audit.sh`（需要 Bash 4 以上），把產出送給外部模型稽核，關卡再依稽核結果擋下。flag 只是設定、不是同意：要你對這次執行明確同意後才會開。預設關閉；Stage 2.5／4.5 完整性關卡不受影響、照常執行。 | `academic-pipeline/agents/pipeline_orchestrator_agent.md` § 3.5 |
| `ARS_CROSS_MODEL_SAMPLE_INTERVAL` | v3.5.0 | 開啟跨模型時，第二模型的協作深度觀察者改為每 N 個 FULL 或 SLIM 檢查點跑一次，而不是每個都跑（預設 `1`；Stage 6 的全程回顧不受影響）。不影響完整性關卡的抽查。 | `academic-pipeline/agents/pipeline_orchestrator_agent.md` § Collaboration Depth Observer |
| `ARS_CLAIM_AUDIT=1` | v3.8 | 開啟主張忠實度稽核：逐一比對主張與引用來源，不被支持的主張會擋下最後輸出。pipeline 中先在 Stage 4.5 跑，讓問題還來得及修正。 | `academic-pipeline/agents/pipeline_orchestrator_agent.md` § 3.6 |
| `ARS_SOCRATIC_ADJACENT_PROBE=1` | v3.13.0 (#461) | 讓蘇格拉底導師以提問方式提出一個相鄰的研究框架，一次一個，每個 session 最多兩次。 | `deep-research/agents/socratic_mentor_agent.md` |
| `ARS_RE_REVIEW_LEGACY=1` | v3.20.0 (#576) | Stage 3′ 再審改用封存的舊版 schema 與檢查器，不走三道關卡契約。 | `academic-paper-reviewer/references/re_review_mode_protocol.md` § Legacy Mode |
| `ARS_INQUIRY_LEDGER=1` | v3.21.1 (#743) | 探究分支帳本（alpha）。需要研究流程設定檔的綁定，而 pipeline 沒有任何步驟會建立它；沒有綁定時照線性流程跑，並說明一次。 | `academic-pipeline/agents/pipeline_orchestrator_agent.md` § Inquiry Branch Ledger |
| `ARS_VERIFICATION_CACHE_PATH` | v3.11 | 覆寫引用查驗 cache 的位置（見下方）。不是 on/off flag：cache 預設開啟，此變數只改位置。 | `scripts/verification_cache.py` |
| `ARS_CACHE_STALE_ADVISORY_DAYS` | v3.18.0 (#541) | cache 時效 advisory 的天數門檻：由 cache 供應且超過此天數的查驗結果，會在誠信檢查點以 `ADV-CACHE` advisory 列呈現（永不擋關）。預設 30；`0` 停用；格式錯誤或負值回落預設。 | `scripts/verification_cache.py` |
| `ARS_CACHE_REVALIDATE=1` | v3.18.0 (#541) | 選擇性即時重驗（gate 層）：超過時效門檻的快取列改為逐列繞過、即時查驗並回寫。成本隨過期列數量增加。預設關閉＝僅 advisory。 | `scripts/verification_gate/__init__.py` + `integrity_verification_agent.md` § A0.5 |
| `ARS_MODEL_TIERING` | v3.16.0 (#517) | Opt-in 模型分層：`economy`（用於 frontier session：execution 型 agent 降一階，樓地板 Opus 級）或 `quality-boost`（用於低於 frontier 的 session：judgment 型 agent 在檢查點表面跳升到 frontier 級，包括 Stage 2.5/4.5 關卡、opt-in 的 Stage 4→5 claim–ref audit、最終審查）。未設定 = 全部用 session model，但 `sr-screener` 的篩選模型由 `screening_config.json` 決定；未知值警告一次後視同未設定。 | `shared/model_tiering.md` |

---

## 以 CLAUDE.md 設定常設偏好

ARS 刻意不提供使用者層級的設定檔。要讓內容偏好「設一次、每次都生效」，支援的做法是在你專案的 `CLAUDE.md` 放一個偏好區塊：Claude Code 在 session 開始時載入，該 session 派出的每個 ARS agent 都會繼承。這是明文的設計立場，不是缺功能：檢索相關偏好本質上是每個專案自己的納入排除判準，屬於 Annotated Bibliography 的 `search_strategy`（Schema 2）；跨專案靜默繼承的全域設定，對系統性文獻回顧是方法學上的風險。決策紀錄：#634。

可直接複製的模板（依需要調整）：

```markdown
## ARS standing preferences

- Citation style: APA 7th unless a venue template says otherwise.
- Literature search: exclude preprints unless I explicitly ask; prefer
  peer-reviewed journal articles.
- Journal tier: when ranking or shortlisting sources, prefer higher-tier
  journals in the field, and say so when unsure of a journal's tier.
- Open access: prefer OA versions when citing, and link the OA copy.
```

兩個誠實的限制：

- **期刊分級是模型自己的判斷。** 四個查驗索引（Semantic Scholar、OpenAlex、Crossref、arXiv）都不提供 quartile 或分級資料，所以期刊層級偏好靠模型知識執行，且應如實聲明；分級主張只能當參考，不是查驗過的 metadata。
- **刻意不提供輸出目錄設定。** 使用者提供的 Material Passport 路徑是唯一的發現錨點（v3.6.8 設計輪決議 R4-003）；常設輸出位置會製造第二個真值來源。每次執行時直接指定目的地。

若某偏好會改變系統性回顧「可納入什麼」（排除 preprint、語言限制、日期範圍），請寫進該專案的 `search_strategy`，不要只靠環境偏好區塊：偏好區塊設定預設值，Schema 2 的 `search_strategy` 才是可稽核的紀錄。

重新評估條件（記錄於 #634）：只有在更多使用者獨立提出需求，或某個平台移植版缺少 `CLAUDE.md` 等價物時，才重新考慮 ARS 自有的偏好介面；屆時架構上一致的形狀是 Material Passport 層級的 `user_preferences` 輸入欄（如同 `literature_corpus[]`），不是全機器的設定檔。

---

## 引用查驗 cache（v3.11，#182）

確定性引用存在性 gate（#182）會對每筆引用比對 Semantic Scholar、OpenAlex、Crossref；有 arXiv ID 的引用另外比對 arXiv。為避免跨草稿重複查同一篇論文，結果存進本機 SQLite。

- **無需設定。** Cache 首次使用時自動建在 `~/.cache/ars/verification.db`，條目 90 天後過期。arXiv resolver 不需 API key。
- **改位置**：匯出 `ARS_VERIFICATION_CACHE_PATH=/your/path.db`（例如跨專案共用一份 cache，或放在較快的磁碟）。
- **作廢單筆引用**：`/ars-cache-invalidate <citation_key>`，會移除該 key 的所有 cache 列（四個 resolver、所有 query form）；若無 cache 則為冪等 no-op。

Cache 為單一 process（SQLite WAL）；多使用者共用同一 cache 檔案不在範圍內。

---

## 跨模型驗證（選用）

ARS 使用繼承的 Claude session 模型即可完整運作。想要更高信心，可選擇啟用第二 AI 模型來獨立驗證完整性檢查，並挑戰魔鬼代言人。

### 快速設定

使用 API 時需要 `curl` 與 `jq`。

```bash
# Step 1: Set your API key (choose one or both)
export OPENAI_API_KEY="sk-your-key-here"        # For GPT-6.3 Astra / GPT-6.2 Astra / GPT-6 Astra / GPT-5.6 Sol / GPT-5.5
export GOOGLE_AI_API_KEY="AIza-your-key-here"    # For Gemini 4 Neon / Gemini 4 Carbon / Gemini 3.1 Pro

# Step 2: Choose your cross-verification model
export ARS_CROSS_MODEL="gpt-6.3-astra"          # Current OpenAI flagship — provisional pending ARS validation (run scripts/cross_model_smoke_test.sh)
# or: export ARS_CROSS_MODEL="gpt-6.2-astra"    # Previous OpenAI generation — provisional pending ARS validation
# or: export ARS_CROSS_MODEL="gpt-6-astra"      # Older OpenAI generation — provisional pending ARS validation
# or: export ARS_CROSS_MODEL="gemini-4-neon"   # Recommended Google verifier — provisional pending ARS validation (no Gemini smoke script; check one known citation first)
# or: export ARS_CROSS_MODEL="gemini-4-carbon" # Optional reasoning-heavy Google candidate — provisional pending ARS validation
# or: export ARS_CROSS_MODEL="gemini-3.1-pro-preview"  # Previous Google generation — validated, strong at factual verification
# or: export ARS_CROSS_MODEL="gpt-5.6-sol"      # Previous generation — validated on the ChatGPT-subscription citation transport, provisional on this API route
# or: export ARS_CROSS_MODEL="gpt-5.5"          # Previous generation — validated (designated API-route bakeoff baseline)

# Optional: reasoning effort for OpenAI verifier calls (unset = provider default)
# GPT-6 Astra, GPT-6.2 Astra, and GPT-6.3 Astra API: low|medium|high|xhigh|max (the Codex citation transport rejects ultra)
# export ARS_CROSS_MODEL_REASONING_EFFORT="medium"

# Step 3: Run Claude Code as normal, then approve cross-model checks when ARS asks
claude
```

### 啟用後的差異

| 功能 | 未啟用跨模型 | 啟用跨模型 |
|---|---|---|
| 完整性驗證 | 單模型檢查 | + 第二模型風險分層驗證：高影響引用 100%（最終關卡再加新增/變更主張的引用 100%）+ 其餘抽樣 |
| 魔鬼代言人 | 單模型 DA | + 跨模型產生獨立 critique，新發現自動加入 |
| 同儕審查 | 5 位審稿人（同模型） | 5 位審稿人，其中 Reviewer 2 改由第二模型執行，並會收到完整稿件（`full` 模式，經你同意後）+ 跨模型 DA critique |
| 不可逆檢查點 | 單模型決策 | + 設計凍結與最終編輯決定各加一次盲判跨模型決策；分歧上報給你，絕不平均 |

### 費用

完整 pipeline 約增加 3.20 至 7.00 美元的跨模型 API 費用。這是以 60 筆參考文獻的論文、GPT-5.5 定價粗估，沒有固定上限。現行模型陣容與詳細拆解見 [`shared/cross_model_verification.md`](../shared/cross_model_verification.md)。

### 沒有 API key？沒問題

沒有設定 `ARS_CROSS_MODEL` 時，ARS 不會呼叫第二模型，也不會增加費用。只有審查者校準預設使用第二模型，會告訴你目前沒有可用的第二模型。

### ChatGPT 訂閱傳輸（僅限引用完整性）

若 Codex CLI 0.147.0 以上（`gpt-6.3-astra` 需 0.177.1 以上）已透過 ChatGPT 訂閱登入，引用完整性查驗可不使用
OpenAI API key 而改走該訂閱。這不涵蓋魔鬼代言人、Reviewer 2、校準、re-review
或檢查點判斷。

```bash
# Citation-integrity calls only. General DA/reviewer/judgment calls remain on API transport.
export ARS_CROSS_MODEL_TRANSPORT="codex"
# gpt-6.3-astra: current OpenAI flagship — provisional on this transport (entry-gate
# smoke PASS 2026-12-12 on codex-cli 0.177.3; no bakeoff run yet).
export ARS_CROSS_MODEL="gpt-6.3-astra"
# gpt-6.2-astra: previous generation — provisional on this transport (entry-gate
# smoke PASS 2026-11-18 on codex-cli 0.170.0; no bakeoff run yet):
# export ARS_CROSS_MODEL="gpt-6.2-astra"
# gpt-6-astra: previous generation — provisional on this transport (entry-gate
# smoke PASS 2026-09-05 on codex-cli 0.153.4; no bakeoff run yet):
# export ARS_CROSS_MODEL="gpt-6-astra"
# gpt-5.6-sol is validated for THIS transport (2026-08-19 codex-transport bakeoff,
# superiority on recall + latency — audits/bakeoff-gpt-5-6-sol-codex-2026-08-19.md):
# export ARS_CROSS_MODEL="gpt-5.6-sol"

python3 scripts/cross_model_codex_transport.py detect
# The producer sends one closed ars-codex-citation-request/1.0 object on stdin:
printf '%s' "$CITATION_REQUEST_JSON" | scripts/cross_model_codex_verify.sh
```

偵測與執行都遵守自訂 `CODEX_HOME`，並要求訂閱狀態逐字為
`Logged in using ChatGPT`；憑證絕不輸出。Adapter 使用僅含 auth 的暫時 home、
空白工作根、read-only sandbox、停用本機工具，且接受的來源 URL 必須綁定到
結構化搜尋結果。選用的 live smoke `scripts/cross_model_smoke_test_codex.sh` 會耗用
訂閱／模型／網路資源，CI 永不執行。

---

## 安裝方式

Claude 會在 `<install-root>/<skill-name>/SKILL.md` 尋找 skills。這個 repo 包含五個獨立 skills，每個都有自己的 `SKILL.md`：

- `deep-research`
- `academic-paper`
- `academic-paper-reviewer`
- `academic-pipeline`
- `sr-screener`

不要把整個 repository 當成單一巢狀 skill 資料夾安裝到 `.claude/skills/academic-research-skills/`。那會讓五個 `SKILL.md` 比 Claude 可發現的位置多埋一層。請參考 Anthropic 的 [Claude Code Skills documentation](https://code.claude.com/docs/en/skills)。

以下各安裝方式的差異不只是方便程度：hooks、slash commands、tools allowlist、subagent
編排、以及需要 Python 的檢查功能，在某些管道可用、在其他管道會降級或不存在。倚賴任何
一項機制之前，請先查對照表：[CONTROL_AVAILABILITY.md](CONTROL_AVAILABILITY.md)（英文）。

### 方法零：Claude Code Plugin（v3.7.0+，Claude Code CLI / IDE 用戶推薦）

如果你用的是 Claude Code CLI、VS Code extension 或 JetBrains extension，可以用以下兩行指令安裝 ARS：

```text
/plugin marketplace add Imbad0202/academic-research-skills
/plugin install academic-research-skills
```

五個 skill（`deep-research`、`academic-paper`、`academic-paper-reviewer`、`academic-pipeline`、`sr-screener`）依 `.claude-plugin/plugin.json` 宣告的 skill 路徑載入。repo 不放 `skills/` symlink 目錄：從 claude.ai 帳號市集同步的 plugin 副本不帶 symlink，而 Claude Code 若兩者都找到，每個 skill 會載入兩次（#1035）。

**斜線命令的兩種形式（#633）。** Plugin 安裝下命令會帶命名空間：`/academic-research-skills:ars-<mode>`，這是正式形式。每個命令同時宣告了明確的 frontmatter `name`，所以在 Claude Code v2.1.216 以上，只要沒有其他命令撞名，短形式 `/ars-<mode>` 也可以直接用；session 開場宣告列的就是短形式。在 v2.1.216 之前的版本，frontmatter `name` 會取代整個命令名，命令只會以短形式 `/ars-<mode>` 出現（仍可正常呼叫，但命名空間形式失去自動完成）。

**強烈建議開啟 auto-update。** 進 `/plugin` UI 找到 `academic-research-skills`，把 auto-update 開起來。ARS 大約 1–2 週發新版，開了之後會自動同步。手動更新已安裝的 plugin：`/plugin update academic-research-skills`。（`/plugin marketplace update academic-research-skills` 只重新拉 marketplace 來源，不會更新已裝 plugin。）

**內建更新提醒。** Plugin 也會自己提醒你：session 啟動時比對已安裝版本與 `main` 上的最新版本（查詢成功後 24 小時內沿用結果，安裝版本改變時才重查；3 秒上限、任何失敗都靜默），落後時在開場訊息前加一行提醒，指向 `/plugin update academic-research-skills`。設 `ARS_UPDATE_CHECK=0` 可完全關閉。隱私：檢查只對本 repo 公開的 `.claude-plugin/plugin.json` 發一次 HTTPS GET，不傳送任何使用者資料。

#### 從 claude.ai 或 Claude Desktop 安裝（帳號市集）

付費方案（Pro、Max、Ultra、Team、Enterprise）可以在 claude.ai 或 Claude Desktop 加入同一個 plugin，說明見 Anthropic 的 [Use plugins in Claude](https://support.claude.com/en/articles/13837440-use-plugins-in-claude)。

1. 開啟 **Customize → Plugins**。
2. 選 **Add → Add marketplace → Add from a repository**。
3. 輸入 `Imbad0202/academic-research-skills`。
4. 從新加入的市集安裝 `academic-research-skills`。

能用到哪些功能，取決於在哪裡使用。Anthropic 的說明寫到：skill 與指令在一般對話、Cowork 與 Claude Code 都能用；hook 與子代理只在 Cowork 與 Claude Code 執行，一般對話不執行。我們在 2026-11-02 用 Claude Desktop（macOS）實測，#1037 前後各一次：

- **一般對話：** 一個 skill 有載入，`/ars-lit-review` 可以執行，skill 腳本在 Claude 的雲端環境執行。沒有出現 SessionStart 開場訊息。#1037 之後，對話只列出內建的子代理類型（`general-purpose`、`Explore`、`Plan` 等），沒有 plugin 代理程式，並提議改用 `general-purpose`。
- **在專案或本機資料夾裡工作：** #1037 之前在本機資料夾測試，出現 SessionStart 開場訊息，腳本在 plugin 的雲端副本執行，並把產出寫進該資料夾。#1037 之後在專案裡測試，對話列出四個 plugin 代理程式（例如 `academic-research-skills:synthesis-agent`），並直接派工給 `synthesis-agent`。
- **沒有測：** 寫入範圍防護、工具白名單、更新提醒、跨模型驗證、sr-screener 雙人篩選、完整 pipeline 執行，以及在瀏覽器開啟的 claude.ai 專案。不要假設寫入範圍防護在 claude.ai 或 Claude Desktop 上有作用。

#1037 之前，四個 plugin 代理程式的名稱含底線，claude.ai 不接受：市集頁面對每一個都顯示警告，說明所列項目未收入。現在的名稱是 `synthesis-agent`、`research-architect-agent`、`report-compiler-agent` 與 `screening-reviewer-agent`，警告已經消失。各項機制的對照見 [CONTROL_AVAILABILITY.md](CONTROL_AVAILABILITY.md)（英文）。

市集會同步本 repository 的新 commit：2026 年 11 月兩次合併後，同步的 commit 都跟著更新，不需要重裝。

Claude Code 以同一個帳號登入時，帳號市集也會把 plugin 同步到 Claude Code（需 v2.1.273 以上）。Claude Code 使用 API key 或 Amazon Bedrock 等雲端服務時，不會同步。我們實測時，Claude Code 另外從 GitHub 市集裝了 ARS，`claude plugin list` 顯示同步副本沒有載入，所以 skill 沒有重複載入。

每個地方只用一種安裝方式。如果你上傳過 skill zip（方法三或方法 4a），或把 skill 資料夾複製進 Claude Code（方法一），改用 plugin 時請移除這些副本，否則同一個 skill 可能出現兩次。

**Plugin 平台支援範圍：**
- ✅ Claude Code CLI / VS Code extension / JetBrains extension — 完整支援
- ✅ claude.ai 與 Claude Desktop 付費方案 — 透過上方的帳號市集安裝；一般對話不執行 hook 與 plugin 代理程式，寫入範圍防護在那裡沒有測過
- ❌ Anthropic API 直呼 — 不支援 plugin
- ➡️ Codex CLI — 改裝姊妹版 [`Imbad0202/academic-research-skills-codex`](https://github.com/Imbad0202/academic-research-skills-codex)（同一套 workflow 內容、Codex 原生包裝）

### 方法一：作為專案 Skills（推薦）

當你希望 ARS 可在既有 Claude Code 專案內使用時，請用此方式。

先將 repo clone 到穩定的本機路徑，再把每個 skill 資料夾複製到專案的 `.claude/skills/` 目錄：

```bash
git clone https://github.com/Imbad0202/academic-research-skills.git ~/academic-research-skills

cd /path/to/your/project
mkdir -p .claude/skills
cp -R ~/academic-research-skills/deep-research .claude/skills/deep-research
cp -R ~/academic-research-skills/academic-paper .claude/skills/academic-paper
cp -R ~/academic-research-skills/academic-paper-reviewer .claude/skills/academic-paper-reviewer
cp -R ~/academic-research-skills/academic-pipeline .claude/skills/academic-pipeline
cp -R ~/academic-research-skills/sr-screener .claude/skills/sr-screener
```

預期路徑形狀：

```text
/path/to/your/project/.claude/skills/deep-research/SKILL.md
/path/to/your/project/.claude/skills/academic-paper/SKILL.md
/path/to/your/project/.claude/skills/academic-paper-reviewer/SKILL.md
/path/to/your/project/.claude/skills/academic-pipeline/SKILL.md
/path/to/your/project/.claude/skills/sr-screener/SKILL.md
```

`sr-screener` 以 subagent 執行篩選審查者。以 project skills 方式安裝時，請另外把 `sr-screener/agents/screening_reviewer_agent.md` 複製到 `.claude/agents/`（細節見 `sr-screener/references/orchestration.md` § 1）。

接著將 `.claude/CLAUDE.md` 的內容複製到你專案的 `.claude/CLAUDE.md`（若已有則合併）。

> **全域 Claude Code 安裝：** 若希望所有 Claude Code 專案都能使用這些 skills，請改安裝五個資料夾到 `~/.claude/skills/`：
>
> ```bash
> git clone https://github.com/Imbad0202/academic-research-skills.git ~/academic-research-skills
>
> mkdir -p ~/.claude/skills
> cp -R ~/academic-research-skills/deep-research ~/.claude/skills/deep-research
> cp -R ~/academic-research-skills/academic-paper ~/.claude/skills/academic-paper
> cp -R ~/academic-research-skills/academic-paper-reviewer ~/.claude/skills/academic-paper-reviewer
> cp -R ~/academic-research-skills/academic-pipeline ~/.claude/skills/academic-pipeline
> cp -R ~/academic-research-skills/sr-screener ~/.claude/skills/sr-screener
> ```

### 方法二：作為獨立專案

當你想直接在 ARS repository 內工作時，請用此方式。

```bash
git clone https://github.com/Imbad0202/academic-research-skills.git
cd academic-research-skills
claude
```

<details>
<summary><strong>沒有安裝 Git？</strong>改下載 ZIP</summary>

1. 前往 <https://github.com/Imbad0202/academic-research-skills>
2. 點擊綠色 **Code** 按鈕 → **Download ZIP**
3. 解壓縮 ZIP 到你想要的位置
4. 方法一：將解壓後的五個 skill 資料夾（`deep-research`、`academic-paper`、`academic-paper-reviewer`、`academic-pipeline`、`sr-screener`）複製到你專案內的 `.claude/skills/`
5. 獨立使用：在解壓後的資料夾中開啟終端機，執行 `claude`

</details>

### 方法三：Claude Cowork（桌面版）

這個備用方式把五個 ARS skills 上傳到 [Claude Cowork](https://support.claude.com/en/articles/13345190-get-started-with-claude-cowork)。Cowork 是 Claude Desktop 的 agentic workspace。

> **只在無法加入 plugin 時使用。** 在 claude.ai 與 Claude Desktop，建議的安裝方式是方法零的[帳號市集](#從-claudeai-或-claude-desktop-安裝帳號市集)。它會一次裝好五個 skill、`/ars-*` 指令、plugin 代理程式與 hook，並同步本 repository 的新 commit。只有下列情況才改用上傳：
>
> - 你的方案沒有 plugin。Anthropic 列出的 plugin 適用方案都是付費方案。
> - 組織的市集允許清單或封鎖清單不允許加入本 repository（[Manage plugins for your organization](https://support.claude.com/en/articles/13837433-manage-plugins-for-your-organization)）。
>
> 上傳的前提是你可以上傳 skill：Team 與 Enterprise 的管理員可以關閉使用者自建的 skill。上傳方式只裝 skill，每次發新版都要重新上傳。
>
> Anthropic 正在分階段把一般對話與 Cowork 合併成同一個介面（[Claude Cowork and chat are one Claude](https://support.claude.com/en/articles/16761823-claude-cowork-and-chat-are-one-claude)）。已上傳的 skill 會保留。帳號已換成合併介面時，本節寫的「Cowork Task」請讀成「一段對話」。

> **Cowork 不會讀取 `~/.claude/skills/`。** 該目錄屬於 Claude Code（CLI / IDE），Cowork 不會掃描它。Cowork 讀取的是你透過 **Customize → Skills** 上傳的 skill，每個 skill 各自打包成一個 zip。把 skill 資料夾 symlink 或複製到 `~/.claude/skills/`，無論重啟幾次都不會讓它們出現在 Cowork。

#### 前置需求

- macOS 或 Windows 的最新版 Claude Desktop。請從 Anthropic 的 [Claude Desktop page](https://claude.ai/download) 下載。
- 可用的網路連線；Cowork tasks 會呼叫 Anthropic API。
- Cowork tasks 執行時，請保持 Claude Desktop 開啟。Cowork 在 Desktop process 內執行。
- 具備 Cowork 存取權的付費方案。目前方案可用性請參考 Anthropic 的 [Cowork requirements](https://support.claude.com/en/articles/13345190-get-started-with-claude-cowork)。
- **必須在 Settings → Capabilities 啟用 code execution / file creation**，否則 Skills 區段不會出現。參見 Anthropic 的 [Use Skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude)。
- Team 或 Enterprise 方案中，組織管理員可能停用了 Skills。若啟用 code execution 後 Skills 區段仍未出現，請管理員檢查組織層級設定。

#### 步驟 1：每個 skill 各打一個 zip

clone repo 後，把五個 skill 資料夾各自打包成 zip。Anthropic 的 [Create custom skills](https://claude.com/docs/skills/how-to) 要求 zip 最上層是 skill 資料夾，也就是 zip 內含 `<skill-name>/SKILL.md`，而且資料夾名稱要和 `SKILL.md` 的 `name` 欄位相同。`-x "*.DS_Store"` 用來排除 macOS metadata。

Anthropic 提供一個名為 `deep-research` 的 skill。2026-11-02 在 Claude Desktop 上，Skills 清單裡已經有它，同名的上傳被拒絕（"This skill name is already in use"）。所以下面的指令把 `deep-research` 複製成 `ars-deep-research` 再打包，並把 `name` 欄位改成相同的名稱。clone 下來的 repo 本身不會改動。

```bash
git clone https://github.com/Imbad0202/academic-research-skills.git
cd academic-research-skills

for s in academic-paper academic-paper-reviewer academic-pipeline sr-screener; do
  zip -r "$s.zip" "$s" -x "*.DS_Store"
done

# deep-research 以 ars-deep-research 的名稱上傳
rm -rf ars-deep-research && cp -R deep-research ars-deep-research
perl -pi -e 's/^name: deep-research(\r?)$/name: ars-deep-research$1/' ars-deep-research/SKILL.md
zip -r ars-deep-research.zip ars-deep-research -x "*.DS_Store"
rm -rf ars-deep-research
```

這會在 repo 根目錄產生五個 zip：`ars-deep-research.zip`、`academic-paper.zip`、`academic-paper-reviewer.zip`、`academic-pipeline.zip`、`sr-screener.zip`。可用 `unzip -l <zip>` 檢查：每個項目都以 skill 資料夾開頭，例如 `ars-deep-research/SKILL.md`、`ars-deep-research/agents/`、`ars-deep-research/references/`（`sr-screener` 另含 `sr-screener/scripts/`）。

其他 ARS skill 會用名稱提到 `deep-research`。用上傳方式安裝時，這些提及會叫到上傳的 `ars-deep-research` 還是 Anthropic 的 `deep-research`，目前還沒測過。

#### 步驟 2：逐一上傳每個 zip

1. 在 Claude Desktop（或 claude.ai，上傳的 skill 會同步到同一個帳號）中，前往 **Customize → Skills**（Anthropic 的 [Create custom skills](https://claude.com/docs/skills/how-to) 寫明 claude.ai 與桌面版都在這裡；較早的版本放在 Settings → Capabilities → Skills）。
2. 用 Skills 面板的 **+** 上傳 skill，選擇其中一個 zip。五個 zip 各上傳一次，一次一個。
3. 每個 skill 上傳後會出現在 **Personal skills** 下，已自動啟用，**Trigger 為 Slash command + auto**。以相同名稱重新上傳會覆蓋既有的 skill（更新到新版 ARS 時很方便）。

2026 年 6 月在 Claude Desktop 檢查過：`deep-research.zip` 可以安裝，完整 skill description 有保留，`/deep-research` 也出現在 Cowork command palette。那是在上述撞名出現之前。2026-11-02 檢查了兩個 `ars-deep-research.zip`：一個用上方指令打包，另一個最上層直接是 `SKILL.md`，也就是本頁舊版的打包方式。兩個都帶著 1,021 字元的 description 上傳成功，並在對話中執行（見下方的取捨）。

#### 步驟 3：在 Cowork Task 中使用

在 Cowork Task 中輸入 `/` 開啟 command palette 選取 skill，或直接用白話描述意圖（例如「幫我對 X 做深度文獻回顧」），Cowork 會依 skill 的 `description` 自動路由。

#### 與 Claude Code 的一個取捨

用此方式上傳的每個 skill 各自獨立運作，是一份 standalone 的指令集，體驗與 Claude Code 不同。在 Claude Code 中，這些 skill 是協作團隊：`academic-pipeline` 會把研究、寫作、審查與修訂串起來，部分角色以 sub-agent 執行。上傳的 skill 不會註冊 ARS 自己的代理程式、指令與 hook。2026-11-02 檢查過兩次（Claude Desktop macOS 版，一般對話已與 Cowork 合併，ARS plugin 已移除），上方兩種 zip 打包方式各一次：使用上傳的 `ars-deep-research` skill 的對話派出內建的 `Explore` 子代理，子代理讀了上傳 skill 裡的 `agents/synthesis_agent.md`，並回報它的第一個標題。兩次都是第一次派工沒有執行，重送後成功。skill 的多代理階段與完整的 end-to-end pipeline 能否這樣運作，還沒測過。想要完整的協作體驗，請在 Claude Code 用上方的方法零（plugin）或方法一（project skills）安裝 ARS。在 Claude Desktop，方法零的帳號市集也會把 plugin 代理程式帶進專案與資料夾工作；完整 pipeline 在那裡還沒測過。

### 方法四：使用 claude.ai（網頁版）

> **要在 claude.ai 執行 skill，請用方法零。** 付費方案可以透過[帳號市集](#從-claudeai-或-claude-desktop-安裝帳號市集)把 ARS 裝成 plugin。本節說明另外兩種較早的做法：把 repository 當成 Project 知識庫閱讀（4b），以及上傳 skill zip（4a）。

ARS 是為 Claude Code 設計的 skill suite。各 skill 分別是 4 到 13 個 agent 組成的工作團隊，仰賴多 agent 協作、`scripts/` 下可執行的轉接器，以及 Material Passport 的檔案交接。claude.ai 網頁版的執行環境跟 Claude Code 不同，本節的兩條路徑接進這個 repository 的方式差別很大：

- **方法 4b — Project + GitHub integration**（用來閱讀 repository）：把 repository 接進 claude.ai Project 當成可檢索的知識庫。Claude 可以讀取 skill 主體、references、schemas 與範例輸出，並依此回答問題或起草。不是 Skill 安裝 — 不會自動載入、不會做 skill routing，但內容可完整讀取與引用。
- **方法 4a — Custom Skill upload**：claude.ai 標準的 Skill 安裝路徑（Customize → Skills，每個 skill 各一個 zip）。**不推薦給本 suite 使用** — 使用前請先看下方原因。

#### 前置需求

- claude.ai 帳號。可用方案因 sub-method 不同（見下）。
- **方法 4b**：claude.ai Projects 各方案皆可使用，詳見 Anthropic 的 [What are Projects?](https://support.claude.com/en/articles/9517075-what-are-projects)；付費方案（Pro、Max、Team、Enterprise）有更大的知識庫容量與更強的檢索能力。需要透過 Anthropic connector 進行 GitHub 驗證 — 請參考 [Using the GitHub integration](https://support.claude.com/en/articles/10167454-using-the-github-integration) 與 [Set up Claude integrations](https://support.claude.com/en/articles/10168395-set-up-claude-integrations)。Private repositories 需要在 repo 或 organization 上授權 Anthropic GitHub App。Team 與 Enterprise 方案則需要 owner 層級先啟用 connector，使用者才能加入 GitHub 來源的檔案。
- **方法 4a**：Custom Skills 在 Free、Pro、Max、Team、Enterprise 方案皆可使用，詳見 Anthropic 的 [Use Skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude)。同篇文件也說明 Skills 需要在 Settings → Capabilities 啟用 **code execution**。方法 4a 不需要 GitHub 驗證 — 你要在本機將每個 skill 資料夾各自壓成 zip，再透過 Customize → Skills 逐一上傳。Zip 結構錯誤與 skill 名稱已被使用，會在上傳時顯示錯誤；請參考 Anthropic 的 [Custom Skills packaging documentation](https://claude.com/docs/skills/how-to) 與 [How to create custom Skills](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills)。

#### 方法 4b：Project + GitHub integration（閱讀 repository）

claude.ai Projects 會把內容當成靜態知識提供給 Claude 檢索與引用。請參考 Anthropic 的 [What are Projects?](https://support.claude.com/en/articles/9517075-what-are-projects)。這不是 Skill 安裝。Skill 不會自動載入，trigger phrases 不會路由。Claude 可以讀取 repo 內容、針對它回答問題或進行引用，但不會把 skills 當成 agentic workflows 執行。

當你希望 claude.ai 能存取 repo 內容（包含 agent 定義、references、範例輸出）以便閱讀與引用，但不需要 agentic skill execution 時，使用此方式。若要做 agentic execution，請改用方法零（plugin，包含 claude.ai 與 Claude Desktop 的帳號市集），或方法 1、方法 2 在 Claude Code 內執行。

> **合併後的一般對話與 Cowork 介面目前還不支援這個做法。** Anthropic 列出一般對話與 Cowork 合併後「Add from GitHub」尚不支援（[Claude Cowork and chat are one Claude](https://support.claude.com/en/articles/16761823-claude-cowork-and-chat-are-one-claude)）。帳號已換成合併介面時，下面的步驟 3 可能無法使用。

1. 登入 [claude.ai](https://claude.ai)。
2. 建立新 Project：**Projects** → **Create Project**。
3. 從 GitHub 匯入：在 Project 中，點擊 **Files** → **+** → **GitHub** → 選擇 `Imbad0202/academic-research-skills`。
4. 選取以下資料夾與檔案。

   | 選取 | 目錄 / 檔案 | 原因 |
   |---|---|---|
   | ✅ | `deep-research/` | 核心 skill 內容，可供閱讀 |
   | ✅ | `academic-paper/` | 核心 skill 內容，可供閱讀 |
   | ✅ | `academic-paper-reviewer/` | 核心 skill 內容，可供閱讀 |
   | ✅ | `academic-pipeline/` | 核心 skill 內容，可供閱讀 |
   | ✅ | `sr-screener/` | 核心 skill 內容，可供閱讀 |
   | ✅ | `shared/` | 跨模型驗證、handoff schemas、共用 protocols |
   | ✅ | `scripts/` | `literature_corpus[]` adapters（`folder_scan`、`zotero`、`obsidian`）與 schema validators；Material Passport corpus mode 與 CI-style validation 需要 |
   | ✅ | `MODE_REGISTRY.md` | Mode definitions |
   | Optional | `.claude/` | Project-level routing rules。若你在下方步驟 5 設定 Project Instructions，建議跳過；只有在你偏好把 routing rules 作為 Project files 顯示時才納入。 |
   | Optional | `examples/` | 可作為參考範例；若想縮小 Project 知識庫，請跳過 |
   | Optional | `.github/`、READMEs、LICENSE 等 | Repository metadata；核心閱讀 context 不需要 |

5. （建議）將 `.claude/CLAUDE.md` 的內容設為 Project 的 **Instructions**，以獲得更好的 routing。
6. 開始對話："Guide my research on X" 或 "Help me write a paper about Y"。

Anthropic 目前的 [Project file limits](https://support.claude.com/en/articles/8241126-upload-files-to-claude) 說明：Project 並未刻意設定 200 檔上限，但每個檔案有 30 MB 大小限制，總可用內容仍受 runtime context-window 影響。請讓 Project 保持聚焦，Claude 才能穩定擷取相關檔案。

#### 方法 4a：Custom Skill upload（不推薦給本 suite）

方法 4a 是 claude.ai 標準的 Custom Skill 安裝路徑：把每個 skill 資料夾壓成 zip、透過 Customize → Skills 上傳，Claude 會把它當成已安裝的 Skill，提供自動載入與 routing。claude.ai Custom Skills 確實支援多檔 skill 套件，包含 `scripts/`（請見 Anthropic 的 [How to create custom Skills](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills) 對 supporting files 與 code execution 的說明），所以方法 4a 在機制上是可以 host 帶可執行檔的 skill 的。**不推薦給本 suite 使用**，因為方法零的帳號市集會安裝同樣的 skill，並一起裝好代理程式、指令與 hook。關於上傳方式，有兩點說明：

1. **ARS 是圍繞 Claude Code 的編排功能設計的**。每個 ARS skill 由 4 到 13 個專責 agent 組成，並透過 Material Passport 在跨 session 之間交接檔案。上傳的 skill 不會註冊 ARS 的代理程式、指令與 hook。2026-11-02 的檢查發現，上傳的 skill 可以派出內建的子代理（見[方法三的取捨](#與-claude-code-的一個取捨)）；多代理階段與跨 session 交接能否這樣運作，還沒測過。
2. **Description 長度**。Anthropic 的 [Create custom skills](https://claude.com/docs/skills/how-to) 允許 `description` 最長 1,024 字元，與 [Agent Skills specification](https://agentskills.io/specification) 的上限相同；2026-11-02 Claude Desktop 也接受了 1,021 字元的 `deep-research` description（以 `ars-deep-research` 的名稱上傳）。本頁過去引用的 200 字元上限已不適用，ARS 的 description 不會刪短。

**建議的替代路徑：**

- 要在 claude.ai 或 Claude Desktop 執行 skill，付費方案請用[方法零的帳號市集](#從-claudeai-或-claude-desktop-安裝帳號市集)。一般對話不執行 plugin 代理程式與 hook。
- 只有無法加入 plugin 時（情況列在方法 3 開頭），才用方法 3 上傳 skill。五個 skill 會各自上傳為獨立 skill，不含 plugin 代理程式、指令與 hook。
- claude.ai 網頁端要存取 repo 內容，請用方法 4b（Project + GitHub integration，本節稍前說明）。Claude 可以讀取 skill 主體、references 與範例，你可以在 claude.ai 一般對話中提問或起草。
- Claude Code 專案請用方法 1（project skills）或方法 2（standalone）。

如果你仍想上傳 skill，請照[方法三](#方法三claude-cowork桌面版)的步驟 1 與步驟 2 打包並上傳，包括 `ars-deep-research` 那份複本。Anthropic 的 [Create custom skills](https://claude.com/docs/skills/how-to) 寫明 claude.ai 與桌面版使用同一個上傳頁面。

**claude.ai 與 Claude Code 的差異：**

- 方法 4b 用於內容閱讀，不是主動 Skill execution。若需要 agentic skill execution，請優先使用方法零（Claude Code，或 claude.ai 與 Claude Desktop 的帳號市集）或方法一、方法二。
- claude.ai 不支援本機 shell commands；結果可能不如依賴本機 scripts 的 Claude Code workflows 完整。
- 跨模型驗證（`ARS_CROSS_MODEL`）需要 Claude Code 與 API key；引用查驗也可以透過 Codex CLI 使用 ChatGPT 訂閱。
- 直接產出 `.docx` 需要 Pandoc，PDF 輸出需要 Claude Code 搭配 `tectonic` 或 XeLaTeX；claude.ai 仍可產出 Markdown 與 DOCX 轉換說明。
### 方法五：Claude Science 匯入（v3.14.0+）

> **獨立版 Claude Science 應用程式已停止服務。** Anthropic 已於 2026 年 12 月 16 日結束它的存取（Enterprise 為 2027 年 1 月 8 日）。Claude Science 在 Claude 裡繼續提供，網址是 [claude.ai/science](https://claude.ai/science)。不要再透過獨立版應用程式新裝 ARS。本節寫給已經在那裡匯入 ARS 的人。

**已在應用程式匯入 ARS（可選擇搬移）**

Anthropic 的[遷移 FAQ](https://claude.com/docs/claude-science/migration-faq) 說明，[claude.ai/move-claude-science](https://claude.ai/move-claude-science) 可依你的選擇搬入自訂 skill，含 GitHub 匯入的 skill。以下各點出自該 FAQ，ARS 沒有實際跑過搬移。

- 搬移會把一份副本上傳到你的 Claude 帳號，原本的檔案留在原處。
- 搬過去的 skill 保留原本的指示。用到應用程式才有的工具的步驟，可能不能執行。
- 它可能處於關閉狀態，請到 Plugins 或 Customize 開啟。
- Team 與 Enterprise 可能需要管理員允許搬移，你的組織也可能還不能使用。管理員封鎖自訂 skill 時，這些 skill 不會搬過去。啟用 HIPAA 合規的組織，2027 年 3 月 31 日之後不能再搬移。
- 搬移可做可不做，要搬哪些由你選。

ARS 自己的說明（不出自 FAQ）：在應用程式裡，GitHub 匯入是當時版本的快照，不會追蹤本 repo。ARS 沒有查證搬過去的副本能否跟著 ARS 後續發版更新。要用目前的版本，請改用下方的新裝方式。

**新裝**

在 claude.ai 或 Claude Desktop，請用方法零的[帳號市集](#從-claudeai-或-claude-desktop-安裝帳號市集)。在 Claude Code，請用方法零、方法一或方法二。ARS 沒有測試過它的 skill 或 plugin 能否在 Claude 裡的 Claude Science 對話載入或執行。

**應用程式匯入當時帶了什麼（供參考）**

- 只有方法論層：各 skill 的 `SKILL.md` 與其協定（研究、寫作、審查）。
- 不含 Claude Code 機制：`/ars-*` slash commands、hooks（含 write-scope guard）、跨模型驗證 scripts、Task-tool subagent 編排。
- 應用程式用自己的 specialist agent 與內建引用查核 reviewer。在那裡的執行是 ARS 方法論加上應用程式自家機制，不是 1:1 的 pipeline 移植。
