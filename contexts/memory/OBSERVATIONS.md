# Memory Observations

三層記憶的 L1/L2 層(L3 是 `rules/`)。設計見 `docs/context-system.md`。

- 每天 12:30 observer 自動追加;每週三 reflector 清掉 30 天以上的 🟢,規則候選寫到 `pending-review.md`,zawa 核准才合入 `rules/`。
- 手動追加也可以(收工時或發現值得記的經驗時)。

## 格式

```
Date: YYYY-MM-DD

🔴 High: [方法論/約束] 描述
🟡 Medium: [專案狀態/決策] 描述
🟢 Low: [任務流水] 描述
```

- **🔴 High**:跨專案通用的經驗、硬性約束、影響架構的重大決策。永久保留,可能晉升進 `rules/`。
- **🟡 Medium**:進行中專案的關鍵進展、決策背景,未來幾週還要參考。
- **🟢 Low**:日常流水、一次性 debug。reflector 定期清掉。

**不寫機密**:不記金鑰、個資、薪資數字;機密專案只記「做了什麼決定」,不記資料內容。

## 怎麼查(不要整份讀)

```bash
grep -n "關鍵字" contexts/memory/OBSERVATIONS.md
grep -A 20 "Date: $(date -d '7 days ago' +%Y-%m-%d)" contexts/memory/OBSERVATIONS.md
```

---

<!-- 以下為記錄區,新條目追加在最後 -->

Date: 2026-11-18

🟡 Medium: [決策] context-infrastructure 架構整合進 repoManager(private repo),不另開 context repo。ai_session_export、semantic-search-skill 當外部工具安裝,不搬進來。
🟡 Medium: [決策] L3 規則透過 `scripts/link-rules.sh` symlink 到 `~/.kiro/steering/`,所有 repo 自動載入。

Date: 2026-11-19

🔴 High: [約束] 對話存檔與 embedding 全部在本地,不送雲端(取代 2026-11-18 的雲端方案與 hr 類排除清單)。所有 repo 都收,記憶只排除憑證與資料內容(姓名、身分證、薪資數字、帳號)。
🟡 Medium: [決策] 對話匯出走增量狀態檔(session id + updated_at)。`/close-session` 只匯出當下 session(`$KIRO_SESSION_ID`);cron 每天 12:30 跑全部增量補漏。
🟡 Medium: [決策] USER.md 只寫確定的事。背景等空欄位 zawa 決定不填,已刪除,AI 不再提醒補填。「目前的專案」不一次補齊:`/close-session` 更新當下 repo 那一行,每週三 reflector 依對話存檔回顧全部專案行。
🟡 Medium: [完成] context 系統第 1 到 4 階段已完成:第 2 階段 ai_session_export 匯出與加密備份,第 3 階段 Ollama 語意搜尋與 /recall,第 4 階段 heartbeat observer/reflector。細節見 docs/context-system.md §4a 到 §4c。
🔴 High: [約束] 遮罩規則要拿真實存檔跑 gitleaks 調校,再回頭查誤判。第一次全量 gitleaks 抓到 12 筆漏網(GitLab runner token、Supabase key),調完再清掉誤判(「密碼是 Supabase 那組」這類中文句子、sudoers NOPASSWD)。
🔴 High: [約束] 備份加密金鑰(age)只存在這台電腦,電腦壞了備份就打不開。zawa 要自己另存一份到密碼管理器等安全處,AI 不會搬動金鑰。換電腦前必須先確認這件事。
🔴 High: [決策] orchestrator 改用 opus,兼任規劃並直接跟 zawa 討論,zawa 能接受 context 變長。plan 當子項目架構師,由 orchestrator 派出,大量讀碼留在 subagent 的 context;plan 只回摘要與需 zawa 決定的事,完整計畫寫進 tmp/plan-<子項目>.md。看 log、討論、寫 md 這類工作,orchestrator 不派 subagent 是合理的,因為 subagent 無法問 zawa。
🟡 Medium: [決策] zawa 常需要讀大量 log。單檔約 2000 行以上或多份 log 時,orchestrator 先派 aux 篩出錯誤段落、時間線與可疑點,寫進 tmp/log-<主題>.md,只回摘要與檔名:行號。門檻是估的,待實際使用後調整。
🟡 Medium: [決策] 子 session 改用 parent_session_id 判斷(727 個 Kiro session 中有 30 個)。Kiro 的 session_created_reason 不可靠,zawa 直接開的主對話也標成 subagent,照它過濾會丟掉約 92%。對帳:727 = 470 匯出 + 30 子 session + 227 空 session。
🟡 Medium: [決策] ai_session_export 在 GitHub 上 fork 無法設成 private。做法是本地 clone,upstream 指原作者,origin 指自己的 private repo。PR 回原作者屬於公開動作,要 zawa 另外授權。
🟡 Medium: [專案狀態] psapi-dotnet v1.4.22:GameHistoryInner、GameListInner、GetHostInfoInner 三支內部 endpoint 不驗 JWT,改掛 Inner IP 白名單(GameHistoryInner 原本只靠 JWT,拿掉前必須同版掛白名單,否則 IDOR);OfflineMiddleware 用完整路徑比對。QA/prod 部署前維運要確認後台 server IP 在白名單。**待決**:dev 發現 docker 閘道位址是可信代理,同機程式可偽造 X-Forwarded-For 繞過白名單(既有漏洞),建議先記文件並請維運查 stage/prod;GameHistory、V2、All、Diff 尚無白名單,是否另開一案待 zawa 決定。
🟡 Medium: [偏好] zawa 在 AI 動手前,會再確認一次它對需求的理解(例如「Inner 是不是不套 JWT」)。AI 交付前先用一句話複述範圍與效果,zawa 能用這句話快速確認。
🟡 Medium: [發現] observer 挑「新增對話」改用檔案大小判斷,不用 mtime。`--full` 重匯出會讓所有檔案 mtime 變新,dry-run 一次抓了 40 個舊 session。
🔴 High: [經驗] 腳本要先拿真實資料離線驗證確定性部分(GC、USER.md 專案行替換)再接 cron。這次抓到兩個 bug:專案段落的 regex 會越過清單吃掉後面的段落,以及專案行被重新排序。
🟡 Medium: [約束] cron 的 PATH 不含 `~/.local/bin`(kiro-cli、gitleaks 都在那),腳本要自己補 PATH,並用乾淨環境實跑一次才算驗證過。
🟡 Medium: [偏好] zawa 收工時說「都先不處理」,代表待決事項只記進文件,AI 不要再追問或擅自動手。psapi-dotnet 有 3 個 `[261104]` 簽章文件是 untracked,不屬於該次任務,AI 不 commit。
🔴 High: [約束] shell deny 規則只比對指令字串,看不出 DROP 打到哪個庫,所以全域 code 保留 DROP/TRUNCATE 攔截,只有拋棄式測試庫的 repo 才用 code-lab 範本(見 docs/repo-standard.md §5b)。Kiro 3.x 把 deniedCommands 轉成 glob 時丟掉單字邊界,已改成帶空白的 glob(commit 87e99a4),手改 permissions 後要留意 kiroUpgrade 會不會蓋回。AI 被擋時不改寫指令繞過,停下來回報;派 subagent 時要求附上被擋的指令與擋下訊息。
🟡 Medium: [專案狀態] dbUpgrade(`~/proj/db/dbUpgrade`)已套用 lab 規則:可對 lab_mysql57_test / lab_mysql80_test 的庫 DROP,gameapi 容器的變更類 docker 指令擋。repo 內 code agent 是否覆蓋 orchestrator 派出的 subagent 尚未實測。dbUpgrade 沒設 remote,只有本地 commit。

Date: 2026-11-23

🟡 Medium: [決策] hr、hr_db、stocktake 的 AGENTS.md 與全域 USER.md 重複的 DB additive 規則和行數上限,改成指向全域規則,只留 repo 自己的細節。同一條規則只寫一處。
🟡 Medium: [決策] sync 時發現 `~/.kiro/agents/` 被 Orca 工具加了 hooks,內含這台電腦專用路徑,不放進 templates 備份。只 commit 自己改的檔。
🟢 Low: [發現] 備份到 private_session_data 的檔案以雜湊命名,對照表加密另存,GitHub 上看不到對話標題。gitleaks 會把本機備份索引(sha256)誤判成金鑰,要在 `.gitleaks.toml` 排除,否則 cron 備份被擋。
🟢 Low: [決策] 要從存檔移除某個 session 得做三件事:刪 Markdown 並移出索引、加進匯出排除清單(否則 cron 會重匯)、加密備份的 git 歷史仍留舊版。zawa 要求刪記憶時,只刪 OBSERVATIONS 等記憶,對話存檔預設保留。
🟡 Medium: [決策] .kiroignore 會擋指定讀取,.gitignore 只讓搜尋略過;tmp/ 只放 .gitignore。起因:hr 的 .kiroignore 擋 tmp/,pipeline 讀不回計畫檔與 zawa 放的資料。

Date: 2026-11-24

🟡 Medium: [專案狀態] zawa 改用 orca(SSH 連進 WSL)開發,psapi-dotnet 現在在 ~/orca/projects/psapi-dotnet(原在 ~/proj/api/psapi-dotnet)。orca 的工作目錄是 ~/orca/workspaces/<專案>/<worktree>,與 zawa 原本預期不同;.env 管理方式也不同,教 orca 流程時要特別說明。

Date: 2026-11-25

🟡 Medium: [決策] /pipeline 改成 v2,吸收 mattpocock/skills 的 spec → TDD → review 作法:保留 orchestrator 分派、model routing、tmp/ 計畫檔,不搬 issue tracker、worktree、整合 branch、PR。測試改由 code 先寫(TDD),移除 aux 的 test 階段;中型以上任務新增 plan(opus)審查階段,只讀不改;測試的驗證入口由 orchestrator / plan 自己決定,有疑慮才用白話問 zawa。計畫模板與 TDD 規則放 `~/.kiro/skills/pipeline/`(plan-template.md、tdd.md),NOTICE.md 附 MIT 授權。sync-kiro.sh 改成同步整個 skill 目錄。

🟡 Medium: [決策] 採用 improve-codebase-architecture 改寫版(來源 mattpocock/skills,MIT),放全域 `~/.kiro/skills/improve-codebase-architecture/`:orchestrator 派 planner 掃描並寫 Markdown 報告到 repo 的 `tmp/`,zawa 挑一項後追問、必要時 design it twice,決策清楚再交給 /pipeline 實作,本身不改程式碼。不建 GLOSSARY.md 與 docs/adr/,用語與否決理由記進該 repo 的 docs/。同批評估過 diagnosing-bugs,暫不做,先驗證新 pipeline。

🟡 Medium: [決策] 名詞表為選配,只記 zawa 定案過的用語(同詞兩義、兩詞同義、改名),欄位多「程式名稱」,衝突記進「曾經混用」,範本在 `templates/docs/glossary.md`。取代 11/25「每個 repo 必備、AI 推定義標待確認」。AI 從程式推的定義容易誤導 zawa。新 repo 不預建,既有名詞表保留不刪。

🟡 Medium: [決策] close session 新增第 4 步「清理暫存」(`docs/repo-standard.md` §3):本 session 由 AI 建立、工作已完成的 `tmp/` 檔(plan-*、review-*、arch-*、log-*、下載的參考原文、.bak、下載暫存)直接刪;zawa 放的資料、舊 session 留下或來源不明、工作未完成的檔先問。只刪 `tmp/` 內的檔,逐檔刪,不用 `rm -rf`,空目錄用 `rmdir`,`tmp/` 本身保留。理由:zawa 已授權這類刪除,範圍以外仍依「破壞性動作先確認」。

🟡 Medium: [決策] Kiro 新版 session(orca/ACP 開的)存在 `~/.kiro/sessions/<hash>/sess_<UUID>/`(session.json + messages.jsonl),舊匯出只掃 cli/ 所以漏匯。ai_session_export d0387ba 加 kiro_workspace.py,兩種格式都掃,新格式只匯 user/assistant 文字,project_directory 照實記 orca 工作目錄。見 docs/context-system.md §2a。

Date: 2026-11-26

🟡 Medium: [決策] /pipeline 中型以上任務完成後,doc 階段把計畫的「問題」「解法」「實作決定」「不做的範圍」四段存進該 repo 的 `docs/issues/[YYMMDD]<slug>.md`(狀態「已完成」,不開 branch);「實作提示」不存,小型任務不存。close session 刪 `plan-*` 前要確認已存檔。理由:tmp/ 的計畫檔會被清掉,決策與取捨需要留在版控。

🟢 Low: [決策] mattpocock to-spec 的完整情境清單與 prior art 欄位評估過,zawa 決定先不加進 plan-template.md,之後有需要再議。

🟡 Medium: [待辦] 專案搬到 ~/orca/projects 延後:zawa 要先用 orca 2~3 週再決定,期間不動作。現況 repoManager 有兩份 clone(~/proj/my/repoManager 是 cron 使用,~/orca/projects/repoManager 是 orca 使用),都推同一個 main;文件與腳本仍有多處寫死 ~/proj/my。

Date: 2026-11-26

