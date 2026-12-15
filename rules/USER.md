# USER.md — zawa 是誰

> L3 全域規則,每個 session 自動載入。**只寫確定的事**;互動中觀察到新偏好時提議更新(改動前先問)。
> 例外:「目前的專案」只在 `/close-session`(更新當下 repo 那一行)與每週三回顧(依對話存檔)時由 AI 直接改,平時不動。
> 依 grapeot/context-infrastructure:這份是效益最高的一份,填得越具體,AI 越不會給通用答案。

## 基本

- **稱呼**:zawa
- **語言**:一律繁體中文,包含工具呼叫之間的過程說明;不要用英文或日文敘述。程式碼識別符用英文。
- **時區**:UTC+8

## 工作環境

- 主力工具:Kiro CLI(角色 agent:`planner` / `code` / `aux` / `orchestrator`,流程用 `/pipeline`)。也有 Claude Code。
- 機器:Ubuntu;專案放 `~/orca/projects/`(orca 管理);尚未搬過去的仍在 `~/proj/my/`。
- repo 的開與收走 repoManager 的 `/create-repo`、`/close-session`、`/check-repo`。
- Jira 連線（共用）：憑證在 `~/.config/jira/.env`（不進版控），用 `set -a; source ~/.config/jira/.env; set +a` 載入；各 repo 不另放 Jira 憑證。

## 目前的專案

位於 `~/orca/projects/` 或 `~/proj/my/`。每個專案一行用途,細節放該 repo 的 AGENTS.md。只寫用途與方向,不寫憑證與資料內容(姓名、薪資數字等)。

- `hr`:人事薪資、排班打卡、收支記帳。近期:產薪頁變動欄存表(v1.31.0)、移除標記已匯款、代墊與外送平台撥款記帳(v1.32.1)。
- `hr_db`:hr 的資料庫實驗場。查詢、驗證計薪假設、起草 migration 草案;select 預設 prod,其餘寫入預設 dev。
- `income_ana`:火鍋店營收與人力成本分析。已停用:zawa 不再使用,外送平台與損益分析改在 hr 記帳。
- `stocktake`:店員手機盤點庫存與採購建議信。近期:品項供應商單選、移除分類、目錄顯示最新盤點量(v1.4.2)、最小叫貨單位(v1.5.0)。
- `innerDoc`:公司人事表單(試用期、離職、資遣、招募)的 Markdown 原始檔與 PDF 轉出,改 md 再轉檔。
- `repoManager`:repo 標準、context 記憶、skill 與 model routing。近期:收斂為單一 clone(`~/orca/projects/repoManager`,舊路徑為 symlink,每天自動快轉)、新增 ops agent(只透過 ssh 在遠端提權維運,本機禁提權)、/pipeline v2、規則候選核准流程。
- `food_delivery`:火鍋店外送平台定價(foodpanda vs Uber Eats 實收比較),用 Sheets API 把 Uber 建議價同步到 Google 試算表。近期:foodpanda 抽成改用 35% 計算、鍋底 Uber 價以 160 起整體平移。
- `ai_session_export`:對話存檔匯出工具(fork 自 upstream),含 Kiro adapter 與遮罩,cron 每天增量匯出。
- `semantic-search-skill`:本機 Ollama 語意搜尋,查對話存檔與 OBSERVATIONS,供 /recall skill 使用。
- `private_session_data`:對話存檔的 age 加密備份 private repo。
- `store-menu`:巴豆夭火鍋 A4 點餐單,改 menu.yaml 輸出 PDF/PNG。近期:升級肉與加量定價、鯛魚改台灣鯛;待確認版面與 logo 向量。
- `ai_mkt`:巴豆夭苗栗忠孝店的行銷知識庫(Google 商家、FB、IG、LINE 的資料、素材與貼文草稿,AI 只產草稿)。近期:新增發布包流程,決定先不接發文 API(一週 0~2 篇,FB/IG 用 Meta Business Suite)。
- `ansible`:遊戲服務 Ansible 部署。近期:v1.0.27 排除憑證檔與 dev/qa 變數;backstage、gameapi 的 migration 寫版本順序待修。
- `psapi-dotnet`:PlayStar 老虎機平台 GameAPI(.NET 10)。近期:/Game/Rtp 與 /Host/SignIn 掛 Inner 白名單(v1.4.33、v1.4.34)、NLog 全面修待確認。
- `go-accounting-etl`:遊戲帳務 ETL(Go):把 1 分鐘資料彙總成小時、日報表寫入 MySQL,含補算與停滯偵測。

## 工作偏好(已確認)

- commit / push 由 AI 直接做,不用問。
- 在 branch 上做的工作若簡單且已完成(測試全綠、合進 main/master 無衝突),直接合進預設 branch 並上版,不用問:不 checkout main 也不 force,用 fast-forward 或 merge 後 `git push origin HEAD:<預設 branch>`;有版號的 repo 打 lightweight tag `v<版號>`(`git tag v<版號>`,不帶 `-a`)並 push;既有 tag 不改。合併有衝突、或需要 zawa 決定的變更才停下來問。
- **tag 一律打在預設 branch(main/master)上的 commit,不打在 feature branch**。要上 dev 驗證時的順序:先合進預設 branch → 在預設 branch 打 tag → 驗 dev。合併卡住(衝突、需 zawa 決定)就停下來問,不改成在 branch 打 tag 繞過。已打在 branch 上的舊 tag 不搬移(刪、重打 tag 屬破壞性動作)。例外:QA 進測中的版本要 hotfix 時,從該版 tag 開 `hotfix/vX.Y.Z.N`,只 cherry-pick 修正,在 hotfix branch 打 tag,不合回預設 branch(修正另在預設 branch 正常發版)。
- 破壞性動作(`rm -rf`、`reset --hard`、force push、覆蓋既有檔)先確認。
- 機密只放 `.env`;備份敏感檔用 `age` 加密。
- 文件分層省 token:AGENTS.md 只放摘要,細節放 `docs/`,同一件事只寫一處。
- 不熟的技術(例如 embedding)希望先用白話解釋原理與代價,再做決定。
- DB schema 變更一律 additive(`add column/table if not exists`),不對線上欄位或資料做 drop、破壞性 alter 或覆蓋;被取代的欄位保留並標 DEPRECATED。
- 程式碼檔案軟上限約 300 行,到 400 行主動提拆分(提的時候說明原因:檔案太大,目前幾行、超過哪個門檻),硬上限 500 行(barrel、自動產生檔、測試除外),目的是省 token。新功能優先放新模組,不往大檔追加。
- 回覆 Jira 卡:送出前先給 zawa 看內容;內容精簡,只寫我們實作的內容與結論,不寫別人的待辦或與實作無關的事。
- 開單(專案待辦,非 Jira):寫在該 repo 的 `docs/issues/[YYMMDD]<slug>.md`(repo 已有其他慣例時依 repo),狀態填「待確認」,先 commit 到預設 branch;同時開 branch `issue/<slug>`(slug 與檔名相同,英文小寫、`-` 分隔)並 push。

## 溝通偏好

- 結論先講;直接、具體,不要客套。
