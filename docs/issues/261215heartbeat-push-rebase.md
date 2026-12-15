# heartbeat commit 推送前先接上遠端

狀態:待確認
日期:2026-12-15
branch:`issue/heartbeat-push-rebase`

## 問題

`scripts/heartbeat_common.py` 的 `commit()` 在 `~/proj/my/repoManager` commit 後直接 `git push -q`。遠端已有本機沒有的 commit 時,push 被拒(non-fast-forward),程式只在 log 寫一行,不重試。之後每次都失敗,本機 main 與 origin/main 分岔。

- 證據:`~/.local/share/ai-session-export/logs/cron.log` 第 139–143 行(12-14)、151–155 行(12-15)。
- 起因:12-11 從 `~/orca/projects/repoManager` 推了 `849a153`,`~/proj/my/repoManager` 沒 fetch。
- 12-15 收尾時已手動 `pull --rebase` 解開(`7896e0b`)。

## 解法(草案)

- `commit()` push 前先 fetch 並把本機 commit rebase 到 origin/main 之後,再 push。
- rebase 衝突:`git rebase --abort`,寫 log 後停下,不硬推、不 force。
- 失敗訊息寫進 heartbeat 自己的 log,不只靠 stdout 進 session-export 的 cron.log。
- 附帶效果:`~/proj/my/repoManager` 每天跑 heartbeat 時會跟著更新,全域規則與 pipeline 範本不再停在舊版。

## 待確認

- OBSERVATIONS.md 兩邊都追加時會衝突,要不要自動解(兩邊都保留),還是一律停下。建議:一律停下,寫 log。
- 與 [261215single-repomanager-clone](261215single-repomanager-clone.md) 的關係:收斂成一份 clone 後,本項仍需要(遠端仍可能從別的機器或 worktree 前進)。