🔴 High: [發現] Kiro 派 subagent 時,父 agent(如 orchestrator)與子 agent 兩層的 shell deny 規則同時檢查,任一層命中就擋,來源分別標 agent-profile 與 subagent-profile。lab repo 要放行 DROP,得另放本地 orchestrator.json 拿掉 DROP/TRUNCATE(dbUpgrade 已實測有效,見 docs/repo-standard.md §5b)。
🟡 Medium: [決策] orchestrator.json 補一條 shell allow 並搬入 code/aux 的 deny 清單,解決每次派 subagent 都跳批准提示。選 (f) 只對當前 session 有效。deny 優先於 allow,orchestrator 自己沒有 shell 工具,不受影響。
🟡 Medium: [決策] orca 本機機密檔:每個 repo 一份 ~/.config/<repo>/ 當單一來源,放通用 orca-setup.sh,在 orca UI 的 setup/archive hook 填命令。orca CLI 無法設 hook。hr、stocktake、ansible、psapi-dotnet 都已套用。新增 /orca-onboard skill,舊 repo 的原檔換成 symlink。專案要用「開啟既有 repo」或 clone 加入,不要用「建立新專案」。
🟡 Medium: [決策] hr 與 stocktake 是各自獨立的 Supabase 專案,同名 .env key 的值不同,不合併。只有同一帳號共用的憑證(如 Jira)才抽成 ~/.config/<名稱>/ 共用,避免連錯庫。
🟡 Medium: [決策] psapi-dotnet 的 token-in-log 單:zawa 決定不遮 access_token,因為線上排查要拿營運商給的 token 比對 log。只有 password 類不得以原值入 log。已寫進該 repo AGENTS.md 的「Log 去敏政策」,等安全部門提出再處理。
🟡 Medium: [專案狀態] psapi-dotnet 錯誤碼寫死數字已改成 3 個 enum(HostApiErrorCode、HostErrorLogAction、HostErrorLogCode),新增掃描測試防再寫死,數值與行為不變。v1.4.23 之後累積 6 個未發版 commit,下次發版要整理 release note。
🟡 Medium: [發現] ansible 的 DB migration 有共通缺陷:版本號在套件或 SQL 檢查前就寫入,SQL 缺檔時版本表仍記已套用。jp 與 gameapi server 已改成檢查通過後才寫版本;backstage、gameapi 的 migration 仍有同寫法,待修。jp 的 DB 密碼檔放 ~/.config/ansible,不進版控。
🟡 Medium: [發現] gameapi 的 systemd 範本把 ASPNETCORE_ENVIRONMENT 寫死 Development,三個環境共用,所以 prod 也開 swagger 並回傳例外細節。決定全面移除 swagger。部署健康檢查要先改打 /Version,且 ansible 要比新 tag 先上。prod LB 與監控是否打 /swagger 要先問維運。
🟡 Medium: [專案狀態] hr 首輪 /improve-codebase-architecture 掃出 9 項,v1.27.1 到 v1.27.9 完成:薪資前處理共用(排班預估與產薪同一段,不含離職結清、季獎金、12 月國定假日加倍)、台灣時間收進 lib/taipei-time.js、跳脫與金額格式收進 lib/format.js、LINE Pay 寫入失敗補償還原、core.js 與 4 個大檔拆子目錄。候選 7(工資上限規則兩份)觀望。
🟡 Medium: [決策] hr LINE Pay 記帳:入帳日為交易日後第 2 個銀行營業日(不是日曆 +2)。v1.32.2 起收入只記賣價,不再每天自動記手續費,改每月依發票記一筆(日期歸屬月 5 號、類別手續費、發票已收)。代價是月中銀行推估多出當月累計手續費。v1.25.4 類別欄選收入/支出,新增後保留方向、管道、日期。
🟡 Medium: [偏好] zawa 看不懂用日期、編號指稱筆記的整理項目。需要他決定的事要寫成白話問題;合併重複筆記這類 AI 能自己決定的維護,直接做,不列合併清單。
🟢 Low: [專案狀態] repoManager 的 heartbeat.py 超過 400 行,已拆成三個檔(各約 120~200 行),28 項測試通過。週三回顧現在同時讀 ~/orca/projects 與 ~/proj/my。
🟢 Low: [發現] psapi-dotnet 的 GetHostGameInfo 快取 key 含 access_token,命中率低,且回應含玩家注單號卻允許中間層快取 60 秒。RD01-7178 的建議是拆兩段快取並改 private,待 zawa 確認。
🟢 Low: [發現] psapi-dotnet 簽章規劃發現兩個實作風險:BaseRequest.ToString() 不做 URL 編碼,HostApi 的 HttpClient 開著自動轉址。開 sign_enable 的 host 要處理這兩點。

Date: 2026-11-26

🔴 High: [方法論/約束] Kiro 的 subagent 名稱 `plan` 與內建名稱衝突,orchestrator 的派工工具清單不會出現它。規劃用的 subagent 改名 `planner`(內容與 plan 相同),orchestrator 與 pipeline、improve-codebase-architecture skill 都改派 planner;plan.json 已刪除,規劃角色只有 planner(互動與派工共用)。

Date: 2026-11-27

🟡 Medium: [經驗] psapi-dotnet v1.4.28 為了先上 dev 驗證,把 tag 打在 feature branch,之後合併 master 時撞到別的 session 已寫進 master 的 v1.4.28 release note,只好補打 v1.4.29。tag 一律在預設 branch 打,已寫進 USER.md。
🟡 Medium: [偏好] psapi-dotnet 是 zawa 單人專案:feature branch 做完、測試全綠、無衝突就直接合 master,不開 MR。只加 log 或只改文件這類 QA 不用測的變更不單獨打 tag,先寫 release note,下次發版併入;需要上 dev 驗證的才打 tag。已寫進 AGENTS.md。
🟡 Medium: [偏好] psapi-dotnet 的 QA 由 QA 自己部署、自己驗,AI 只做到 dev 驗證,回報時不再把部署 QA 或 QA 驗證列成待辦。有特例時 zawa 自己處理。
🟡 Medium: [決策] /pipeline 新增批次模式(`/pipeline 批次做 A、B、C`):開頭把所有待決事項合成一輪問完,之後不再互動;新待決事項就先擱著做下一項;大型高風險項單獨開 session;約 5 個中型任務換 session。起因:hr 一批任務被切成多個 session。
🟡 Medium: [決策] hr 資料存取層採方案 A:mock 改用記憶體假 Supabase(lib/fake-supabase/),資料函式只留雲端寫法,真 RLS 測試另開題。遷移已完成(v1.32.3 薪資單、v1.32.6~v1.32.7 收支、獎懲、離職結清,mockStore 刪除,1329 測試全綠)。遷移中 12 處沒檢查 error 的寫入與 3 處線上行為改成報錯;線上落差列單不順手修。進度見 docs/issues/261126data-fake-client-batch*.md。
🟡 Medium: [專案狀態] stocktake v1.3.0 到 v1.3.2:店長逐項設半單位與安全量,店員盤點時看不到安全量。只有店長與老闆有「採購」鍵,按下後依廠商彙整低於安全量的品項,經 Edge Function 與 Brevo 寄給多位收件者。不做 10 天自動換算,防重複寄送暫不做。
🟢 Low: [決策] Supabase 存取權杖屬於帳號層級,同帳號的 hr 與 stocktake 可共用。zawa 自己把它複製進 stocktake 的 .env,AI 不自行讀別的 repo 的憑證,等 zawa 授權。Brevo 金鑰則每個專案各產一把,只由 zawa 貼進 Supabase Secrets。
🟡 Medium: [決策] food_delivery 的 Uber 建議價目標是兩平台每單實收相同:Uber 價 = foodpanda 上架價 × 0.794(foodpanda 抽成 35%、Uber 33.5%,不含提袋費)。鍋底另加價,使最低價為 160,全部鍋底平移,保留價差。參數放 Google 試算表,抽成變動時改參數格即可。
🟡 Medium: [決策] psapi-dotnet v1.4.28:GetHostGameInfo 的快取拆兩段。商戶與遊戲設定的 key 拿掉 access_token 後共用 60 秒,history_sn 每次即時查,每次回傳快取的副本。ResponseCache 由 public 改 private,避免 CDN 存含注單號的回應。history_sn 有值的情況 dev 沒測到。
🟢 Low: [專案狀態] psapi-dotnet v1.4.29 起,每個 instance 啟動時寫一筆 `[Startup] GameAPI started version=...`,與 /Version 同一個版號來源。驗證 prod log 時先 grep 它。RD01-7181 對 v1.4.23 的 log 驗證通過,已在 Jira 回覆。
🟡 Medium: [發現] psapi-dotnet 的 UpsDeposit:URL 的 rate 是儲值加成倍率,入帳 = amount × rate;出金門檻倍率是 DB 的 ups_game_setting.threshold_rate,門檻 = 入帳 × threshold_rate。要「入帳 1 萬、門檻 2 萬」得用 rate=1 加上 threshold_rate=2。
🟡 Medium: [偏好] devDB 要建與 mis 同級的帳號時,AI 先指出它與權限集中化方向相反並提出較小權限方案。zawa 說明這是 dev 庫、不用那麼小心,要求比照 zawa_chiu,AI 照辦並在 history 記軌跡。dev 庫的權限決定可以較寬鬆,prod 不適用。
🟢 Low: [決策] /orca-onboard 只需在 orca UI 設 setup hook,archive 不用設:orca-setup.sh 只建 symlink,worktree 收掉時 symlink 自然消失。go-accounting-etl 已套用。orca CLI 沒有設 hook 的命令,這步由 zawa 手動做。
🟢 Low: [發現] hr 寄信流程:前端呼叫 Supabase Edge Function(send-payslip、send-schedule),函式驗身分與 MFA 後從資料庫取收件人,再打 Brevo API。stocktake 的採購信沿用同一套做法。

Date: 2026-11-30

🔴 High: [經驗] hr 把 mock 和雲端兩份寫法併成一份(假 Supabase)時,測試只跑 mock 半段,雲端半段從沒被測到,所以藏了好幾個線上 bug。已修的有:員工存檔漏 import 導致薪酬個資沒寫入(v1.25.2 起,v1.27.16 修)、加班核准存不進去(v1.27.13)、編輯停用店被改回啟用、編輯留停員工被改回在職(v1.27.18)、店長存費率靜默失敗(v1.27.15)。
🔴 High: [約束] psapi-dotnet RD01-7171 規劃時,aux 查 DB 把 dev 連線字串(含密碼)印進工具輸出。派 aux 查 DB 要明說不得讀 .env 後印出,改用不讀 .env 的查詢腳本;密碼若曾外露,提醒 zawa 換掉。
🟡 Medium: [決策] hr 補登打卡、請休、排休、工時更正、排班、週範本,一律依員工所屬店(employees.store_id)記店別,跨店支援也記所屬店,與打卡機一致。所屬店空值才退回舊規則。讀所屬店遇到錯誤要報錯、不寫入,不可靜默退回主店。
🟡 Medium: [發現] hr prod 目前只有一家店,三張表店別與員工所屬店不一致都是 0 筆,已產薪月份不受影響。多店上線前要重跑 docs/issues/261126cloud-data-gaps.md 檔尾的查詢。稽核紀錄沒記員工換店,換店後查不出舊紀錄原屬哪家店。
🟡 Medium: [偏好] zawa 確認過的名詞表定義,子代理或 AI 不得擅自改寫。hr 收尾時子代理改了「員工所屬店」的定義,zawa 要求恢復原句。要改已確認的定義,先用白話問 zawa。
🟡 Medium: [專案狀態] hr 11/30 第二次 /improve-codebase-architecture 掃出 7 項,批次做完 2、3、7 項(v1.27.25 到 v1.27.27):員工載入任一段查詢失敗就報錯、日期字串運算收進 lib/date-str.js、後台 15 頁開頭收進 admin/js/page-boot.js。第 6 項(Edge Function 開頭,含 punch)要單獨上線。第 1 項打卡配對要先決定跨午夜班歸哪天。
🟡 Medium: [偏好] zawa 覺得 hr 這輪 improve 做太久,沒有嚴重 bug 就收工。之後 improve 類工作要控制範圍與批數。他也會授權「挑幾個無相關的、不用問我、直接做」,此時 AI 自己挑,避開改同一批檔案的項目。
🟡 Medium: [專案狀態] stocktake v1.3.3 到 v1.3.9:盤點量一次載入、品項儲存抽成 lib/item-save.js、採購候選共用 buildCandidates、寄信抽成 handler.js;v1.3.6 先修盤點寫錯品項,再整理盤點進度模組;v1.3.8 不顯示停用供應商;v1.3.9「來源廠商」改「供應商」(卡片「來源:A、B」保留)。候選 3(品項形狀統一)待加品項欄位再做,tmp/arch-261127.md 留給候選 3、6、7。
🟡 Medium: [約束] stocktake 這台機器沒有 deno,Edge Function 的 index.ts 無法型別檢查。只能靠審查逐行對照,加上部署後用 OPTIONS、無憑證、anon key 三種請求驗啟動。部署 Edge Function 需 zawa 對該次明確授權。
🟡 Medium: [決策] store-menu 菜單改成 menu.yaml 加 HTML 範本,以 Playwright 輸出 A4 PDF 與 PNG,價格不與 food_delivery 共用。AGENTS.md 要在 main,新 session 才讀得到,所以先合 main 並刪合併後的 feature branch。升級肉 +15、加量 +30、升級肉加量 +45,組合肉標示 zawa 說櫃台已寫,不放進菜單。
🟢 Low: [發現] store-menu 本機缺 libasound2t64(要 sudo,未裝),產 PDF 前要設環境變數,做法在 AGENTS.md。這台沒有 gh,改 GitHub 預設分支要 zawa 在網頁操作。
🟡 Medium: [專案狀態] food_delivery 的 Google 試算表「價目」表新增 H 欄 foodpanda 實收(加權平均估計)與 I 欄 Uber 實收(Uber 價 × (1 − 33.5%)),鍋底加價從 J1 移到 L1。兩平台實收約相同,鍋底 Uber 多 3~4 元。
🟡 Medium: [專案狀態] psapi-dotnet RD01-7171 在 zawachiu/rd01-7171 完成:遊戲紀錄 5 支 endpoint 加 fb_type(0 一般、1~3 買特色種類),新增 GET /Feed/BuyFeatureSummary,查詢上限 31 天,v1.4.30 待合 master。f_sn 與買特色無關,舊文件已更正。BuyFeatureLog 有同樣 public 快取漏洞,另開單。

Date: 2026-12-02

