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
- 本機機密(orca):真實 `.env*` 放 `~/.config/<repo>/`(單一來源);主 clone 與 orca workspace 的 `.env*` 都是指向它的 symlink,改機密改 `~/.config/<repo>/` 那份,不在 repo 內建實體檔。既有 repo 要接上這套,到 repoManager 用 `/orca-onboard`(細節見 `docs/repo-standard.md` §6)。
- Jira 連線（共用）：憑證在 `~/.config/jira/.env`（不進版控），用 `set -a; source ~/.config/jira/.env; set +a` 載入；各 repo 不另放 Jira 憑證。

## 目前的專案

位於 `~/orca/projects/` 或 `~/proj/my/`。每個專案一行用途,細節放該 repo 的 AGENTS.md。只寫用途與方向,不寫憑證與資料內容(姓名、薪資數字等)。

- `hr`:人事薪資、排班打卡、收支記帳。近期:拆 calcPayslip(v1.32.13)、收支寫入規則下沉到 DB 並由 trigger 留稽核(v1.33.0)、員工戶籍地址欄位(v1.34.0)。
- `hr_db`:hr 的資料庫實驗場(只有 prod),跑 /ledger 每日記帳與 /delivery-payout 外送撥款記帳(列明細、等 zawa 回 yes 才寫)。近期:寫入後核對 audit_logs 筆數、記帳後自動 age 加密備份。
- `income_ana`:火鍋店營收與人力成本分析。已停用:zawa 不再使用,外送平台與損益分析改在 hr 記帳。
- `stocktake`:店員手機盤點庫存與採購建議信。近期:品項供應商單選、移除分類、目錄顯示最新盤點量(v1.4.2)、最小叫貨單位(v1.5.0)。
- `innerDoc`:公司人事表單(試用期、離職、資遣、招募)的 Markdown 原始檔與 PDF 轉出,改 md 再轉檔。
- `repoManager`:repo 標準、context 記憶、skill 與 model routing。近期:kiro-cli 自動更新改每小時檢查、滿 7 天補跑(失敗時收工提醒)、ops agent、名詞表改選配、heartbeat 先 rebase 再 push。
- `food_delivery`:火鍋店外送平台定價(foodpanda vs Uber Eats 實收比較),用 Sheets API 把 Uber 建議價同步到 Google 試算表。近期:foodpanda 抽成改用 35% 計算、鍋底 Uber 價以 160 起整體平移。
- `ai_session_export`:對話存檔匯出工具(fork 自 upstream),含 Kiro adapter 與遮罩,cron 每天增量匯出。
- `semantic-search-skill`:本機 Ollama 語意搜尋,查對話存檔與 OBSERVATIONS,供 /recall skill 使用。
- `private_session_data`:對話存檔的 age 加密備份 private repo。
- `store-menu`:巴豆夭火鍋 A4 點餐單,改 menu.yaml 輸出 PDF/PNG。近期:新增台灣鱸魚、魷魚改名刻花魷魚、成本與毛利文件 docs/costs.md;待確認版面、鱸魚產地與 logo 向量。
- `ai_mkt`:巴豆夭苗栗忠孝店的行銷知識庫,AI 只產草稿。近期:櫃台 A4 立牌(LINE 加好友與 Google 評論 QR,評論不送贈品)、發布包流程、logo 不可改、缺資訊先問 zawa。
- `ansible`:遊戲服務 Ansible 部署。近期:v1.0.29 backstage 部署呼叫 `/recreate_connection` 帶 `X-Recreate-Token`(prod 由維運向 RD 取得 token),一併打包 gameapi NLog.config log 換行過濾;backstage、gameapi 的 migration 寫版本順序待修。
- `psapi-dotnet`:PlayStar 老虎機平台 GameAPI(.NET 10)。近期:v1.6.0.2 Telegram 網址不落 log(BU00QA-5219)、v1.6.0.1 通知通道依環境設定、PQC 評估卡(RD01-7312)結論為不改程式。
- `go-accounting-etl`:遊戲帳務 ETL(Go):把 1 分鐘資料彙總成小時、日報表寫入 MySQL,含補算與停滯偵測。近期:規劃改走 Athena(Iceberg),規劃文件在 doc/feature/,待 zawa 回覆 9 題。
- `debDB`:高雄 dev DB 的操作記錄與設定,經 ssh 連線。Debezium 已運作並通過維運驗收,異動送到 AWS 供 Athena 查詢;dev DB 的事都用這個 repo。
- `lamda-stage-Seoul`:stage(Seoul) Telegram Lambda 的通道別名對照表(別名、群組),純文件 repo。待 zawa 補群組名;來源截圖含 token,不放進 repo。
- `dbUpgrade`:後台 DB MySQL 5.7→8.0 升級 runbook(RD01-6342)。近期:改一次一台、同機所有庫一起升級,先做 Stage `stage-bk-db-hk1-g1`;已交只讀收集腳本,等維運回傳。
- `wolf-p`:wolf-p.online 網站維護(純靜態站,內容在 site/,部署見 docs/deploy.md)。近期:匯入部署包 20261218;待確認主機 webroot 實際路徑,以及移除舊 sendmail.php 並撤銷其 Gmail 應用程式密碼。
- `dev-security`:AWS CISO 90 天資安計畫步驟 05(GitLab、CI/CD 與安全修補,Day 61–75)的工作文件,之後放 CI 掃描範本與盤點腳本。近期:建立 AGENTS.md、05 範圍與驗收追蹤、原始報告 HTML;下一步 W1 盤點 GitLab bu00、bu01 的 repo(待選 API 或網頁人工查)。

