# heartbeat commit 推送前先接上遠端

狀態:已完成
日期:2026-12-15
branch:`issue/heartbeat-push-rebase`
由 /pipeline 計畫存檔

## 問題

`scripts/heartbeat_common.py` 的 `commit()` 在 `~/proj/my/repoManager` commit 後直接 `git push -q`。遠端已有本機沒有的 commit 時,push 被拒(non-fast-forward),程式只在 log 寫一行,不重試。之後每次都失敗,本機 main 與 origin/main 分岔。

- 證據:`~/.local/share/ai-session-export/logs/cron.log` 第 139–143 行(12-14)、151–155 行(12-15)。
- 起因:12-11 從 `~/orca/projects/repoManager` 推了 `849a153`,`~/proj/my/repoManager` 沒 fetch。
- 12-15 收尾時已手動 `pull --rebase` 解開(`7896e0b`)。

## 解法

heartbeat commit 後,先 fetch 並把本機 commit rebase 到上游 branch 之後,再 push。OBSERVATIONS.md 兩邊都追加時由 git 的 union 合併自動保留兩邊;其他檔衝突就 abort、寫 log、不 push。所有 heartbeat 訊息另外寫進 heartbeat 自己的 log 檔。

## 實作決定

- 新模組 `scripts/heartbeat_git.py`,只放 git 同步邏輯,不 import `heartbeat_common`(避免 redact 依賴,好測)。
  - 介面:`sync_and_push(repo: Path, log: Callable[[str], None]) -> bool`。push 成功回 True,其餘回 False,不丟例外。
  - 流程:repo 已在 rebase 中則略過 → 已追蹤檔有未 commit 變更則略過(`status --porcelain --untracked-files=no`)→ 沒有上游則略過(`rev-parse --abbrev-ref @{u}`)→ `fetch` → `rebase` 到上游。rebase 失敗時先記下衝突檔(`diff --name-only --diff-filter=U`),再 `rebase --abort`,abort 失敗則 log「需手動處理」。最後 push 到上游的 remote 與 branch(明確指定)。
  - 不用 `--autostash`、不 force、不重試。
  - 一律走 fetch + rebase,不是只在 push 失敗時才做。這樣 `~/proj/my/repoManager` 每天跟著更新,全域規則與 pipeline 範本不再停在舊版。
  - fetch/push 有逾時,ssh 用 BatchMode,不會卡在密碼提示。
- `commit()` 簽名不變。commit 後呼叫 `sync_and_push(REPO, log)`;沒有東西可 commit 時維持現狀直接 return。
- `heartbeat_common.log()`:新增 `LOG_FILE = ~/.local/share/ai-heartbeat/heartbeat.log`。每則訊息照舊 print,另追加一行到 LOG_FILE(寫入前經 redact,必要時建目錄)。`OSError` 吞掉,寫檔失敗不中斷程式。不做輪替。
- 根目錄新增 `.gitattributes`:`contexts/memory/OBSERVATIONS.md merge=union`,只對這個檔。已知取捨見 `docs/context-system.md` §4c。
- zawa 已確認:OBSERVATIONS.md 用 union;其他檔衝突 abort 後停下;工作目錄有已追蹤檔變更時略過。
- 合進 main 後,對 `~/proj/my/repoManager` 跑 `git pull --ff-only`(由 orchestrator 做,不在 code stage)。

## 不做的範圍

- 不收斂兩份 clone(另一張 issue `261215single-repomanager-clone`)。
- 不做通知(Telegram / email 等),只寫 log。
- 不處理「沒有新 commit 但有未推 commit」時的補推(維持現狀:下次有 commit 時一起推)。
- 不做 log 輪替。
- 不改 session-export.sh / cron 設定。

## 與 single-repomanager-clone 的關係

收斂成一份 clone 後,本項仍需要(遠端仍可能從別的機器或 worktree 前進)。
