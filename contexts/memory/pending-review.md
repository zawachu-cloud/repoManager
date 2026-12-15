# 待 zawa 確認的記憶變更

> 由每週三 reflector 產生,只放需要 zawa 決定的事:規則候選(會改變 AI 行為)與問題(需要 zawa 提供的事實)。重複筆記的合併由 reflector 直接做,不列在這裡。zawa 回覆後,AI 套用並打勾或刪除;沒處理的會一直留著。

## 2026-11-19 週三回顧(2026-11-19 zawa 核准,全部已套用)
- [x] **規則候選** → `rules/USER.md` §工作偏好(已確認):DB schema 變更一律 additive(add column/table if not exists),不對線上欄位或資料做 drop、破壞性 alter 或覆蓋;被取代的欄位保留並標 DEPRECATED。
  - 理由:三個 repo 的 AGENTS.md 各自重複寫同一條,新 repo 也會需要。放全域後,每個 repo 的 AGENTS.md 可改為指向這一條。(依據:hr、hr_db、stocktake 的 AGENTS.md;20261117_盤點的資料…3年(pg_cron 清理前先確認))
- [x] **規則候選** → `rules/USER.md` §工作偏好(已確認):程式碼檔案軟上限約 300 行,達 400 行時主動提拆分建議,硬上限 500 行(barrel、自動產生檔、測試除外)。主因是省 token。新功能優先放新模組,不往大檔追加。
  - 理由:hr 與 stocktake 的 AGENTS.md 都有同一套行數規則。放全域後,新 repo 不必再複製。(依據:hr、stocktake 的 AGENTS.md;20261113_目前工讀早退可以更正工時…(hr 內拆模組慣例))
- [x] **規則候選** → `rules/SOUL.md` §自主執行:動手前先用一句話複述範圍與效果。涉及改資料或不可逆動作時,同句說明將改什麼、影響哪些列,等 zawa 確認。
  - 理由:zawa 會在 AI 動手前再確認一次需求理解。hr_db、stocktake 的 AGENTS.md 也要求刪除或修改 prod 前先說明並確認。目前 SOUL 只寫了停下來的三種情況,沒寫這個做法。(依據:OBSERVATIONS 2026-11-19 [偏好];20261117_盤點的資料…3年(先確認基準與是否套 prod);hr_db AGENTS.md)
- [x] **規則候選** → `rules/USER.md` §基本:語言:包含工具呼叫之間的過程敘述,一律用繁體中文;不要用日文或英文敘述。
  - 理由:現有規則只寫「回覆」。hr repo 的多個 session 出現英文過程敘述,有一個 session 的回覆用了日文,zawa 需要自己翻譯。(依據:20261113_銀行_推估現值(日文回覆);20261111_每日帳目_要做調整、20261113_目前工讀早退可以更正工時(英文過程敘述))
- [x] **記憶整理**:2026-11-19「🟡 [待辦→2026-11-19 完成] ai_session_export 不支援 Kiro CLI」已完成,可併入「🟡 [完成] 第 2 階段:Kiro adapter + 遮罩…」,刪掉待辦那則。
- [x] **記憶整理**:2026-11-18「🔴 對話存檔要送雲端 embedding 前必須先排除機密專案…」已被 2026-11-19「🔴 全部在本地,不送雲端」取代。建議刪除,或改成一行「已被 11-19 取代」。遮罩規則調校(gitleaks)那則 🔴 仍有效,留著。
- [x] **記憶整理**:2026-11-19「🟡 [發現] session_created_reason 不可靠」與「🟡 [決策] 子 session 改用 parent_session_id」講同一件事,可合併成一則。
- [x] **記憶整理**:2026-11-19「🟡 [完成] 第 3 階段 Ollama + qwen3-embedding」與「🟡 [決策] embedding 模型選 qwen3-embedding:4b」可合併。同一天有兩個 Date 段落,也可合成一段。
- [x] **記憶整理**:2026-11-19 的 psapi-dotnet 三則(v1.4.22 發版、GameHistoryInner 白名單發現、docker 閘道偽造 X-Forwarded-For 待決)可合併成一則專案狀態,保留「待決」那句。另外「🟢 驗證 steering 規則」屬流水帳。

