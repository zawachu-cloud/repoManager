# repoManager 只留一份 clone

狀態:待確認
日期:2026-12-15
branch:`issue/single-repomanager-clone`

## 問題

本機有兩份 repoManager clone:

| clone | 誰在用 |
|-------|--------|
| `~/proj/my/repoManager` | `~/.kiro/steering/` 的規則 symlink、pipeline skill 的範本路徑、cron(heartbeat、session-export) |
| `~/orca/projects/repoManager` | orca workspace(worktree)開發與 push |

在 orca 改完 push 後,`~/proj/my/repoManager` 不會自動更新。結果是全域規則與範本停在舊版,heartbeat push 也會分岔(見 [261215heartbeat-push-rebase](261215heartbeat-push-rebase.md))。

## 解法(草案)

收斂成 `~/orca/projects/repoManager` 一份:

- `scripts/link-rules.sh` 重跑,讓 `~/.kiro/steering/` symlink 指到新路徑。
- 全域 skill、agent、文件中寫死的 `~/proj/my/repoManager` 路徑改成新路徑(改 `~/.kiro/` 後跑 `scripts/sync-kiro.sh`)。
- cron 改指新路徑。
- 確認舊 clone 沒有未推 commit 後,再決定是否移除(移除前問 zawa)。

## 待確認

- 舊路徑要不要留一個 symlink 指向新 clone,避免漏改的地方壞掉。建議:留。
- 這會動全域設定與排程,另開 session 做。
