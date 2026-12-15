# repoManager 只留一份 clone

狀態:已完成
日期:2026-12-15
branch:`issue/single-repomanager-clone`
由 /pipeline 計畫存檔

## 問題

本機有兩份 repoManager clone:

| clone | 誰在用 |
|-------|--------|
| `~/proj/my/repoManager` | `~/.kiro/steering/` 的規則 symlink、pipeline skill 的範本路徑、cron(heartbeat、session-export) |
| `~/orca/projects/repoManager` | orca workspace(worktree)開發與 push |

在 orca 改完 push 後,`~/proj/my/repoManager` 不會自動更新。結果是全域規則與範本停在舊版,heartbeat push 也會分岔(見 [261215heartbeat-push-rebase](261215heartbeat-push-rebase.md))。只留一份 clone 後,從 worktree 推上 main 仍不會更新主 clone 的工作目錄,所以需要自我更新機制。

## 解法

收斂成 `~/orca/projects/repoManager`(下稱主 clone)一份:

- 全部路徑改指主 clone。
- 新增 `scripts/self-update.sh`,對腳本所在的 repo 做 `git pull --ff-only`。無法安全快轉就略過並印原因,永遠 exit 0。
- 每天 cron 跑的 `session-export.sh` 在全量匯出前呼叫一次。
- `/close-session` 在 repoManager 推上 main 後呼叫一次,收尾步驟 3b 動手前也先呼叫。
- 舊 clone 移走,原位置放 symlink 指向主 clone,漏改的舊路徑照樣能用。

## 實作決定

- `self-update.sh`(bash):REPO_ROOT 由腳本位置決定,第 1 個參數可覆寫目標 repo(給測試用)。訊息加前綴 `[self-update <時間>]` 印到 stdout,cron log 會收。
- 判斷順序,任一條件成立就略過:

| 順序 | 條件 | 處理 |
|------|------|------|
| 1 | rebase 或 merge 進行中 | 略過 |
| 2 | `status --porcelain --untracked-files=no` 非空(已追蹤檔有未 commit 變更) | 略過;未追蹤檔不擋 |
| 3 | branch 沒有上游 | 略過 |
| 4 | `fetch` 失敗或逾時 60 秒 | 略過;ssh 用 BatchMode 與 ConnectTimeout=10,不卡密碼提示 |
| 5 | `merge --ff-only @{u}` 失敗 | 區分兩種原因:HEAD 是上游祖先時為「未追蹤檔與上游新增檔衝突」,否則為「本機與上游分岔」;都略過 |

- 不 force、不 stash、不 rebase。
- `GIT_SSH_COMMAND` 只在未設定時給預設值,不覆蓋既有值。
- `session-export.sh` 在 flock 之後、匯出之前呼叫 `"${REPO_ROOT}/scripts/self-update.sh" || true`。`--current` 模式不呼叫。
- `PROJECTS_ROOTS` 維持兩個根,其他專案仍在 `~/proj/my`。
- `link-rules.sh` 不改。symlink 由下方全域收斂動作手動重連。
- 測試:`scripts/tests/test_self_update.py` 用 subprocess 跑腳本,建 bare origin 與 clone,覆蓋快轉、已是最新、各種略過與 exit code。抓不到真實 GitHub ssh。
- zawa 已確認:舊 clone 換成 symlink;每天自動同步加 close-session 同步;改 `private_session_data/README.md`;全域設定合進 main 後由 AI 直接改,crontab 先備份。

### 全域收斂動作(合進 main 後執行)

| 順序 | 動作 | 內容 |
|------|------|------|
| 1 | `~/.kiro/steering/` symlink | 3 個檔(SOUL、USER、COMMUNICATION)改指主 clone 的 `rules/` |
| 2 | crontab | 兩行(heartbeat、session-export)改成主 clone 路徑;動前備份到 `tmp/` |
| 3 | 舊 clone | 搬到 `~/.cache/repoManager-old-clone-261215`;原位置 `~/proj/my/repoManager` 改為 symlink 指向 `~/orca/projects/repoManager` |
| 4 | `private_session_data/README.md` | 路徑改為主 clone |

## 不做的範圍

- 不改 `PROJECTS_ROOTS`,不搬其他專案。
- 不改 `docs/issues/` 舊 issue 的歷史路徑。
- 不改 `link-rules.sh`。
- 不處理 orca 本身會不會自動 pull。