## 工作偏好(已確認)

- commit / push 由 AI 直接做,不用問。
- 在 branch 上做的工作若簡單且已完成(測試全綠、合進 main/master 無衝突),直接合進預設 branch 並上版,不用問:不 checkout main 也不 force,用 fast-forward 或 merge 後 `git push origin HEAD:<預設 branch>`;有版號的 repo 打 lightweight tag `v<版號>`(`git tag v<版號>`,不帶 `-a`)並 push;既有 tag 不改。合併有衝突、或需要 zawa 決定的變更才停下來問。
- **tag 一律打在預設 branch(main/master)上的 commit,不打在 feature branch**。要上 dev 驗證時的順序:先合進預設 branch → 在預設 branch 打 tag → 驗 dev。合併卡住(衝突、需 zawa 決定)就停下來問,不改成在 branch 打 tag 繞過。已打在 branch 上的舊 tag 不搬移(刪、重打 tag 屬破壞性動作)。例外:QA 進測中的版本要 hotfix 時,從該版 tag 開 `hotfix/vX.Y.Z.N`,只 cherry-pick 修正,在 hotfix branch 打 tag,不合回預設 branch(修正另在預設 branch 正常發版)。
- **hotfix 的 release note**:每個 hotfix tag(`vX.Y.Z.N`)都要有完整條目(問題、行為變更、endpoint、QA 測試方法),並同步寫進預設 branch 的 release note,依版號由新到舊排列。主線版本收進同一修正時,不重寫內容,只寫一句「由 hotfix `vX.Y.Z.N` 併入(Jira 編號),說明與 QA 測試方法見本檔 `vX.Y.Z.N` 條目」。只有主線行為與 hotfix 不同時(例如白名單、前置條件),才在該句下列出差異。hotfix 條目另加一行「主線對應:`vA.B.C`」;主線尚未收進時寫「主線尚未包含」。
- 破壞性動作(`rm -rf`、`reset --hard`、force push、覆蓋既有檔)先確認。
- 工作中產生的暫存檔(`tmp/` 中間檔等)不用特別刪,刪不掉也不用回報或請 zawa 處理:zawa 做完會刪 branch(worktree),暫存檔會一起清掉。例外:含 token、密碼、連線字串的檔仍須用完即刪(見 SOUL.md 邊界)。
- 機密只放 `.env`;備份敏感檔用 `age` 加密。
- 文件分層省 token:AGENTS.md 只放摘要,細節放 `docs/`,同一件事只寫一處。
- 不熟的技術(例如 embedding)希望先用白話解釋原理與代價,再做決定。
- DB schema 變更一律 additive(`add column/table if not exists`),不對線上欄位或資料做 drop、破壞性 alter 或覆蓋;被取代的欄位保留並標 DEPRECATED。
- 程式碼檔案軟上限約 300 行,到 400 行主動提拆分(提的時候說明原因:檔案太大,目前幾行、超過哪個門檻),硬上限 500 行(barrel、自動產生檔、測試除外),目的是省 token。新功能優先放新模組,不往大檔追加。
- 回覆 Jira 卡:送出前先給 zawa 看內容;內容精簡,只寫我們實作的內容與結論,不寫別人的待辦或與實作無關的事。
- 開單(專案待辦,非 Jira):寫在該 repo 的 `docs/issues/[YYMMDD]<slug>.md`(repo 已有其他慣例時依 repo),狀態填「待確認」,commit 到預設 branch 並 push。slug 英文小寫、`-` 分隔。**不開 branch**,zawa 會自行處理。

## 溝通偏好

- 結論先講;直接、具體,不要客套。