🟡 Medium: [專案狀態] hr v1.28.0:工時更正改成每段班一筆。原本每人每天只能存一筆,一天有兩段班時,中間段的早退或晚到無法更正。migration 0050 加班別欄位,並把唯一限制放寬為「每人每天每班別」。舊的整天更正保留,標「整天」。
🟡 Medium: [決策] hr 工時更正兩段班之間沒打卡時,當作中間照班表,只檢查第一段晚到和最後一段早退或晚退,避免每天誤報。名詞「班段」「跨段打卡」待 zawa 確認。規則寫在 docs/scheduling-attendance-adjust.md。
🟡 Medium: [經驗] hr 整理各頁開場程式時,順手刪掉帳號頁還在用的一行,頁面從 v1.27.27 起打不開,到 v1.27.33 審查才發現。頁面沒有自動測試,改完只能靠原始碼檢查測試與 zawa 在線上點。AI 判斷是明顯故障,先修再回報。
🟡 Medium: [專案狀態] hr v1.27.28 到 v1.27.33:後台登入檢查沒過就停止載入(防 MFA 半登入時產薪頁仍載資料)、全站 HTML 跳脫補齊約 50 處並加掃描整個 frontend/ 的測試、修產薪頁全勤核可誤報失敗。班別顏色欄色碼檢查另案。
🟡 Medium: [決策] psapi-dotnet v1.4.33(RD01-7026):/Game/Rtp 補白名單。玩家瀏覽器不適合 IP 白名單,且 ResponseCache(Location=Any) 會讓 CDN 繞過,所以同時改 private。prod log 顯示唯一穩定呼叫方是自家 server,zawa 指定用 Inner 白名單。prod 部署前維運要先加 IP 進 Inner,並確認 ProxyTrust 涵蓋 LB 子網,順序反了會全部 403。
🟡 Medium: [決策] zawa 讓 AI 用 `usermod -aG adm` 讀 dev nginx log,不寫 sudo 包裝腳本(AI 提的理由:只讀、免維護;若寫腳本必須無參數、路徑寫死)。派 aux 統計 log 要避免中間檔留下 access_token,用完刪掉。
🟡 Medium: [專案狀態] psapi-dotnet v1.4.30(BU00QA-5099)修換網域:host_config 缺列就跳過不新增,slot-game 段失敗時還原 use_zone 並寫 [SetDomain] log。HostGameRepository.cs 仍 1809 行超過硬上限,未拆。arcade-pvp 不跟著換另開單,QA 缺列商戶不補資料。
🔴 High: [偏好] tag 類型改為 lightweight(`git tag v<版號>`,不帶 -a)。zawa 之前偏 annotated,看過 83 個舊 tag 兩種混用後決定,舊 tag 不改。已寫進 USER.md。不確定 tag 類型時用 `git cat-file -t` 查,不要憑 agent 回報。
🟡 Medium: [經驗] 新遊戲 QA 上架(db_add_game):只補 slot-game 的 game、game_math、host_game 三張表。host_game 比照前一款遊戲、依 host 複製 rate_list 等欄位,SQL 含寫入前檢查、單一交易、驗證、註解掉的還原段。先在臨時庫整份跑過,QA 才執行。
🟡 Medium: [發現] QA 玩不了 PSS-ON-00181 的原因:資料庫已加,但 QA game server 沒有該款 math-data 檔,server 也沒重載。PM 說 dev 的 v3.5.2 可開,所以要先查 QA 有沒有部署該版。DB 上架完不等於能玩。
🟡 Medium: [專案狀態] devDB 代理出 00184 上架語法時,Excel 缺特規商戶分頁(#05)。做法是沿用 00183 的 #05 只換遊戲 ID,檔頭註明待同事確認,再用 dev 交易 ROLLBACK 驗證。獨家遊戲名單只有名稱沒有 host_id,先照全商戶做。
🟡 Medium: [偏好] devDB 新增帳號時,AI 提醒拼法可能有誤,zawa 回「不用糾正」。帳號名一律照 zawa 打的字建,不再糾正拼寫。權限比照指定的既有帳號 1:1 複製並逐行比對,history 與盤點表要補記。
🟡 Medium: [專案狀態] ansible v1.0.27:taskscheduling 部署排除 app/google-drive-credentials.json(換版前備份、換版後還原)。v1.0.26 誤含 dev/qa 的 group_vars,已改依檔名規則排除並在 verify_package.sh 補檢查。v1.0.26 zawa 決定不刪,留給保留最新 3 版機制清掉。
🟡 Medium: [經驗] 本地 branch 落後遠端且有重複 commit 時,用 `git rebase origin/main`,不用 `reset --hard`。rebase 遇未 commit 改動會拒絕,重複 commit 會自動略過。先跑 `git cherry -v origin/main` 確認。

Date: 2026-12-03

🟡 Medium: [決策] psapi-dotnet BU00QA-5099、5100 在 v1.4.26 進測期間修正:從 tag v1.4.26 開 `hotfix/v1.4.26.1`,cherry-pick 修正並在該 branch 打 lightweight tag(v1.4.26.1、v1.4.26.2),不合回 master,master 另在 release note 補條目。tag 會自動部署 dev,dev 因此停在 hotfix 版,zawa 說先不換回。
🟡 Medium: [專案狀態] psapi-dotnet v1.4.26.2(BU00QA-5100):Eventaward、EventScoreAward 交易內 6 個查詢沒帶交易物件,參數齊全時一律回 500。已補上,並在交易開頭鎖玩家列防重複派獎。master 的 v1.4.32 條目尚未發版。待排:派獎表 unique key(動 schema)、積分活動清單筆數上限、EventRepository.cs 約 1150 行拆檔。
🟡 Medium: [發現] MySqlConnector 2.4.0 在交易內執行的指令若沒帶交易物件會丟例外,除非連線字串設 IgnoreCommandTransaction(repo 與 ansible 都沒設)。測試做假連線,照此規則模擬,沒帶交易物件就丟同樣例外,舊寫法就能被測出來。
🟡 Medium: [發現] psapi-dotnet 的 Inner 端點被 IP 白名單擋下時回 403,但 GameAPI 自己的 log 查不到紀錄,排查要看 nginx。白名單值在 dev backstage 庫 `global_ip_whitelist`(section=IPFilter、key=Inner_AllowedSingleIPs),逗號分隔,約 30 秒生效。加 IP 前要先用 nginx log 確認實際來源 IP,新人回報的 IP 可能不是實際來源。
🟢 Low: [決策] psapi-dotnet 列管 endpoint(DEPRECATED-ENDPOINT-USAGE)10 月的 13 筆命中,AI 推定是 AI agent 的 dev 驗證(UA 為 curl),但 zawa 對來源 IP 沒印象。補記 AGENTS.md 與查白名單殘留兩件事,zawa 說與 hotfix 無關,先擱置。
🟡 Medium: [決策] hr 休息日規則經兩次調整。v1.28.2 先改為「以排班為上限」,v1.30.1 再改為正職休息日有打卡的班段就照排班全長計,遲到早退不減時數,遲到扣款照舊。整天沒打卡算 0,排班外的加班核准時段照實際打卡。休息日缺勤不算曠職、不扣底薪、不破全勤。
🟡 Medium: [決策] hr v1.30.0 所得稅:2026 年起依財政部 115 年度扣繳稅額表扣(員工都有填免稅額申報表),依扶養人數查表。每月加班費與休息日加給 46 小時內免稅,獎金欄分開算稅。舊的整筆 5% 規則不用於 2026 年。薪資單會寫明所得稅計算依據。
🟡 Medium: [經驗] hr 11 月薪資在 11-03 就按了確認,把月初的錯誤數字鎖死(曠職把未到的班算進去)。zawa 決定改回草稿重算(尚未轉帳)。v1.29.0 起已確認月份不能再按重新計算。待辦:曠職只算到今天、月底前鎖定要提醒,zawa 先不做。
🟡 Medium: [經驗] 稅率與起扣點這類法規參數,AI 先憑印象給的數字有誤,zawa 要求上網查後才修正。法規數字要先查官方來源再上線,來源寫進 tmp/ 或 docs/。
🟡 Medium: [偏好] hr 後台編輯打卡只改時間,不保留原時間,是 zawa 的明確決定,已寫進 docs/operations.md。AI 不要再提議保留原時間。要修正晚打卡,直接改時間並在操作紀錄寫明原因。
🟡 Medium: [偏好] zawa 不想為既有概念另造名詞。hr 的「跨段打卡」其實就是漏打卡,他問「為什麼要定義」,已從名詞表刪除。新增名詞前先確認不是 zawa 平常用語的同義詞。
🟡 Medium: [決策] hr 打卡機(Edge Function punch v1.15.4)加防重複:同一人 2 分鐘內同方向第二次打卡不另存,員工端仍顯示成功。已清 23 筆既有重複,清前把每筆寫進操作紀錄。已確認月份的薪資不重算。
🟡 Medium: [專案狀態] hr v1.30.2:打卡轉工時收進 frontend/lib/punch-hours/(pairPunches、computeMonthHours)。配對規則是同一台灣日內連續上班卡取最早、下班卡取最晚,跨日視為漏卡進複核。Edge Function 用 `npm run sync:edge` 同步前端原始檔,測試擋不同步。待做:排班函式改用共用台灣時間、punch-dedupe.js 納入同步。
🟡 Medium: [專案狀態] hr v1.31.0:產薪頁的加班費、獎金、請假扣款原本只存瀏覽器,產生薪資單時一律帶 0,所以員工 email 的 PDF 少獎金。改存新表 payroll_variables,欄位失焦才存並重算草稿,已鎖定月份唯讀,新增「重寄給此人」。已鎖定月份的更正由 AI 直接在 prod 做:先交易試跑並 ROLLBACK,UPDATE 帶舊值條件,寫操作紀錄,寄信由 zawa 自己按。
🟢 Low: [發現] hr 時薪員工計薪看班表班段、扣休息、套工時更正,不直接用打卡時間。打卡比計薪多的時間是提早到或晚走,沒有工時更正就不算薪。zawa 驗證 PT 時數時用這套邏輯重算。

Date: 2026-12-04

🟡 Medium: [專案狀態] psapi-dotnet NLog:`NLog:Enabled` 在 repo 與 ansible 設定都找不到,Program.cs 靠它決定是否 UseNLog,缺席時 ILogger 只進 docker stdout。v1.4.34 先把 3 個 filter 改用 NLog.LogManager.GetLogger 寫檔(寫進 code-style 規範),靜態 logger 的稽核 marker 不受影響。v1.5.4 已把 MEL 預設橋接到 NLog。
🟡 Medium: [決策] psapi-dotnet RD01-7262:/Host/SignIn、ChangePassword 沒白名單也不驗 JWT。AI 建議先掛 Inner 白名單,zawa 偏向先請維運用 zgrep 查約 7 週 log 再決定,程式暫不動。維運請求寫在 tmp/ops-request-RD01-7262.md。查 log 時不要用 grep -v 排除含單引號或 select 的行,會誤濾。
🟡 Medium: [約束] 維運交來的 log 壓縮檔曾兩次夾帶 SSH 私鑰(.pem)與 ssh_config。AI 不讀內容,解壓時排除,並提醒 zawa。zawa 說私鑰他自己處理,AI 不再追問。給維運的指引要寫明只附 log 與彙總,不附金鑰。
🟡 Medium: [發現] 掃描時 aux 又把明文密碼印進輸出:ansible 的 inventories/environment.ini 與 psapi-dotnet 的測試設定檔 appsettings.test.json 都有明文密碼進版控。後者已開單待確認,前者建議開單。是否換密碼由 zawa 決定。
🟡 Medium: [經驗] psapi-dotnet 在 hotfix branch 打 tag 後,master 的 RELEASE_NOTES 與 docs/tag_report 也要補同版條目。zawa 發現 v1.4.26.2 只寫在 hotfix 上,才補進 master。master 的 v1.4.32 隨後已打 tag,dev 從 hotfix 版回到 master 最新。
🟡 Medium: [專案狀態] hr v1.31.1 到 v1.31.2:zawa 都是寄出後才匯款,所以移除「標記已匯款」,流程變成 產生、確認鎖定、一鍵寄出,paid 欄位保留並標 DEPRECATED。審查發現舊條件順便限制了店別,拿掉後改由前端傳 store_id。另有 isLocked 共用函式與多餘 div 修正。
🟡 Medium: [決策] hr v1.31.3:2027 國定假日已對人事總處 116 年日曆核對,資料正確。holidays.js 規則改成舊年度不刪,否則舊年度補假會被當國定假日多算調移假,銀行營業日推算也會漏跳。2028 年等官方公告(約 2027 年中)再加。
🟡 Medium: [決策] hr LINE Pay 對帳:結算單與發票依撥款日歸月,不是交易日。手續費發票用未稅同日合計取整再加稅,系統用含稅費率逐筆取整,每月差幾元,zawa 沒要求補記。zawa 要 AI 直接改 prod 收支帳,雖然 daily-expenses 原寫老闆自己記。
🟡 Medium: [決策] hr 新增 /ledger skill(.kiro/skills/ledger)代記日常收支,用 code agent(sonnet),不用 opus。流程:讀輸入、查重複、算 LINE Pay 入帳日與手續費、列明細表等 yes、單一交易寫入、讀回核對。預設為現金支出、發票待收、不選類別。
🟡 Medium: [專案狀態] stocktake v1.4.0 到 v1.4.2:品項供應商改單選(migration 0007 限一品一供應商,仍存關聯表,因店員可寫 items 全部欄位)、移除品項分類(欄位保留停用)、目錄顯示最新盤點量。待收尾:ui.js 的 field() 殘留程式與「廠商」註解。
🟡 Medium: [專案狀態] stocktake 進行中:品項新增最小叫貨單位 items.order_unit(只存文字、可留空、輸入框附常用選項),migration 0008、v1.5.0,要重新部署採購信 Edge Function。zawa 的回覆與上線結果未見。盤點用量統計等累積 2 到 3 週資料再做。
🔴 High: [偏好] zawa 核准規則候選時,只屬單一 repo 的知識寫進該 repo(AGENTS.md、skill、名詞表),不進全域 USER.md。已核准派助手查 DB 或 log 的防機密外洩規則進 SOUL.md,line 與 modelRouting 兩行已從 USER.md 移除。
🟢 Low: [發現] ansible 重佈設定檔時內容沒變就不更新 mtime,所以不能用檔案時間判斷 dev 的 appsettings 是否過期。AI 曾因此誤判,比對 md5 才確認同步。

Date: 2026-12-07

🟡 Medium: [專案狀態] hr v1.32.0:新增「負責人代墊」勾選框與收支總匯「代墊撥還」卡。勾選後自動設銀行付款、入帳日為次月 5 號、歸屬月為購買月。`/ledger` 也支援「代墊 品項 金額」。DB 新增欄位,舊代墊帳已補標記。
🟡 Medium: [偏好] hr:zawa 每月要重複確認「撥多少給負責人」時,AI 建議做成系統勾選框與撥還卡,不靠說明欄寫「代墊」的約定,zawa 同意。重複的人工對帳,優先做成系統欄位,不用文字約定。
🟡 Medium: [發現] hr 店內現金推估現值轉負,原因是兩筆房租代墊的付款管道誤記為現金。12/03 改日期時管道沒跟著改,12/05 日期一到就從現金扣掉。這是資料誤記,不是程式錯。推估值突然變動時,先查「入帳日剛到」的筆,再比對盤點。
🟡 Medium: [決策] hr 代墊規則由 zawa 明訂:代墊一律走銀行,帳歸購買當月,下月 5 號才從銀行轉給負責人,遇週末也不順延。記帳時 spend_date 填轉出日,period_ym 填歸屬月。
🟢 Low: [發現] hr 用 `/ledger` 直接寫 DB 的帳,系統修改紀錄不會留痕跡,網頁記帳會留。AI 已提議開單,zawa 尚未決定。每月 5 號發的員工薪資,period_ym 記上個月。
🟡 Medium: [決策] hr v1.32.1:付款管道新增 foodpanda、Uber Eats,入帳算進銀行推估。每期撥款記 3 筆:收入(扣促銷折扣後的交易金額小計)、佣金、拒單費。佣金與拒單費綁定收入筆,入帳日為撥款日,歸屬月為結算月。商家促銷折扣沒進帳,不另記。
🟡 Medium: [專案狀態] hr 新增 `/delivery-payout` skill,流程為給對帳檔、三道金額核對、列明細、等 yes、寫入。目前只有 foodpanda 後半月已入帳,Uber Eats 等第一份對帳檔再補。前半月撥款日 zawa 說實際做時再記。名詞表已定案「外送平台撥款」「結帳週期」。
🟡 Medium: [專案狀態] income_ana:zawa 說明不會再用它,外送平台改在 hr 記帳。USER.md 該行的方向描述(用 hr ledger 重算 10 月損益)要更新或移除。
🟡 Medium: [發現] foodpanda 11/16–11/30 對帳單:佣金率 28%,佣金基礎比交易金額小計少 136 元,對帳單沒寫原因。4 筆自取單也被抽佣金。food_delivery 目前用 35% 計算,與對帳單差異尚未核對。
🟡 Medium: [專案狀態] psapi-dotnet v1.4.34(RD01-7262)已發版並驗 dev:/Host/SignIn、/Host/ChangePassword 掛 Inner 白名單,外部回 403,並寫 DEPRECATED-ENDPOINT-USAGE log。依據是 prod 32 台約 7 週 nginx log 共 10.6 萬筆,全是試探,依回應大小判斷無成功呼叫。Jira 已回覆。
🟡 Medium: [偏好] psapi-dotnet:判斷列管 endpoint 有沒有人用,只看 prod log。dev 的命中不記錄,也不拿來決定保留或刪除,以免與 prod 不一致。已寫進 AGENTS.md。
🟢 Low: [發現] psapi-dotnet HostController.cs 達 323 行,超過軟上限。LogDeprecatedUsage 在 3 個 Controller 各有一份相同副本,可抽共用。審查建議項目,這次沒做。
🟢 Low: [經驗] 只看回應 200 不能判斷攻擊是否成功。分析 nginx log 時,拿回應大小對照程式成功路徑的最小輸出,再下結論。前提是確認 log_format 的欄位位置,維運沒給時要註明是推定。
🟡 Medium: [發現] 這台 WSL 的 Windows C 槽滿了(只剩不到 1G),WSL 的 vhdx 在 C 槽,D 槽有大量空間。只刪 WSL 內檔案不會縮小 vhdx,根本解法是 `wsl --manage <發行版> --move D:\wsl`。AI 的 rm 被權限規則擋下後沒有繞過,改給 zawa 指令自己執行。

Date: 2026-12-08

🟡 Medium: [發現] hr 收支總匯的「上個月現金流總匯」按歸屬月份加總,不是正式損益表。設備這類一次性支出整筆算當月,平台費與代墊也算進支出。看損益時要先拆成食材、人事、固定、平台費、一次性五塊。
🟡 Medium: [專案狀態] hr 2026-11 損益分析:食材約占收入 36.5%,屬正常。人事約 45%、房租約 28%,固定成本撐不起營收,扣一次性支出後經常性仍虧,估計營收要約 42 萬才打平。報告在該 workspace 的 tmp/analysis-2026-11.md,第 4、6 節已過時。
🟡 Medium: [偏好] hr:11 月電費、電信、勞保、補充保費這類小額跨月帳單,zawa 決定都歸繳費當月,不追帳單月份去改歸屬月。AI 之後不必為這類小額差異逐筆核對歸屬月。
🟡 Medium: [發現] hr 2026-11 的 foodpanda 前半月與 Uber Eats 在 prod 都沒有紀錄。zawa 說那時沒做外送,所以 11 月外送收入只有後半月那一期。補 10 月以前的外送帳前,先問 zawa 當時有沒有做。
🟡 Medium: [偏好] hr 名詞表:zawa 認為「入帳日」「銷售日」是一般欄位名,太泛用,不適合當名詞表詞條,AI 已刪除。名詞表開頭規則補一句「欄位名的一般日期不收」。「歸屬月份」「手動變動」「外送平台撥款」「結帳週期」經 zawa 確認後定案。
🟡 Medium: [決策] hr 店內現金盤點的日期規則:營業結束後點的填當天,隔天早上點的填前一天,否則當天收支不會算進推估。12/06 補了一筆盤點,之後推估與實點對不上就從這天往後查。
🟡 Medium: [決策] hr `/ledger` 記帳慣例:「勞工退休金」依 zawa 指定歸薪資類,管道現金,發票 pending。蝦皮購買的代墊,payee 填「蝦」、類別耗材雜支、note「蝦_品名 代墊」。庫內已有同金額同日的既有筆時,先問是不是同一筆,是就只改該欄位,不新增。
🟢 Low: [發現] hr 用 `/ledger` 直接寫庫不留修改紀錄的問題,已開單 docs/issues/261207ledger-skill-audit-log.md(branch issue/ledger-skill-audit-log),狀態待確認,這次沒改程式。
🟢 Low: [專案狀態] hr 已開單 docs/issues/261207docs-dedupe-phone-pin.md:「PDF 密碼是手機末 4 碼」與打卡碼說明重複寫在多份文件,要收成一處,其餘指向它。同單記錄 requirements.md 有一處指錯章節。
🟢 Low: [發現] psapi-dotnet 分析維運交的 nginx log 時,維運的遮罩清單漏了 password[]、host_user、account 這類參數名,約有 37 筆帳密類參數沒遮。攻擊者還送過 prefix[$ne] 這種查詢注入寫法。給維運的指引下次補齊遮罩參數名。
🟢 Low: [專案狀態] store-menu:「鯛魚」改「台灣鯛」,價格不變。原有測試禁止出現「台灣」二字(防舊品項「台灣豬肉片」回來),已縮成「台灣豬」。worktree 沒有自己的 .venv,build 借用 ~/orca/projects/store-menu/.venv。
🟢 Low: [流水] zawa 請 AI 修飾尾牙資深卓越獎的提名稿。AI 從 hr 專案的 work_report 工作日誌補具體事蹟,日誌只涵蓋 9 到 10 月,所以建議 zawa 補上年度代表作與非工作事蹟,量化數字因 KPI 口徑還在試行而不放。

Date: 2026-12-09

🟡 Medium: [專案狀態] debDB(orca workspace RD01-7278)是 dev/qa 資料庫工作專用的新 repo,已 commit 在 branch 上,尚未合進預設 branch,也沒 push。連線入口 scripts/db.sh,憑證從 ~/.config 讀,密碼走環境變數,repo 內只放 .env.example。預設只放行 SELECT、SHOW、DESC、EXPLAIN,多語句、非唯讀語句、不帶 -e 的 stdin 一律拒絕,寫入要加 --write 且先經 zawa 確認。dev/qa 不連 stage 與 prod。
🟡 Medium: [約束] debDB 的 dev/qa 唯讀帳號目前被鎖,查詢實際用有 DDL 權限的帳號,只靠腳本與規則約束,直接用 mysql 連線不受限。真正的唯讀保護要維運解鎖或另開 SELECT 帳號,zawa 尚未決定。
🔴 High: [約束] AI 說要遮蔽機密、只列 key 名稱,但遮蔽指令沒生效,dev/qa 資料庫密碼仍印進 session 輸出。找連線設定時,不要靠事後遮蔽,改用只輸出 key 名稱的指令(例如只取 `cut -d= -f1`)。外露過的密碼要提醒 zawa 考慮更換。
🟡 Medium: [決策] RD01-7278:prod SG4-G3 缺 calc_acc_member_game_hourly_query_by_min,Event Scheduler 每 30 分鐘報錯。dev 與 qa 都有這支 SP(event_acc_member_combined 在分鐘 25、55 呼叫),是在用的。AI 判斷要保留,請維運在 SG4-G3 補建(用 prod 版 ref.txt),不要註解整個排程,否則連每 5 分鐘的分鐘報表一起停。已提 4 項決定給 zawa,尚未回覆。
🟡 Medium: [發現] prod 與 dev/qa 的小時彙總 SP 差異:prod 用 cursor 逐 host 與 REPLACE INTO,dev/qa 用單句 INSERT ON DUPLICATE KEY UPDATE。host_level 一個取 minutely 的值,一個寫死 0,是唯一可能讓結果不同的地方。補建前要確認 minutely 的 host_level 是否全為 0。
🟢 Low: [發現] 維運提供的 prod SP 的 DEFINER 帳號在 dev 與 qa 各不相同(mis、sa),補建到新區前要先確認該區有對應帳號,否則 SP 建得起來但執行會失敗。
🟡 Medium: [約束] orchestrator 沒有 shell,要查 Jira 與 DB 必須派 aux。aux 的 rm 被權限規則擋下,暫存檔(tmp/ 下的 Jira 原始資料與名單,以及 /tmp 下轉檔腳本)沒刪成,只能請 zawa 手動刪。派 aux 前要規劃暫存檔放 tmp/,結束時能逐檔刪。
🟢 Low: [經驗] 含 DROP TABLE 字樣的測試語句會被 shell deny 規則整個擋下,連同同一指令裡的 chmod 也沒執行。驗證腳本是否拒絕寫入時,改用不含 DROP 的語句(例如 DELETE),並重跑被連帶擋掉的步驟。

Date: 2026-12-10

🟡 Medium: [發現] hr LINE Pay 手續費發票由兩家賣方各開一張,合計對的是撥款入帳月(不是交易月),次月 3 號左右就會收到。逐筆 2.31% 估算與發票每月差幾元,所以改以發票為準。12 月發票收到後,貼給 /ledger 記一筆。
🔴 High: [經驗] 刪正式資料前列的待刪清單可能漏筆。hr 刪每日手續費時,清單漏了一筆 period_ym 為空的舊筆,是 code 刪後驗「剩餘應為 0」才發現。大量刪除流程要含刪後讀回驗證,不符就停下問 zawa,不自行擴大刪除範圍。
🟡 Medium: [決策] hr Uber Eats 撥款比照 foodpanda 拆 3 筆:銷售額為收入,平台服務費與修正扣款為手續費類支出並綁定收入筆。服務費有發票,直接扣款的修正扣款不需發票。已寫進 /delivery-payout skill,第一份對帳摘要成為格式實例。
🟢 Low: [發現] hr 由 AI 直接改 prod 的發票狀態(已收),不會寫 audit_logs,網頁按已收才會。這是 261207 audit-log 議題的又一個實例,方向仍待 zawa 決定,這次沒補寫。
🟡 Medium: [決策] store-menu 外帶點餐單與內用單共用 menu.yaml,build 同時產出 menu.* 與 takeout.*。鍋物價為內用價減 takeout.soup_discount(85),不做素食湯底,頁首改黑底「外帶」字樣不放填寫欄。外帶加點 9 項放原素食湯底位置,小菜空白列用 takeout.sides_blank_rows 覆蓋。
🟡 Medium: [決策] store-menu 外帶單底部「貼心叮嚀」改成「食材產地」7 條(豬、牛、牛五花、羊、台灣鯛的產地,加重組肉僅供熟食與更換菜品聲明)。名詞定案:組合肉就是重組肉。內用單暫不加。
🟡 Medium: [待辦] store-menu 產地與重組肉標示文字是憑記憶寫的,尚未對照食藥署公告;內用是否也要標,取決於店內有沒有海報或立牌。兩項已記在 AGENTS.md 待辦。
🟢 Low: [發現] store-menu 外帶加點加到 9 項後擠壓同欄列高,大肉盤最後一列被裁掉。原測試只量區塊底部抓不到,是 zawa 看圖才發現。已補逐列檢查的版面測試,版面改動後要看 PNG。
🟡 Medium: [專案狀態] psapi-dotnet 請求簽章(目標 v1.5.0):sign-core(f568fc2)與 sign-out(1b810f5)已實作並 push 到 zawachiu/br-sign。zawa 指示這次不合 master、不打 tag,所以不上 dev。sign-in(驗章 middleware)待 SetHostDomainV2 與 GenerateToken 兩題回覆後實作。
🟡 Medium: [決策] psapi-dotnet 簽章範圍改成只驗清單上的 52 支(Funds、Admin、PromotionSpin、Ups、Host 域名 3 支、Feed 19 支),其餘不驗。zawa 的理由是不用簽的太多。用 [RequireRequestSignature] 標記加快照測試鎖清單,新增 endpoint 必須分類。玩家瀏覽器與 Inner 端點不簽。
🟡 Medium: [決策] psapi-dotnet host_sign_config 一線路一列,含 out_secret、out_prev_secret、out_enabled 與 in_secret、in_prev_secret、in_mode(0 不驗、1 僅記錄、2 強制)。secret 明文存,因 game server 也要讀。快取 30 秒、只放記憶體不放 Redis。不設全域總開關,緊急停用改 DB 的 in_mode。
🟡 Medium: [決策] psapi-dotnet 簽章失敗處理:平台算不出簽章就不送、當失敗(zawa 不要「改成不簽」的退路);讀 config 失敗放行並記 Error;Redis 故障改記憶體去重;in_mode 非法值當僅記錄。CloudFront 是否轉送 X-Sign-* header 先不處理,上線遇到再說。
🟡 Medium: [發現] RD01-7283:prod 後台(PHP)game_history 的 sn 參數有 SQL 注入,造成 DB CPU 滿載。GameAPI 的 /Feed/GameHistory 系列用參數化查詢且 sn 為 UInt64,不受影響。待 zawa 決定是否擴大做整個 repo 的 SQL 拼接稽核與 Jira 回覆。

Date: 2026-12-11

🟡 Medium: [決策] psapi-dotnet BU00QA-5163:商戶 API 熔斷器改依 host_id 分組(無 host_id 退回依網域),只有逾時與連不上計入失敗,商戶回任何 HTTP 狀態都不計。舊版一個 container 共用一個,連打無效 token 就讓所有商戶停約 30~70 秒。
🟡 Medium: [決策] psapi-dotnet 熔斷器管線順序改成熔斷器在外、逾時在內。舊順序逾時在外層,熔斷器看不到逾時,所以逾時從沒被計入。逾時改用商戶自己的 request_timeout,對外仍回 err_code=3,host_error_log 的 30 秒逾時由 6 變 3。
🟡 Medium: [偏好] psapi-dotnet:AI 建議 BU00QA-5163 從 master 發 patch(問題 v1.4.26 就有,不是進測版本造成),zawa 要求仍做成進測版本的 hotfix(v1.4.32.1)。進測版本抓到的 bug 一律走 hotfix,不看何時引入。
🟡 Medium: [決策] psapi-dotnet hotfix 連做(v1.4.32.1 到 .3):每個從前一個 hotfix tag 開,只放該修正。hotfix 與 master 的 commit hash 不同但內容相同。master 併入未打 tag 的 v1.4.35 條目,hotfix 的 release note 與 tag report 只在 hotfix branch。
🟢 Low: [發現] psapi-dotnet 單元測試間歇失敗:SwaggerRemovedTests 漏標 Integration trait,會啟動整個 app 並改 CDNIPChecker 靜態狀態,與 IPFilterServiceTests 並行互相干擾。新增測試改變時序才浮現。已用 CdnStaticState collection(DisableParallelization)修。
🟡 Medium: [專案狀態] psapi-dotnet v1.4.32.2(BU00QA-5168):活動派獎 Eventaward、EventScoreAward 的 amount 為 0 或未帶,改回 status_code=7,不再寫 0 元派獎紀錄。舊版會佔掉名次,之後送正確金額回 12。已被 0 元紀錄佔掉的名次不會自動恢復,QA 要換名次測。
🟡 Medium: [專案狀態] psapi-dotnet v1.4.32.3(BU00QA-5169):換網域 Telegram 通知,V1 首行標成功或失敗,V2 failed 改列 host_id,API 的 error_list 不動。TelegramNotification 失敗重送 3 次(2、5、10 秒),單次逾時 10 秒,最終失敗寫 `TG-NOTIFY-FAILED`。通知 400 的成因未證實,Lambda 不在此 repo。
🟢 Low: [待辦] psapi-dotnet:`TG-NOTIFY-FAILED` 要補進 master 的 AGENTS.md 稽核標記表。hotfix v1.4.32.3 不合回 master,所以同一修正要另在 master 併入並寫進 v1.4.35 條目。
🟡 Medium: [專案狀態] debDB 的 Debezium 裝在高雄 dev DB(MySQL 在 docker 容器,先前誤記成正式 DB),12-17 啟動、12-18 維運驗收通過(Athena 查到新增、修改、刪除)。已開 TLS、binlog ROW、保留 7 天。臨時管理帳號保留,因 root 密碼無人知道。dev DB 的事都用 debDB repo。
🟡 Medium: [決策] Debezium 機密處理:不用文件的 BY RANDOM PASSWORD,密碼在主機端隨機產生、寫入 600 權限檔,AI 與 zawa 都看不到。root 密碼沒人知道,不重設 root,重啟時用 init_file 建臨時管理帳號;重啟後移除 init_file 並刪 SQL 檔,帳號與密碼檔等 Debezium 驗證完再刪。SSH 用 ssh-copy-id,MySQL 用 mysql_config_editor login-path。
🟡 Medium: [決策] hr v1.32.4:員工月中換店,新店產薪會以 (employee_id, period_ym) upsert 蓋掉原店已鎖定的薪資單。決定用「擋」不改唯一鍵:一人一月只該一張,改每店一張會重複扣勞健保、勞退、所得稅。略過別店已鎖定的員工,預覽與 CSV 同步排除並提示。草稿照舊搬到新店,離職結算不排除。
🔴 High: [經驗] 多步寫入沒有交易時,先寫內容,最後才改狀態旗標。hr 審查發現 confirmPayroll 先改本期狀態再改薪資單,後者失敗會顯示已鎖定、單卻是草稿,按鈕全灰且一鍵寄出寄 0 封,畫面救不回來。已對調順序並補失敗後可重按的測試(待發 v1.32.5)。
🟡 Medium: [待辦] hr 審查發現但不在這版修:send-payslip Edge Function 的 console.error 會把收件人 email 寫進 log,zawa 同意另開單改記薪資單 id。月中換店前的出勤仍標原店,新店產薪可能漏算,尚未驗證。
🟡 Medium: [發現] psapi-dotnet 簽章規劃:SetHostDomainV2 的商戶在 body(最多 50 家),GenerateToken 不讀 host_id,依「query 沒 host_id 就不驗章」都會繞過。planner 建議 V2 這次不驗(52 變 51 支),GenerateToken 照掛並記已知缺口。zawa 回覆未見。另開單 [261209]psx1-logout-hits-auth(PSX1/Logout 實際打到 auth),待確認。

Date: 2026-12-14

🟡 Medium: [決策] repoManager 新增 ops agent:只透過 ssh 在遠端用 sudo,本機開頭或串接的 sudo 都擋,不放進信任清單,每次派出要 zawa 核准,已納入 sync-kiro 備份。起因是沒有 sudo 時高雄 DB 主機的維運做不下去。
🟡 Medium: [發現] ops 派出後仍被 orchestrator 的 `*sudo *` 規則擋下,證實 subagent 同時受父層規則約束。orchestrator 該條改成 `sudo *`(只擋開頭)後,ops 的遠端 sudo 才放行。code 的 commit 訊息含「sudo 」字樣也會被擋。
🔴 High: [經驗] 對正式主機改設定的 script 要先預演,並把預期改動行數當檢查。這次預演期望 4/4、實得 2/2,抓到 sed 漏掉行尾註解。失敗還原路徑要連密碼檔與臨時帳號一起清,不能只還原設定檔。
🟡 Medium: [偏好] zawa 授權 ops 用 sudo 後,希望 AI 直接執行,不要把指令丟回給他手動跑。但重啟會中斷 50 多條外部連線,AI 仍先列出連線來源,等他回「可以」才動手。
🟡 Medium: [專案狀態] psapi-dotnet v1.4.35(BU00QA-5178)補強 PromotionSpin 參數檢查:活動已結束回 7、玩家不存在回 1、金額超過 120,000,000,000 cent 回 15、ID 超過 64 字回 7、同 txn_id 內容不同回 12(完全相同的重送仍回原 grant)。已合 master 並打 tag,dev 13 項驗證通過,Jira 已回覆。
🟡 Medium: [偏好] psapi-dotnet 5178:AI 建議不檢查玩家是否存在,zawa 仍要求擋。zawa 一度要同 txn_id 一律拒絕,聽完商戶重試可能重複贈送的風險後,同意保留冪等。業務規則 zawa 偏嚴格,AI 要先講清楚風險再讓他定。
🟡 Medium: [發現] psapi-dotnet dev 的 Admin 端點受各商戶 `Admin_AllowedMaskedIPs` 限制。本機經 NAT 後,dev 看到的來源在另一段網段,只有部分測試商戶放行。整合測試寫死 TEST6 與偽造 X-Real-IP,在本機跑會全部 403,後續要改成可設定 host。
🟡 Medium: [經驗] /pipeline 收到 Jira 卡但 workspace 屬別的 repo(hr 的 worktree 對到 psapi-dotnet 的卡)時,orchestrator 先派 aux 讀卡判斷歸屬。不屬於當前 repo 就停下請 zawa 換到正確的 workspace 再跑,不在錯的 repo 動手。
🟡 Medium: [偏好] hr /ledger:食材供應商(鼎宇、陳家肉品、統佑、好運通、米樂家等)的支出類別要設「食材」,因為 zawa 靠類別找帳。他要求把類別空白的供應商筆補上。把這個預設寫進 skill 的提議還沒回覆。信用卡收入管道用 creditcard,入帳日記當日。
🟡 Medium: [專案狀態] hr 第三輪 /improve-codebase-architecture(zawa 指定只挑一件):選收支記帳資料層改走假 Supabase,假 client 補 `.or()` 解析,預計 v1.32.6。planner 沒有 shell,報告檔名日期取最新版日期(261210),不是今天。
🟡 Medium: [專案狀態] ansible v1.0.28:backstage 部署排除 app/google-drive-credentials.json 與 google-api.json。artifact 內的刪除,目標機既有的保留,目標機沒有就不會有,維運要手動放。流程是先 sync 到測試機給 RD 驗,RD 回報 OK 才打包。dev 實跑只驗到缺檔情況。
🔴 High: [偏好] 回覆語言會漂成英文:12/14 psapi-dotnet orchestrator session、12/16~17 psapi-dotnet 與 hr_db 長 session 都再犯,zawa 問過「USER.md 有說用中文嗎」。長 session 與子代理通知後的下一則最容易變英文,每則回覆送出前都要檢查是繁體中文。
🟢 Low: [發現] hr 米樂家 11 月發票含稅總額與未稅相符(未稅乘 1.05),帳上 6 筆合計比發票多 101 元,子集合比對湊不出來,需要發票明細才能查。AI 沒改任何資料。

Date: 2026-12-15

🟡 Medium: [專案狀態] psapi-dotnet v1.5.1(RD01-7042):SetHostDomainV2 查商戶出錯時改回 403,log 記 reason=host_lookup_error。不存在商戶回 500 的根因是預設 SlotGame 連線失敗,維運說的「查無就丟例外」不成立。Stage 的預設連線是否異常待維運確認。Jira 回覆草稿待 zawa 確認。
🟡 Medium: [決策] psapi-dotnet 對外不區分「查無商戶」與「DB 故障」,一律回 403,內部用 reason 與 Error log 區分。若 DB 故障回 503,外部就能用 403/503 差異列舉商戶是否存在。
🟡 Medium: [發現] psapi-dotnet RD01-7042:v1.2.3 沒有 403 路徑,prod 11/07 的 787 筆 200 判斷全是 status_code=14(不在白名單)、整批被拒、未寫入,信心約 90%。依據是 body 大小公式,50 個 32 字元 id 剛好 1,819 bytes。要排除寫入,請維運查 monitor 通知與 host_domain_log。
🟡 Medium: [待辦] psapi-dotnet 熔斷 issue(261215 sethostdomainv2-host-lookup-no-breaker,待確認):不存在的商戶改走預設連線查 BackStage,失敗無保護且查無不快取。建議只對預設連線加熔斷(連續 5 次失敗熔斷 30 秒),查無負快取 30 秒。呼叫點用語法樹算是 92 處,grep 的 103 行含定義、註解與 log。
🟡 Medium: [決策] psapi-dotnet Promotion Spin 新增風控係數 risk_ratio(CreateEvent 選填):不填或 0 當 100,1~99 回 7,超過 10000 回 15,DB 欄位 INT UNSIGNED 預設 100。GameAPI 只驗證與儲存,超限關閉活動由 GS 做,告警不在範圍。migration 版號 v1.5.0 要與 master 已有的 v1.5.0 tag 核對。
🟡 Medium: [偏好] zawa 不要 AI 加規格書沒寫的東西。AI 建議 EventStatus 回傳 risk_ratio,zawa 回「文件沒有寫吧?」,AI 改成不做。規劃時只做規格明載的項目,自己的建議要標明是建議。
🟡 Medium: [決策] psapi-dotnet Integration 測試去掉寫死 DB 帳密:連線字串只讀環境變數 ConnectionStrings__SlotGame,缺設定時用 [IntegrationFact] 跳過,API 位址可用 IntegrationTest__* 覆寫。zawa 決定 dev 密碼不換、不改寫 git 歷史,只去除版控內的資訊。
🟡 Medium: [經驗] 派 aux 盤點寫死帳密時,第一次 grep 又把含密碼的整行印進輸出(這次是 psapi-dotnet)。prompt 要寫明只列檔名與行號、不印行內容,或先遮罩再輸出。清除後用暫存雜湊或 grep -F 比對確認 0 命中,暫存檔用 shred 刪。
🟡 Medium: [偏好] zawa 嫌 hr 假 Supabase 遷移「連改好幾次」,要求一次做完。同類遷移合併成一次 /pipeline,分版本依序上線,不要一批一批問。
🟡 Medium: [專案狀態] hr v1.32.8:離職結清寫入順序改成 特休結清、快照、刪未來排班與排休、員工停用、稽核。前四步失敗時員工仍在職,可直接重按。最後稽核失敗無法重按,zawa 已接受。
🟡 Medium: [決策] hr 的 /ledger 搬到 hr_db(AGENTS.md 較小),算日期仍 import hr 的 bank-days.js 等相依檔。記帳前先 fetch hr,本機落後且相依檔有變就停下請 zawa 先在 hr pull;fetch 失敗只提醒、照用本機;不自動 pull(hr 可能有改一半的程式)。允許寫 prod,仍先列明細等 yes;每天開新 session、用 code agent。
🟡 Medium: [決策] hr 月結廠商(如鼎宇)記帳:spend_date 填實際付款日,period_ym 維持歸屬月,說明加送貨日,保留一單據一筆。付款日要對上現金推估,否則已過盤點日的帳不會扣現金。
🟡 Medium: [偏好] hr /ledger 日期:zawa 貼的收入日期若對不上今天或晚於今天,AI 先問,不當作今天。他會直接打要記帳的日期。zawa 曾一度說別問,後來發現是自己打錯又改回要問。
🟢 Low: [專案狀態] hr_db 已 onboard orca:dev 已停用,只收 .env.prod 到 ~/.config/hr_db,setup hook 已生效。來源 repo 的舊 .env.dev 與 .bak 備份要不要刪,zawa 尚未回覆。
🟡 Medium: [決策] repoManager 收斂為單一 clone `~/orca/projects/repoManager`,`~/proj/my/repoManager` 改為指向它的 symlink,舊 clone 移到 `~/.cache/repoManager-old-clone-261215`。主 clone 靠 `scripts/self-update.sh`(cron 每天、close-session 呼叫)用 ff-only 跟上 main。steering symlink 與 crontab 已改指新路徑。

Date: 2026-12-16

🟡 Medium: [專案狀態] psapi-dotnet BU00QA-5162:SignIn 寫 host_error_log 時傳成內部 host_id(應傳商戶代碼),查不到商戶就靜默不寫。ChangePassword 的 err_descr 為 null,撞 NOT NULL 而回 500。修在 master,cherry-pick 到 hotfix v1.4.32.5。err_descr 寫 `signin member=<id>: <描述>`,存入前 null 轉空字串。
🟡 Medium: [專案狀態] psapi-dotnet log-newline-injection:NLog.config 以 safeMessage 變數(兩層 ${replace})把 LF、CR 換成可見的 \n、\r,exception target 不包。內建 replace-newlines 處理不了單獨 CR。ansible 同步改。HostApi 熔斷等 6 處刻意多行 log 會變單行。分支未合 master,dev 未驗。
🟡 Medium: [決策] psapi-dotnet #6999:PSX 啟動 log 的 final_download_url 把 query 整段換成 `?<redacted len=N>`。入站 /launch 的 access_token 維持不遮(沿用 11/24 政策)。只改 log 原本不單獨打 tag,這次因 prod 可能持續寫出玩家憑證而例外,打 v1.5.5。
🟢 Low: [經驗] 判斷版號有沒有被用掉,要 `git fetch --tags` 看實際 tag。release note 的「v1.5.5(尚未 tag)」條目不算佔用。zawa 記得 v1.5.5 用過,查證後發現只有條目、沒有 tag。
🟡 Medium: [專案狀態] psbackstage_v2(後台 PHP)安全修復分 A 全域預設登入 middleware、B 三支入口(game_history、recreate_connection、2fa/reset)、C ResourceController 等 SQL 綁定(單檔約 2.4 萬行)。A 上線先關入口,C 修完前不重開、不換 token。從 v1.3.97.1 開 hotfix/v1.3.97.2 讓 BR2 也有修。
🟡 Medium: [偏好] psbackstage_v2:zawa 以為文件的「順序 1」是 A、B、C 三項,AI 卻把 C 排到下一輪,被糾正。文件已定優先順序和範圍時,AI 照文件,不自行縮減。要提前或延後某項,標明是建議。
🟡 Medium: [經驗] 每日記帳換 repo 只省 AGENTS.md 約 2k token/輪。影響更大的是每天開新 session(對話越長,每輪重送越多)和用 sonnet 的 code agent,不用 opus。評估省 token 時先看 session 用法,不只看 repo 大小。
🟡 Medium: [決策] store-menu 毛利定義為 (售價 − 食材進貨成本) ÷ 售價,不含損耗、湯底、人力,目標 60%。成本寫進 docs/costs.md(好運通 2026.11.10 報價)。台灣鱸魚 140g 賣 149(約 67%),台灣鯛改名台灣鯛魚。蝦子、蛤蜊待補。報價單沒寫鱸魚產地,印「台灣」前要先向廠商確認。
🟡 Medium: [偏好] store-menu:zawa 為了同一份菜單內的價格差異化,讓鱸魚比台灣鯛貴。已定價的台灣鯛魚(99 元,毛利約 52%)不為湊 60% 而調價,魷魚、扇貝也低於 60% 同樣不動,只把毛利現況記進文件。
🟡 Medium: [專案狀態] ai_mkt 聖誕活動(12/19~12/27):LINE 集點卡內用每滿 200 元集 2 點,外送不適用,領卡送的 1 點不加倍。LINE 群發 12/17~18 發 1 則。集點卡 12 點換 2 份豬牛羊三選一加 2 份牛五花,AI 先前講錯由 zawa 糾正。
🟡 Medium: [約束] ai_mkt 品牌:加盟店 logo 不能改。黑字版 logo 沒有原始檔,節日活動先用紅底風格加節日裝飾,裝飾不疊在 logo 上,等總部給原始檔才用粉紅慶祝風。價格以 store-menu 的 menu.yaml 為準,這個 repo 不存價格。
🟡 Medium: [偏好] ai_mkt:zawa 開場就要求缺資訊要問他、不要猜。店家資料(地址、營業時間、連結)、集點卡規則 AI 都先列問題,不自己補常見做法。發布包的 API 重新評估條件:每週超過 3 篇、需固定時間自動發文、手動貼文成負擔。
🟡 Medium: [發現] debDB 高雄 DB 主機唯讀檢查:VM 8G、可用約 2.5G 且已用 swap,低於 Debezium 文件要求的 4G。沒裝 docker compose plugin,ubuntu 不在 docker 群組。MySQL 在容器跑約 77 天,另有 33061 與用途不明的 5678 轉發。要先調降 mem_limit 或加記憶體。
🟡 Medium: [決策] repoManager heartbeat commit 後先 fetch 再 rebase 到上游才 push。OBSERVATIONS.md 設 merge=union,兩邊在檔尾追加都保留。其他檔衝突就 rebase --abort,不 push 也不 force。有已追蹤的未 commit 變更則略過。log 另寫 ~/.local/share/ai-heartbeat/heartbeat.log。

Date: 2026-12-17

🟡 Medium: [專案狀態] hr v1.32.9:產薪流程集中到 openPayrollPeriod(lib/data/payroll/period*),按鈕規則表放 admin/js/index-period-view.js 純函式。design-it-twice 選 B 版(每個動作一個函式),不選 A 版(run('動作') 字串、資料層反呼叫頁面)。使用者看得到的改變:載入中與開期失敗時四顆按鈕停用,試寄改走正式附件組裝。
🟡 Medium: [經驗] hr 產薪頁沒有 DOM 測試,審查靠逐行對照舊版,抓到「換月份載入失敗時 P 仍是上期,按確認鎖定會鎖錯月份」。重構有狀態的頁面物件時,載入前與載入失敗要先清空舊物件並停用動作。
🟡 Medium: [決策] hr v1.32.10(fn v1.15.7):5 支 Edge Function 的業務段收成單一來源 frontend/lib/edge-handlers/,sync:edge 複製到 _shared,index.ts 只留 Deno 外殼,mock 與正式共用同份程式。這台機器沒有 deno,只能靠部署後 401 冒煙與 zawa 實測。
🟡 Medium: [決策] hr v1.32.11(fn v1.15.8)信件 HTML 跳脫:本機 Node v20 無法 import .ts,不升級 Node(會動到所有專案環境),改把組信件函式搬成 frontend/lib/payslip-mail-html.js 走 sync:edge。要測的邏輯寫成 JS,.ts 只留外殼。該 repo 的 /pipeline 有例行部署授權,測試全綠後自動合 main 並部署。
🟡 Medium: [專案狀態] hr_db 只有 prod,dev 已不存在,文件的 dev 說法已移除。寫入規則:寫前說明改什麼與影響哪些列,破壞性動作先確認;DDL 或多列異動放 begin/commit,先 select 確認範圍,寫完讀回核對。docs/schema.md 改從 prod 產生(0054 版,35 張表)。
🟡 Medium: [決策] hr_db 每日備份:/ledger、/delivery-payout 寫入成功後跑 scripts/backup-prod.sh,pg_dump 直送 age 加密到 hr_db 主 repo 的 dumps/,只留一份、不進 git,新檔解密驗證通過才覆蓋舊檔。已實際還原到暫時庫比對,資料一致。DB 免費方案上限 500MB,現約 16MB,只監看,超過 400MB 才提醒。
🟡 Medium: [偏好] zawa 說 hr 的 R2 雲端備份(ENABLE_DB_BACKUP 是否啟用)不用再追蹤,AI 不要再提醒。備份檔與 age 金鑰都在這台電腦,電腦壞了會一起沒,這個限制已告知。
🟡 Medium: [偏好] hr_db /ledger 簡寫:現=cash、信=creditcard(spend_date 當日、不填 sale_date)、line=linepay、「支 名稱 N」=現金支出且發票 pending。zawa 要求寫進 AGENTS.md,之後不再問「信」是什麼。
🟡 Medium: [發現] hr time_punches 的防修改 trigger 早已被 migration 0040 移除(10/29 老闆決定打卡可直接編輯與刪除,只留 audit_logs),hr_db 文件卻仍寫 append-only。文件與 migration 對不上時,以實查 prod 為準。
🟡 Medium: [專案狀態] psapi-dotnet v1.5.8:Telegram 通知改走具名 HttpClient Telegram,共用 OutboundCertValidation(C-13,仍 report-only,AllowInvalidCertificates 維持 true),移除全域憑證放行與 TLS1.1。新版啟動後尚無實際通知,Lambda 憑證是否合格要看第一次 OUTBOUND-TLS-CERT-INVALID client=Telegram。
🟡 Medium: [決策] psapi-dotnet v1.5.9:Telegram 送出鎖由全域改依通道各一把,頻率限制是依通道或全域未經確認。上線後看 [SendTG] Warn 與 TG-NOTIFY-FAILED,變多就退回全域鎖或錢包告警獨立路徑。佇列上限會丟告警,需維運同意,這次不做。
🟡 Medium: [決策] food_delivery:zawa 決定不參加 Uber Eats 一月滿額折。理由:利潤主要來自內用,外送只為行銷,現場忙會關外送,多外送單只會搶內場人力。AI 先以打知名度建議參加,被這個營運限制推翻。原則已寫進 AGENTS.md「經營定位」。評估外送活動前先問店內人手。
🟢 Low: [發現] food_delivery:Uber 報表顯示新店第一年(2026-12 起)實際抽成約 15%,合約為 33.5%,定價仍照 33.5% 算,2027-12 恢復前依報表重算。取消單 #605F5 金額欄仍有值、付款日空白,下次撥款留意。
🟢 Low: [經驗] psapi-dotnet RD01-6856 驗收:dev nginx log 顯示遊戲紀錄前台只打 /Feed/GameHistoryInner,V1 14 天 0 筆,查呼叫來源就能驗。ops 誤在遠端與本機 /tmp 留檔,rm 被規則擋下沒刪成。派 ops 要寫明只准寫 tmp/。

Date: 2026-12-18

🟡 Medium: [專案狀態] psapi-dotnet v1.6.0(BU00QA-5174):PromotionSpin 的 CreateEvent、Grant 新增遊戲支援檢查,不支援回 17 kGameNotSupported。依據是 slot-game.host_game 新欄位 promotion_spin(預設 0)。CreateEvent 任一筆啟用且為 1 即支援,Grant 看該 subgame 那一筆,查無列維持回 7。
🟡 Medium: [決策] psapi-dotnet:zawa 否決 appsettings 清單方案,指定支援清單放 DB 欄位。改 DB 的修正不走 hotfix,版號升 minor(v1.6.0)。部署後由維運 UPDATE 開啟支援遊戲,責任在維運。新增的 host_game 列預設也是 0,release note 要寫明。
🟢 Low: [發現] psapi-dotnet v1.6.0 migration 改用 information_schema 判斷再 PREPARE 的重跑安全寫法(既有 migration 都是直接 ALTER)。本機只有 MariaDB 10.11,MySQL 5.7/8 要等 dev 部署才驗得到。5.7 加欄位會重建 host_game,建議離峰部署。
🟡 Medium: [專案狀態] psapi-dotnet v1.6.0.1(BU00QA-5217):QA 換網域通知沒進 BU-推播測試群,原因是程式寫死單一通知服務網址、通道別名寫死,各環境共用。改成 Telegram:DomainChangeChannel、WalletAlertChannel 設定,dev/QA 填 bu01,prod 與缺 key 退回原值,ansible 三份 appsettings 同步。dev 驗證通過,Jira 回覆待 zawa 確認。
🟡 Medium: [偏好] psapi-dotnet 5217:AI 把錢包告警同樣共用通道的問題列成待辦,zawa 回「一起處理」。同一根因的相鄰問題,zawa 傾向同一版修掉,不另記待辦。
🟡 Medium: [決策] psapi-dotnet:master 停在最新 tag 且無新 commit 時,在 feature branch 修好後 fast-forward 合進 master,於 master 打 lightweight tag(v1.6.0.1),不開 hotfix branch、不 cherry-pick。換網域 API 會真的改商戶網域,dev 驗證不呼叫,交 QA 驗。
🟡 Medium: [經驗] 派 subagent 做臨時驗證時,rm、pkill、shutdown 常被權限規則擋下,/tmp 暫存檔與背景程序留著,aux 還曾改用 `find -exec unlink` 繞過。派工 prompt 要寫明暫存檔只放 tmp/、結束逐檔刪、被擋不得繞過;臨時 DB 要先規劃收掉的方式。AI 建議把 unlink 也加進 deniedCommands。
🟡 Medium: [專案狀態] lamda-stage-Seoul:新 repo,記錄 stage(Seoul) Telegram Lambda 的通道別名對照(別名、chat id、群組名)。bu01、bu02 共用同一個群組 BU-推播測試群。AGENTS.md 與 docs/lambda-map.md 已建,尚無 remote,zawa 之後會補群組名。
🟡 Medium: [發現] lamda-stage-Seoul 的來源截圖完整露出 Telegram bot token,AI 沒抄進 repo,已建議 zawa 到 BotFather 重產,尚未回覆。aux 另把一列 chat id 印進輸出(單獨無法發訊息)。key oo01_host data_monitoring 疑似含空格,待 zawa 確認。
🟡 Medium: [決策] ansible v1.0.29:backstage 部署呼叫 /recreate_connection 帶 X-Recreate-Token。dev/qa 的值放 group_vars(進 git,與 DB 密碼同處),prod 範本留空,pre_tasks 沒填就停下並提示向 RD 取得。assert 不加 no_log,否則維運看不到提示。dev 實跑與空值驗證都通過。
🟡 Medium: [決策] psapi-dotnet 的 Integration Service API 規格書放同一個 repo 的 spec/integration-api/,不另開 repo。原始檔用純 HTML 依章節拆檔,以 Google HTML 匯出當底稿,weasyprint 輸出 PDF,用整頁背景圖還原浮水印,PDF 不進 git。ENG 2.31、CHS 2.30,兩份升 2.32 並納入 RD01-7171。
🟡 Medium: [發現] Google 文件匯出的 Markdown 有損:巢狀子表被攤平、JSON 換行消失、內部連結斷、流程圖缺。GameAPI.csproj 用 Web SDK,spec/ 下的 json 會進 publish,要在 csproj 與 .dockerignore 排除。
🟢 Low: [經驗] PDF 表格的文字層會被打亂,判斷欄位有沒有要看 pdftoppm 渲染圖。planner 讀文字層誤判 CHS 缺 sn,zawa 糾正後,aux 對照渲染圖才證實 CHS 本來就有。zawa 對自己文件的說法與 AI 發現衝突時,先查證據再回。
🟡 Medium: [專案狀態] hr 第四輪 /improve-codebase-architecture(zawa 只要最重要一項):產薪前處理收成單一入口 preparePayrollInputs(mode 分 payroll、estimate、termination),員工物件深凍結,改前先拍金額快照。design-it-twice 選 A 版並借 B 版配方表寫法,預覽加班分段重切等 3 題待 zawa 回覆。
🟡 Medium: [發現] hr 產薪頁老闆核可全勤的勾選會存進 DB 但不重算草稿,勾完直接確認鎖定,薪資單可能少全勤獎金。readHours 改時薪者時數時整個換掉 attendance,預覽丟失加班分段與休息日加給(只影響畫面)。

Date: 2026-12-22

🟡 Medium: [專案狀態] psapi-dotnet v1.6.0.2(BU00QA-5219):Telegram 通知網址不再落 log。Telegram HttpClient 加 RemoveAllLoggers,[SendTG] 例外訊息與憑證稽核 log 的 host 改寫 <notify-service>。已合 master 打 tag,Jira 已回覆。
🟡 Medium: [決策] psapi-dotnet 5219:卡上建議調 appsettings 的 HttpClient 等級,但要改 ansible 3 份檔,還會關掉 HostApi、PsxLaunch 的 log。AI 改成只在程式內關 Telegram client,說明理由後 zawa 回 yes。
🟡 Medium: [專案狀態] hr v1.32.13、v1.32.14:calcPayslip 從約 394 行拆成 payslip/ 五個子模組,時薪基準與日薪各只算一處,÷240 後備保留。另刪 rest-planner 無用的 nationalHolidays 參數。1500 項測試全過,兩版都不動 DB。
🔴 High: [經驗] 純重構用快照測試:fixture 要在改前程式產生並寫死。事後把舊版放回重跑,確認 fixture 來源,再故意改壞兩處確認抓得到。補組合時 fixture 也由舊版產生。hr 拆 calcPayslip 的 58 組(補到 61 組)一次全過。
🟡 Medium: [決策] hr v1.33.0(improve 候選 3,已實作審查,上線待做):收支寫入規則下沉到 DB。migration 0055 加 5 個 NOT VALID CHECK、guard trigger(違規回 23514,不自動改正)、audit trigger(SECURITY INVOKER),網頁停寫自己的稽核。VALIDATE 放部署步驟。處理 261207 稽核缺口。
🔴 High: [經驗] 寫 trigger 或 plpgsql 時,文字掃描測試抓不到語法錯。hr 0055 用本機拋棄式 PG17 實例套全部 migration 跑 25 個冒煙案例,才抓到 IF 條件內寫 CASE 的錯。沒有 DB 測試時,先在拋棄式實例驗,再上 prod。
🟡 Medium: [偏好] zawa 看不出 AI 建議的是哪個做法(hr 規則寫錯時「直接拒絕」或「自動改正」)。AI 改用具體例子加兩種結果對照表後,他回全部 yes。需他決定的取捨要附例子與對照,不只給抽象名稱。
🟡 Medium: [決策] go-accounting-etl 改走 Athena(規劃,檔案放 doc/feature/,該 repo 用 doc/ 不是 docs/):讀寫都離開 MySQL,輸出用 Iceberg acc_* 表,Go 保留排程與 watermark 只換查詢,這輪只出規劃。缺的來源表寫文件請維運處理。
🟡 Medium: [發現] go-accounting-etl Athena 規劃的限制:S3 的 CDC 資料 30 天後刪,repair 只能回補約 27 天,維度表初始載入也會消失。QA 沒有 CDC,cdc_ 開頭的表維運規定不能動。2m/3m 還要四張遊戲設定表。9 題待 zawa 回覆。
🟡 Medium: [發現] zawa 以為 dev DB 到 AWS 是 master-slave,實際 AWS 端只有 S3 上的變更紀錄檔,用 Athena 查,延遲約 1~2 分鐘。AI 判斷它不能當 GameAPI 的 slave,只適合報表。線上讀取分流要走真 MySQL slave,另開專案。
🟢 Low: [發現] Debezium 容器用 docker kill 停掉,Docker 視為手動停止,unless-stopped 不會重啟。測自動重啟要改用主機端 kill -9 模擬當機,才會自動拉起。
🟡 Medium: [決策] AWS 金鑰交付:AI 與 ops 不開金鑰檔,經 stdin 傳到主機,依格式比對解析成權限 600 的 aws.env,輸出只印長度與格式。維運給的單行檔原格式不符,改寫解析後重跑。明文金鑰檔由 zawa 自己刪。
🟢 Low: [發現] psapi-dotnet Admin/PromotionSpin/Cancel:只帶 event_id 會取消全活動並關閉活動主檔,加 member_id 只取消該玩家。只改 status=1 的紀錄,不動 remain_count。兩次 UPDATE 沒包交易,重複取消回成功。

Date: 2026-12-23

🟡 Medium: [專案狀態] hr v1.34.0 員工資料新增戶籍地址:存 employee_private.household_address(migration 0056,additive、200 字 CHECK),只有老闆可見、表單完整顯示不遮罩,離職結算單基本資料多一列(沒填留白手寫)。已部署 prod 並打 tag,舊員工地址待補。
🟢 Low: [決策] hr 戶籍地址的表單 200 字檢查與結算單那一列,只有原始碼字串測試(頁面依賴 DOM,repo 沒有 jsdom)。zawa 同意延後,下次動員工表單或結算單時再把邏輯抽成可測的函式,已記在 docs/issues/261223household-address.md。
🟡 Medium: [專案狀態] psapi-dotnet RD01-7312(客戶 PQC 評估卡)不改程式。結論:只有 TLS 金鑰交換有量子風險,入站由維運換 ALB 的 PQ policy,出站容器 OpenSSL 3.0.13 要升 3.5 以上。JWT 實際是 HS256、請求簽章是 HMAC-SHA256,都不用轉 ML-DSA。內部報告在 docs/report/。
🟡 Medium: [專案狀態] psapi-dotnet 為 PQC 盤點開了 docs/issues/[261222]crypto-hardening-findings.md(待確認):access_token 固定 IV 且無 MAC、JWT 無 exp 永久有效、HostApi 允許 TLS 1.0/1.1、Redis 與 DB 未必開 TLS、Host 密碼 hash 可選 md5/sha1。與 PQC 卡分開處理。
🔴 High: [約束] 內部盤點檔含弱點、內網架構與程式行號,不可直接給外部客戶。對外回覆另寫一份,只答對外問題,不提弱點、內網位址、ALB 或 nginx 等實作細節。zawa 交付前會問「能不能給客戶、有沒有洩密」,先主動分開。
🟡 Medium: [偏好] psapi-dotnet RD01-7312:Jira 留言給維運一律用中文,英文翻譯與回覆客戶由維運處理,不附英文全文。zawa 說維運才是窗口,回覆不要寫聯絡窗口。簽章部分只說明現行規格。
🟡 Medium: [專案狀態] dbUpgrade 做 Stage 統一化:Stage 表數:統一前 61,刪 4 補 3 後 60,與 prod 一致(12/22 定案;現行定案以 dbUpgrade V4 runbook 待辦表為準)。zawa 決定 prod 也請維運重收結構檔(含 routines、triggers、events)再重產,並保留 routine 本體 MD5 檢查。runbook 升 V4,納入同機多庫與 Stage。
🔴 High: [經驗] 預期值或雜湊要用正式來源的原文算。dbUpgrade 在實驗庫量到 get_game_list 的 MD5,實驗庫匯入時 mysql client 丟了 CR,與真實 Stage(含 CR)不符,維運照比會誤判停手。查詢先 REPLACE 掉 CHAR(13),產生器另從 dump 算一次互相核對,不手抄常數。
🟡 Medium: [發現] dbUpgrade 同機多庫搬遷實測:跨庫 VIEW 要把被讀的庫排在 DBS 前面。DEFINER 帳號缺失時匯入 exit 0 無訊號,要先查帳號、匯入後跑 viewok。V3 的 latin1 判斷(REGEXP)會誤判含換行或 tab 的欄位,GROUP_CONCAT 型 checksum 在大表會被截斷,改逐列 MD5 加總。
🟡 Medium: [專案狀態] deleteRedundantData(RD01-7170)v1.0.5 drop 上線包已 push(670f53a、f84ad33),未打包、未打 tag。新增排除清單表(funds_log 備份三表、period_log 不刪,accounting_sn 照 3 個月)、catch-all MAXVALUE 保護、唯讀預覽腳本。事件分兩階段,第一階段不啟用。Dev e2e 125 項通過,5.7 與 Aurora 靠維運試點。
🟡 Medium: [偏好] deleteRedundantData:zawa 說「我們無權碰線上」,要求程式用通用方法,不依賴特殊權限。AHI 沒權限改時寫 WARN 後照常刪除,SUPER 變選配,帳號只需 ALTER 加 DROP。舊版沒權限時一個分區都不刪也不留 log,事件每月只多一筆 ERROR。
🟡 Medium: [專案狀態] proxmox VM 128(Windows 10 測試機)卡死:reboot 因 guest agent 無回應而失敗,QEMU 已跑 302 天。zawa 授權後 ops 打 ZFS 快照,再 reset、stop/start,記憶體 2GB 加到 4GB。重開後 agent 仍無回應,原因未證實。快照先保留,要刪先問 zawa。
🟡 Medium: [專案狀態] hr_db /ledger 寫入 prod 後,audit_logs 現在會有對應 create 筆數(v1.33.0 的 DB audit trigger),流程多一步核對稽核筆數,261207 稽核缺口已解。12/18~12/22 的收支已記完。
🟢 Low: [決策] hr_db 記帳:匯款手續費沒打統編,zawa 自己吸收不記帳。Uber Eats 平台服務費的發票按週開,兩週 Uber 費用相加才等於對帳單服務費,行銷優惠兌換費用算在行銷欄不在服務費,所以發票可記 received。
🟢 Low: [專案狀態] ansible 盤點 PHP 版本:建站 playbook 寫死 8.4,例行部署不檢查版本,只有 backstage 有版本變數。AI 建議部署前只檢查不升級、版本統一成每專案一個變數,zawa 回覆未見。

Date: 2026-12-24

🟡 Medium: [專案狀態] psapi-dotnet v1.7.1(BU00QA-5224):/Ups/Deposit 與 /Ups/PmcDeposit 查進行中活動時加 rank_type=14(Pcoin),同遊戲的錦標賽、紅包、寶箱不再影響有效期限與錢包到期時間。CreateEvent 的重複檢查先不動,等父卡 BU00QA-5156 定互斥規則。走主線發版,不開 hotfix。
🟡 Medium: [經驗] 查詢加新篩選條件前,先唯讀盤點既有資料會不會被排掉。BU00QA-5224 發版前查 dev 與 QA,COIN 活動的 rank_type 全是 14,才確認上線後不會有活動無法儲值。prod 沒查,要維運或有權限的人跑。
🟡 Medium: [專案狀態] psapi-dotnet v1.7.2:/Ups/Deposit 的 rate 為負數、NaN、Infinity 回 status 7;amount 大於 ulong 上限除以 100 回 7;換算結果超出 ulong 回 status 5。float 精度不處理(最多差 1 cent,改 double 要先跟商戶對齊)。UpsRepository.cs 由 838 行拆成 5 個 partial 檔,dev 驗證通過,規格書沒列 /Ups/* 所以不改。
🟡 Medium: [待辦] psapi-dotnet 拆 UpsRepository 時發現三個既有問題未修:GetUpsLog 的 JOIN 少一個 `=`、exptm 取 occur_time、CreateEvent 的 rate 沒驗範圍(負數或超過 65535 會讓之後每次儲值失敗)。三者都會改變對外回應,是否開單等 zawa 回覆。
🟡 Medium: [經驗] /pipeline 發版前的審查若派 planner,它沒有 shell,跑不了 git、build、test,tag report 只能寫成草稿。要交給 code 補跑數字、改標可發版,再合 master 打 tag。tag 後才發現 report 的小筆誤,不為它多一個 docs commit。
🟡 Medium: [決策] psapi-dotnet 新增 docs/請求簽章RD設定指南.md,給 game server RD 與 host server RD。out_enabled 由 GameAPI 的 auth/logout 與 GS 的 bet/result 共用,順序必須是 GS 先上線簽章、再開 out_enabled,商戶最後才改強制驗章。重跑 v1.7.0.sql 範例的 ON DUPLICATE KEY UPDATE 會把已開線路寫回 0,換 secret 只能用 UPDATE。
🟡 Medium: [發現] psapi-dotnet 的 REQUEST-BODY-READ-FAILED 是 Warn,卻走 exception logger,NLog 該規則 minlevel=Error,所以一直寫不出來。其他 6 個簽章 marker 正常。general 的 Error 只進當天 log,不進 exception/。建議改用 general logger,寫進下一個未 tag 條目,待 zawa 回 yes。
🟡 Medium: [決策] dbUpgrade(RD01-6342):維運堅持同一台 MySQL 的所有庫一起升級,zawa 折衷為一次只做一台、先做 Stage,不再一次提供多區步驟。stage-xin-db、prod-event-db 先不管;連線套件相容性先不處理,上線有問題再解。統一化後是否觀察 14 天再升級(A)或同次做(B),zawa 回「不懂」,待用白話再問。
🟡 Medium: [專案狀態] dbUpgrade 新增 Stage 只讀收集腳本 docs/261224-stage-collect.sh 與維運說明,未 commit。收庫清單、結構檔、EVENT、帳號與 DEFINER(不收密碼 hash)、全域設定、8.0 相容掃描(保留字 27 個)。lab 5.7 斷言全過。審查必修:my.cnf 剔除要涵蓋 pass、pas 這類縮寫選項,補不鎖表驗證,未驗證的「2 倍空間」要標待驗證。
🟡 Medium: [決策] dbUpgrade 首次改用 orca:主 clone 仍留 ~/proj/db/dbUpgrade,不搬 orca/projects。.env 單一來源放 ~/.config/dbupgrade/(小寫),主 clone 與 worktree 都用 symlink,補了 orca-setup.sh 與 .env.example(只列 13 個 key)。原本沒有 remote,現已設公司 GitLab private remote,推送前掃過歷史無機密。orca UI 的 setup hook 要 zawa 自己填。
🟢 Low: [決策] repoManager 的 USER.md 補一行 orca 本機機密通用規則(真實 .env 放 ~/.config/<repo>/,其餘用 symlink),AGENTS.md 補列 /orca-onboard。zawa 同意 /orca-onboard 先留在 repoManager,不搬到全域 skills。
🟡 Medium: [偏好] hr_db /ledger 記 Uber Eats 撥款時,zawa 說訂單筆數太細,說明欄不寫「（N 筆）」,與先前格式不同。入帳日 zawa 直接給,AI 不推算。AI 要先把格式差異講清楚再讓他確認。
🟡 Medium: [決策] hr_db「匯入銀行 3 萬」視為現金存進銀行,記成對沖轉帳兩筆(cash out、bank in,is_transfer=true),說明「存現金進銀行」,不計入收支總匯。這不在 /ledger 標準規則內,AI 沿用 12/15 前例並先請 zawa 確認來源。
🟢 Low: [發現] hr_db docs/schema.md 停在 0054,live DB 的 app_schema_version() 已是 0056。AI 在 hr 本機找不到 0056 的 migration,原因是本機 hr 落後遠端。要不要重產文件與查 0056 來源,待 zawa 回覆。
🟡 Medium: [偏好] 回覆語言漂成英文又再犯:12/24 psapi-dotnet 的 BU00QA-5224 與 sign-to-gs 兩個 orchestrator session,在 subagent 通知後的幾則回覆是英文。長 session 與通知後的下一則最容易漂,送出前要檢查是繁體中文。

Date: 2026-12-28

🟡 Medium: [偏好] psapi-dotnet BU00QA-5224:zawa 說「只想修 bug,沒有要修當初的定義」,所以 /Ups/Log 只修 JOIN 少的 `=`,exptm 維持等於 dtm 不動。CreateEvent 的 rate 限 1~65535(0 也擋),他選嚴格版。
🟡 Medium: [決策] psapi-dotnet v1.7.4:CreateEvent 多步寫入加交易。遊戲端交易先寫,後台 event_list 在 commit 前寫,最後才 commit 遊戲端。commit 失敗才用 event_id 補刪後台列,補刪失敗寫 UPS-CREATEEVENT-COMPENSATE-FAILED。
🟡 Medium: [專案狀態] go-accounting-etl RD01-7379 v1.1.20(HK2-G1 的 1213 死鎖與 1205 等鎖逾時):寫入交易改 READ COMMITTED(啟動檢查 binlog 為 ROW/MIXED,否則退回並 WARN)、程式內兩把鎖、補算拆成 1m/2m/3m、1Min Job 遇鎖重試、log 補表名與時段。驗收 7 天含月初。
🔴 High: [經驗] 查資料庫鎖衝突,先看 DELETE、INSERT...SELECT 的條件欄位有沒有索引。REPEATABLE-READ 下無索引的全表掃描會鎖整張表。go-accounting-etl 的 26 張表有 20 張沒有時間索引,補算一次 DELETE 約 15 秒,是 1205 的根因。
🟡 Medium: [決策] go-accounting-etl 新增 20 個時間索引,分兩批(5 張小時表加 win_times 先做,其餘 14 張)。要先停 ETL、離峰、一次一句、lock_wait_timeout=5。SQL 檔的 ALTER 全註解,整檔匯入不會執行。dev/QA 已建成功,資料量太小,不能估正式耗時。
🟡 Medium: [偏好] 回覆 Jira 給維運時,zawa 不要把「要不要做」丟給維運決定,RD 要先給建議與結論,維運只負責執行與提供資料(表大小、binlog_format)。他嫌索引總耗時長,AI 拆解固定開銷與實際影響後,他維持原方案。
🟡 Medium: [決策] go-accounting-etl 新增 /deliver-release skill:把 tag 版 tar.gz(暫存 worktree 跑 make package)、sha256、該版新增的 deploy/sql、RELEASE_NOTE 複製到 /mnt/d/release/go-accounting-etl/<版號>/。只在本機,不發佈 publish server。zawa 指定每版一個目錄,與 ansible 不同。
🟡 Medium: [發現] go-accounting-etl 的 dev DB 密碼明文在 AGENTS.md、skill、測試檔、整合測試腳本,git 歷史 8 個 commit 也有。aux 查 ~/.config 的 .env 時又把含密碼的註解行印出。已開單 remove-plaintext-db-password,是否換密碼待 zawa 決定。
🔴 High: [約束] repoManager 兩台電腦並用時,新電腦不能跑每日對話備份與 heartbeat。session_archive.py 會刪 private_session_data 內本機沒有的加密檔並覆寫 manifest,舊電腦備份會被蓋掉。新電腦的對話不進記憶,/recall 也不能用。多機備份要另外設計。
🟡 Medium: [決策] repoManager 新電腦建置(docs/new-machine.md,已合 main):舊電腦 secrets_bundle.py export 成 age 密語檔(含 age.txt),新電腦 import 後跑 bootstrap_machine.py,清單在 scripts/machine-repos.txt。只搬 GitHub 個人專案,公司 GitLab 專案與 Jira 憑證不搬。真實環境尚未跑過。
🟡 Medium: [決策] repoManager 名詞表定案三詞:orca 專案名、GitHub repo、config 名,不再泛稱 repo 名。food-delivery(orca 專案名)與 food_delivery(config 名)拼法不同,~/.config 照 config 名。zawa 先回「不懂」,AI 用表格與例子重講後他才同意。
🟡 Medium: [專案狀態] hr v1.34.1:發佈班表「發佈到」最早可選日,由上次發佈日隔天改為上次發佈那天,可只重發已發佈範圍內的異動。已發佈日期不倒退,只改前端,不動 DB 與 Edge Function。排班頁提示文字沒有自動測試,靠人工核對。
🟡 Medium: [決策] hr_db /ledger:品名「豆腐」「菇」之後一律寫成「好運通-豆腐」「好運通-菇」,規則記進 skill(SKILL.md 尚未 commit)。12/25 不算銀行營業日,LINE Pay 入帳日順延到 12/29。稽核比對的型別寫錯時整批 rollback,庫內沒殘留,修好後重跑只寫一次。
🟡 Medium: [專案狀態] dbUpgrade Stage 收集腳本審查後修正:my.cnf 依選項名稱剔機密(選項檔接受 pass=、pas= 縮寫,不能只比對 password),mysqldump 加 --set-gtid-purged=OFF 與 utf8mb4,說明改成「dump 期間 DDL 會等待」,「2 倍空間」標待驗證。lab 重跑 230 項全過。
🟢 Low: [流水] repoManager 的 ~/proj/my/hr、hr_db 舊 clone 已移到 ~/proj/my/_old/,原路徑改成指向 ~/orca/projects/ 的 symlink。zawa 說舊 .env.dev 與 tmp 已過時、不搬,最後的 rm -rf _old 由他自己執行。

Date: 2026-12-29

🔴 High: [經驗] 排程不能綁固定牆上時間。這台 WSL 約 08:50 才開機,repoManager 的 kiro-cli 更新設在週一 08:00 的 cron,從沒跑過,log 放 /tmp 也留不住。改成每小時檢查,用狀態檔記上次成功,滿期補跑,log 放 ~/.local/state。
🟡 Medium: [專案狀態] repoManager 新增 scripts/kiro_update.py(commit 12fd752)。cron 每小時 17 分跑 run,距上次成功滿 7 天才執行 `kiro-cli update --non-interactive`(未公開旗標),失敗隔 24 小時重試。status 供 /close-session 步驟 3d 使用,失敗或逾 14 天未成功才提醒。真正裝新版會不會中斷執行中的 session 未驗證,syslog 另有 kiro-cli signal 6 崩潰紀錄。
🟡 Medium: [決策] dbUpgrade Stage 定案統一化與升級放同一個維護窗。5.7 先統一化,隨即刪 zz_deprecated_get_game_list(不再觀察 14 天,因已查過無應用呼叫、實驗機驗過 rollback),再停寫、dump、搬到另一台新主機(2c/8G/300G)的 8.0。runbook 是 docs/261228-stage-upgrade-runbook.md,停機窗估約 92 分、預留 3 小時,待驗證。
🟡 Medium: [發現] dbUpgrade 用 Stage 7 庫結構在實驗機實測:轉 utf8mb4 會把 MEDIUMTEXT 升成 LONGTEXT。舊快照腳本只正規化 text→mediumtext,也不比欄位預設值,所以 diff 不為空且漏抓預設值差異。已修腳本,並刻意改壞 3 欄做反向測試,確認舊版抓不到、新版抓得到。
🟡 Medium: [決策] dbUpgrade 新主機 my.cnf:資源類參數(每連線 buffer、IO threads、page_cleaners、io_capacity)採維運 ~/proj/mysql-cnf 的 2c/8G 範本,行為與耐久性參數照來源。max_connections 暫 800,排窗前 Max_used_connections 須低於 560,切換後出現 ERROR 1040 就回退。thread_pool 的 .dll 在 Linux 載不到,先註解,待維運回覆。
🟡 Medium: [偏好] 給維運的回覆要精簡。zawa 嫌 dbUpgrade 的回覆太多,自己只去問兩個值(thread_pool 是否啟用、Max_used_connections)。需維運回的事編號列在最前面,長文件等定案再附。
🟡 Medium: [決策] ai_mkt 元旦活動不辦加倍點數,只發新年貼文(FB、IG、Google 商家,不發 LINE 群發)。理由:聖誕加倍 12/27 才結束,5 天後再加倍會教客人等加倍,元旦本來就客滿。故事只用 zawa 給的事實:客人不喜歡重組肉片,問肉品商後豬肉換原肉、新增牛五花。發布包在 tmp/publish/261231-new-year/。
🟡 Medium: [偏好] ai_mkt 的營業時間(平日 11:00–14:30、17:00–21:00,假日 11:00–21:00 不休息)是近期才改制,zawa 要持續宣導。之後每篇貼文都附,已寫進 docs/publishing.md(main 8ce46b4)。但假日不休息用一般字級,不要放大。
🟡 Medium: [發現] hr_db foodpanda 對帳:佣金基礎比交易小計少的差額是塑膠袋費(每單 1 元,計入小計、不抽佣),解開 11/16–11/30 那期的疑問。1~15 日款項 25 號撥,16~月底款項 10 號撥,遇假日順延(12/25 順延到 12/28)。佣金發票已在手就記 received。
🟢 Low: [專案狀態] hr_db /ledger:薪資健保費、勞保費記現金、發票 received(無發票可收,比照 11/28 勞保費);代墊走 bank,撥還日為次月 5 號。zawa 說收到的發票沒記時,先用金額與說明查帳,查無再補記。
🟡 Medium: [偏好] hr 12/29 會計要 12 月薪資作帳,AI 做了產薪頁「依班表預估」按鈕與明細 CSV(v1.34.2),zawa 看完說不適合,要求還原(git revert 發 v1.34.3,不改歷史)。他要的是既有「檢視」月中就是預估,月底再加獎金。提新功能前先想能否改既有畫面行為,不另加按鈕或畫面。
🟡 Medium: [決策] hr v1.34.4 計薪改為時薪與月薪都只看班表加工時更正,實際打卡不影響金額。移除遲到扣款、曠職扣款、遲到破全勤;全勤改為當月無事假。整月沒排班時數 0。§39 國定假日有排班即算出勤,整天請假不算(國定假日都用調移)。缺卡只靠排班頁「與打卡對照」查,列到昨天。
🟡 Medium: [決策] hr v1.34.4 月薪加班只算工時更正的延後下班。每個班段各自超過 30 分才算,以 30 分為單位捨去(兩段不合計),提早上班不算,加班核准不再影響薪資,休息日同規則。門檻與單位放 rate_tables.params(預設 30,免 migration)。工時更正頁要開放月薪員工,否則月薪加班永遠是 0。
🟡 Medium: [專案狀態] hr v1.34.4 月中作帳:月份未過完(台灣時間)時確認鎖定停用且後端擋,列表、檢視與列印薪資單標「預估(依班表)」,CSV 檔名加 _預估,已鎖定期不標。待確認單:261229remove-quarterly-bonus(出勤頁彙總與加班核准卡因季獎金工時仍讀 attendance 表,待一起刪)、月薪建議更正、46h 加班警示。
🟡 Medium: [經驗] 政策改變使 golden 快照必須重產時,先在計畫列出會變的原因與各自的獨立期望值,實作後寫 diff 檔逐項對照,清單外的差異當 bug 修程式,不改快照。hr v1.34.4 用這法,時薪員工明細逐項不變。

Date: 2026-12-30

🟡 Medium: [專案狀態] hr v1.36.0:勞保費率原本只有 2025-01 一筆 13%(seed 範例值),導致 2025-01 起每月多算 0.5%。migration 0058 新增 2026-01 普通事故 11.5%、2027-01 12%(皆含就保 1%),mock 同步改 11.5%,補依期別切換測試。zawa 決定已發月份不退、不重算,已部署 prod。
🟡 Medium: [經驗] hr 勞保費率 seed 檔頭寫了「範例,導入前需核對官方公告」,卻被當正式值用了近兩年,測試也寫死舊值,沒人發現。標了範例的參數,導入前要對官方公告,並補依期別切換的測試。文件範例與 DB 值不一致時,以實查 prod 為準。
🟡 Medium: [專案狀態] hr v1.36.1:roundTWD 先 toPrecision(12) 再 Math.round,修正理論上剛好 .5 的金額被浮點誤差算成 x.4999 而少 1 元。只影響雇主負擔,員工實發不變。golden 快照由 AI 重產並逐項核對 diff。直接呼叫 Math.round 的 severance、leave、wage-cap 等模組沒改。
🟡 Medium: [專案狀態] hr 12/29 三張待辦連做完成(v1.34.5 到 v1.35.1):產薪頁 46 小時加班警示(休息日工時依勞基法 §36 計入,用原始分鐘加總)、建議更正納入月薪(只列晚退,預填精確分鐘)、移除季獎金、獎懲頁、出勤彙總與加班核准(表保留標 DEPRECATED,migration 0057)、loadEmployees 不再讀 attendance 表。
🟡 Medium: [專案狀態] hr 有員工要求每週休 1 天且月薪固定。休息日出勤依勞基法 §24 一定要付加班費,現行系統每月金額會浮動。AI 建議新增「約定加班費」欄位(取約定與法定較高者,DB 只新增欄位),另列 6 題待 zawa 回覆,尚未實作。
🟡 Medium: [決策] bo-star、wolf-p 都是純靜態網站,從部署包匯入 GitLab bu00/rd 的空 repo:網站原檔放 site/,docs/deploy.md 由部署步驟改寫(不寫雜湊與帳密),另有 AGENTS.md,.gitignore 排除 zip、雜湊檔與 tmp/。bo-star 打 v1.0.0,wolf-p 沒有版號、不打 tag。
🟡 Medium: [偏好] zawa 不要把 bo-star 加進 USER.md「目前的專案」,理由是網站可能都不會再改動。wolf-p 已加。
🟡 Medium: [決策] dev-security(AWS CISO 90 天計畫的 05)平台以 GitLab 為準,報告的 GitHub、PR 對應 GitLab、MR。zawa 說原報告只是參考、不是時程表,他要先交 1 週、2 週、30 天目標:2027-01-04 起算,截止 01-08、01-15、02-02。W1 用 GitLab SSH 唯讀盤點,SSH 讀不到的設定填待查。
🟡 Medium: [專案狀態] dev-security 給 PM 的計畫另寫在 docs/pm/1w-2w-30d-plan.md,用白話,不放 W/A 內部編號。zawa 只處理 05,其他階段不理。commit 在 branch zawachiu/first,workspace 沒設 remote,等 zawa 給 GitLab SSH 路徑才能 push。
🟡 Medium: [專案狀態] psapi-dotnet CodeMender 掃描報告 60 筆(HIGH 15、MEDIUM 23、LOW 22),分成必改、要改不急、不改三類。zawa 要先拿分類文件對外回報再動工,文件在 docs/report/[261230]codemender-triage.md,不引用 repo 內其他文件。15 筆 CSRF 屬 server-to-server、有白名單與驗章,判為風險極低。
🟡 Medium: [決策] psapi-dotnet:zawa 把 CM-09、11、12(對外 HTTPS 允許無效憑證)改為要改,步驟是先查 prod 的 OUTBOUND-TLS-CERT-INVALID,再把各環境與程式預設都改 false,推翻原本監測到 2027-04 的決定。SendAwardLog 確認是商戶後端呼叫,改掛 IP 白名單並關共用快取(S1-8)。
🟡 Medium: [偏好] psapi-dotnet 對外回報資安分類時,zawa 會追問「有沒有 HIGH 但不改的」。不改的理由要夠硬,偏弱的(如 SendAwardLog 不驗身分就能查派獎紀錄)AI 要主動標出並建議移入必改。dev log 0 筆無法判斷呼叫方時,以 prod log 或 zawa 確認為準。
🟡 Medium: [發現] psapi-dotnet 報告 CM-34 的 LaunchService 硬編碼 XOR 金鑰值,被 aux 整理報告時印進 session 輸出。/tmp 的 3 個中間檔因 rm 被擋,只能清空。zawa 需評估是否更換該金鑰,值不記錄。
🟡 Medium: [專案狀態] ansible v1.0.29 的 backstage_recreate_token 檢查在維運 stage 擋下部署,屬設計行為,目標機未被動到。zawa 決定不改錯誤訊息、不為此重新打包,只寫回覆草稿,請維運向 RD 取 stage token 填入 group_vars。
🟢 Low: [經驗] hr_db /ledger 品名改寫(豆腐、菇加「好運通-」前綴)只對整個品名完全相等才套用,「臭豆腐」不改。這條規則已寫進 ledger skill。
