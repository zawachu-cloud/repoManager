---
name: close-session
description: 收尾檢查一個工作 session。依序做四件事:(1) 檢查本 session 未辦事項,(2) 檢查 git 狀態是否乾淨,(3) 檢查本 session 動作與文件是否一致,(4) 清理不必要的 tmp/ 暫存檔。當 zawa 說「close session / 收工 / 結束這個 session」時使用。
---

# 收尾檢查(close session)

額外指示(可選,如指定對哪個目錄收尾):$ARGUMENTS

> 規範來源:repoManager `docs/repo-standard.md` §3。預設對「目前所在的 repo」收尾。
> 目的:先結清手邊工作,再確保 git 乾淨、文件與動作一致,讓下次接手不踩坑。

## 步驟 1:檢查未辦事項(先做,沒清完不往下)

盤點本 session:
- 待完成的修改、尚未跑或沒過的測試、未回覆 zawa 的問題、留著的 TODO / 暫緩項。
- `firstTask.md`(若存在)的「完成定義」是否都打勾?未完成就列出來。

**有未辦事項 → 先列出並處理,或向 zawa 確認要不要留到下次**;確認前不進入步驟 2。

## 步驟 2:檢查 git 狀態是否乾淨

```bash
git status
git status --short
git ls-files --error-unmatch .env 2>/dev/null && echo "⚠️ .env 被追蹤了!" || echo "OK: .env 未被追蹤"
```
- 有未預期的未追蹤/未提交變更 → 列出並整理。
- **確認機密沒被 add**:`.env`、`.env.*`(除 `.env.example`)、`tmp/` 內容都不該出現在 `git ls-files`。

## 步驟 3:檢查本 session 動作與文件是否一致

- 這次改了什麼(程式/設定/流程),就對照 `AGENTS.md`、`docs/`、`firstTask.md` 是否同步更新。
- 本 session 有 zawa 定案的用語(歧義或改名),確認已寫進 `docs/glossary.md`(沒有該檔就從範本建)。
- 文件描述與現狀不符 → 補正或明確回報落差。
- 文件結構若明顯可更省 token(重複、該下放到 `docs/`),**提建議讓 zawa 決定,不擅自大改**。

## 步驟 3b:更新 USER.md 的「目前的專案」(只動當下 repo 那一行)

檔案:`~/orca/projects/repoManager/rules/USER.md`(全域規則,`~/.kiro/steering/USER.md` 是它的 symlink)。

動手前先執行 `~/orca/projects/repoManager/scripts/self-update.sh`,讓主 clone 跟上 origin,避免 push 被拒(失敗或略過只回報)。

- 依本 session 做的事與該 repo 的 `AGENTS.md`,判斷當下 repo 那一行是否缺、是 `<待補>`、或用途已改變。需要才改,**一行為限**,不動其他 repo 的行與其他段落。
- 新 repo 不在清單 → 加一行。
- 只寫用途與方向,不寫憑證與資料內容(姓名、身分證、薪資數字、帳號)。
- 有改就在 repoManager 另外 commit / push(訊息如 `USER.md: update <repo> project line`)。當下 repo 就是 repoManager 時,併入步驟 5 一起提交。

## 步驟 3c:提醒待確認的記憶變更

`~/orca/projects/repoManager/contexts/memory/pending-review.md` 有未打勾(`- [ ]`)的項目時,在收尾報告最後列出數量並提醒 zawa。zawa 說要套用哪幾項才改 `rules/`,AI 不自己套用。

## 步驟 3d:kiro-cli 自動更新狀態

```bash
python3 ~/orca/projects/repoManager/scripts/kiro_update.py status
```
- 輸出以 `OK:` 開頭 → 不報。
- 輸出以 `WARN:` 開頭 → 收尾報告最後一句之前,另起一行提醒 zawa,原文照抄 WARN 行。
- 腳本不存在或執行失敗 → 只回報,不擋收尾。
- 細節與排程見 `docs/new-machine.md` §10。

## 步驟 4:清理暫存

依 `docs/repo-standard.md` §3 第 4 步:刪本 session 由 AI 建立且工作已完成的 `tmp/` 檔,其餘先問 zawa。只刪 `tmp/` 內的檔,逐檔刪,不用 `rm -rf`。回報刪了哪些、留了哪些。

## 步驟 5:直接 commit / push(AI 決定,不用問)

確認機密未外洩後,**直接** `git add -A && git commit && git push`(zawa 已授權,不用再問);commit 訊息用祈使句描述本次變更。
**破壞性動作**(force push、`reset --hard`、drop/truncate)仍須先向 zawa 確認。
若該 repo 自己的 `AGENTS.md` 另有部署/push 規範(如先 DB 後前端),以該 repo 規範為準。

## 步驟 5b:repoManager 推上 main 後讓全域規則跟上

本 repo 是 repoManager(含其 orca worktree)且本次有推上 main 時,執行 `~/orca/projects/repoManager/scripts/self-update.sh`,把主 clone 快轉到最新(全域規則與 cron 都讀主 clone)。腳本失敗或略過只回報,不擋收尾。

## 步驟 6:匯出本 session 對話(最後做,才包含上面的收尾內容)

```bash
~/orca/projects/repoManager/scripts/session-export.sh --current
```
- 只匯出 `$KIRO_SESSION_ID` 這一個 session 到 `~/.local/share/ai-session-export/kiro/`(已遮罩金鑰),不掃其他 session、不備份。加密備份由每天 12:30 的 cron 做。
- 失敗(例如 `KIRO_SESSION_ID` 未設定、venv 不存在)只回報,不擋收尾;cron 會補上。
- 設計見 repoManager `docs/context-system.md` §2a。

## 輸出

給一份收尾報告:
1. 未辦事項:無 / 已處理 / 待 zawa 決定(列清單)。
2. git 狀態:乾淨 / 有變更(列清單)+ 機密未外洩確認。
3. 文件一致性:一致 / 已補正 / 建議事項;USER.md 專案行:未變 / 已更新(寫出新內容)。
4. 暫存清理:已刪的檔、留給 zawa 決定的檔。
5. commit / push:已提交的 commit 訊息與是否已 push。
6. 對話匯出:已匯出(檔名)/ 失敗(原因,cron 會補)。
最後一句明確說:**已收尾完成** 或 **還有 N 項待處理**。
