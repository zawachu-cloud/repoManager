# kiro-cli 自動更新改為會補跑、有狀態、收工提醒

狀態:已完成
日期:2026-12-29
由 /pipeline 計畫存檔

使用方式與排程見 `docs/new-machine.md` §10。

## 問題

crontab 設每週一 08:00 跑 `kiro-cli update --non-interactive`,但那時 WSL 通常沒開機,cron 不補跑,所以從未執行(`/tmp/kiro_update.log` 不存在)。結果也沒有通知,zawa 每次都要自己來 repoManager 確認。log 放 `/tmp`,重開機可能消失。排程只寫在文件,repo 沒有對應程式與測試。

## 解法

- 新增 `scripts/kiro_update.py`,cron 每小時叫一次。距上次成功更新滿 7 天才真的跑 `kiro-cli update`,所以錯過時段會在下次開機後補上。
- 狀態與 log 存在 `~/.local/state/kiro-update/`(重開機不消失)。
- `kiro_update.py status` 印一行結論;`/close-session` 收工時呼叫,失敗或超過 14 天沒成功就提醒 zawa,正常時不打擾。
- 文件與 bootstrap 提示改成新的 crontab 行。

## 實作決定

- 語言用 Python 3 標準函式庫(repo 測試是 unittest,不新增依賴)。
- 介面:`kiro_update.py run` / `kiro_update.py status`。判斷邏輯拆成純函式(輸入:狀態、現在時間;輸出:要不要跑 / status 文字),方便測。
- 狀態檔:JSON,欄位 `last_attempt`、`last_success`、`last_result`(`ok`/`fail`)、`last_error`、`version_before`、`version_after`。時間用 ISO 8601 含時區。
- 狀態目錄預設 `~/.local/state/kiro-update/`,可用環境變數 `KIRO_UPDATE_STATE_DIR` 覆寫(測試用)。kiro-cli 路徑可用 `KIRO_CLI` 覆寫(測試用假的 kiro-cli 腳本)。
- update 指令:`kiro-cli update --non-interactive`(`--non-interactive` 不在 `--help` 內;收尾前以 `kiro-cli update --non-interactive --check` 確認 kiro-cli 3.14.0 接受此旗標,exit 0)。逾時 15 分鐘。版本用 `kiro-cli --version`。
- 鎖:`fcntl.flock` 鎖狀態目錄下的 lock 檔,非阻塞。
- 門檻常數:更新間隔 7 天、失敗重試間隔 24 小時、status 警告門檻 14 天。
- cron 行(放主 clone 路徑,cron 讀主 clone):
  `17 * * * * /usr/bin/python3 /home/ubuntu/orca/projects/repoManager/scripts/kiro_update.py run`
  輸出由腳本自己寫進 `update.log`,cron 行不需要重導向。
- /close-session:在步驟 3c 後加「步驟 3d」,執行 `python3 ~/orca/projects/repoManager/scripts/kiro_update.py status`,輸出是 `WARN:` 時列進收尾報告提醒 zawa;OK 不報。
- 實作後的偏離(以程式為準):
  - 新增環境變數 `KIRO_UPDATE_TIMEOUT`(秒,預設 900)。只供測試縮短逾時,正式環境不設。
  - bootstrap 印出的 cron 行用 `~/orca/projects/repoManager/scripts/kiro_update.py run`(計畫寫的是 `/home/ubuntu/...` 絕對路徑)。cron 行與 `bootstrap_report.py` 一致。
  - 錯誤處理:`run` 與 `status` 遇到已處理的失敗(更新失敗、找不到 kiro-cli、逾時)都 exit 0。未預期的例外 `run` exit 1,並把 traceback 寫進 `update.log`;`status` 例外時印一行 `WARN:` 並 exit 0。

## 不做的範圍

- 不做桌面 / Telegram 通知。
- 不改 session-export、heartbeat 排程。
- 不處理 kiro-cli 的 signal 6 崩潰(只在報告提醒)。
- crontab 安裝不在 code stage 做;合進 main 並讓主 clone 跟上後,由 orchestrator 另派處理。