## 2026-11-25 週三回顧(2026-11-26,zawa 核准第 2~6 項並已套用;第 1 項 2026-12-15 zawa 決定刪除)
- [x] **記憶整理**:2026-11-19 的 🔴 orchestrator 改成 opus 兼任規劃、🟡 zawa 想直接跟 orchestrator 討論、🟡 看 log 與討論不派 subagent 合理,三則講同一個設計,可合併成一則 🔴 [決策] orchestrator 分工。
- [x] **記憶整理**:2026-11-19 的 🔴 shell deny 規則只比對字串、🟡 Kiro 3.x 把 deniedCommands 轉成 glob 丟掉邊界、🟡 被擋時不改寫繞過,都屬於 shell 權限規則,建議合併成一則 🔴,細節指向 docs/repo-standard.md §5b。
- [x] **記憶整理**:2026-11-19 的 🟡 第 2、3、4 階段 [完成] 已是完成紀錄,細節在 docs/context-system.md。建議壓成一則「context 系統 1 到 4 階段已完成」,只留 repo 與文件指向。
- [x] **記憶整理**:2026-11-19 的 🟡 USER.md 專案行由 /close-session 與週三 reflector 更新,和 2026-11-23 的 🟡 空欄位已刪除是同一份檔的演進,可合併成一則。
- [x] **記憶整理**:2026-11-24 的 🟡 zawa 改用 orca 與兩則 🟢 killifish、手動建 git 目錄(Claude Code 未登入、結構怪怪的)屬同一件事。待確認結果後合併成一則 🟡,並更新 psapi-dotnet v1.4.22 那則的工作路徑。

## 2026-12-02 週三回顧(2026-12-03 zawa 回覆;第 1、3、4 項已處理,第 2 項已套用)
- [x] **規則候選(改放 repo)** → 原提 `rules/USER.md`,zawa 決定只寫在 devDB:已寫進 `~/proj/devDB/.kiro/skills/add-user.md`「不用停下來問的事」。
  - 理由:加帳號時 AI 重複先問拼法、或對權限大小停下來,zawa 兩次都回「不用糾正」「這是 dev 庫不用那麼小心」。(依據:20261126_Add_User_bruce_chen_iplaystar_net.md、20261202_Add_User_rice_chaing_With_Casey_tseng_Reference.md)
- [x] **規則候選** → `rules/SOUL.md` §邊界:派 subagent 查 DB 或 log 時,prompt 要寫明:不得讀 .env 後印出連線字串或 token、不留含 token 的中間檔、用完刪除。
  - 理由:兩次都是助手查資料時把機密帶進輸出或暫存,事後才補救。(依據:2026-11-30 RD01-7171、2026-12-02 nginx log 統計)
- [x] **問題**:line、modelRouting 還在用嗎?→ zawa:都沒在用,已從 USER.md 刪除。
- [x] **問題**:hr「班段」「跨段打卡」名詞 → zawa:屬於 hr repo 的知識,不放 USER.md;由 hr 的名詞表管理(「跨段打卡」已刪)。
- 11-25 延後的「維運轉貼問題流程」:2026-12-15 zawa 決定刪除,不再提。

## 2026-12-09 週三回顧
- [x] **規則候選(2026-12-15 依 zawa「不太具體」改寫,2026-12-15 zawa 核准,已套用)** → `rules/SOUL.md` §邊界,加一行:
  > - 查設定檔(`.env`、`appsettings*.json` 等)只看 key 名稱或有沒有設定,不印值:用 `cut -d= -f1`、`[ -n "$X" ] && echo set`;不用 `cat`、`grep` 整行再事後遮蔽。自己查與派 subagent 都適用。值已外露時,列出外露的 key 名稱(不寫值),提醒 zawa 更換。
  - 原版:找連線設定或憑證位置時,只用只輸出 key 名稱的指令(例如 `cut -d= -f1`),不要先印出內容再事後遮蔽。密碼若已外露,提醒 zawa 考慮更換。
  - 影響:AI 查資料庫連線設定時,從一開始就只列欄位名稱,不會再發生密碼先印在對話裡、遮蔽指令又沒生效的情況。
  - 理由:現有規則只管派出去的助手要在指示裡寫明不得印出機密。主 AI 自己找設定時仍靠事後遮蔽,遮蔽指令失效,密碼就進了存檔。同類外洩在三個不同專案各發生一次。(依據:2026-11-30(psapi-dotnet RD01-7171 aux 印出連線字串)、2026-12-04(aux 掃描印出明文密碼)、2026-12-09(20261208_存取本地專案的_Dev_QA_資料庫連線.md 遮蔽沒生效))
