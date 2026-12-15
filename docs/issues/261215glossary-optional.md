# 名詞表改為只記定案用語

狀態:已完成
日期:2026-12-15
由 /pipeline 計畫存檔

## 問題

名詞表目前是每個 repo 必備,/pipeline 每次結束都主動補「新詞」,AI 自己推定義並標「(待確認)」。zawa 用下來發現:很多新詞定義了反而會誤會,建立與維護的工夫大多沒用。真正有用的只有「同一個詞有兩種意思 / 兩個詞指同一件事」被 zawa 定案的紀錄(曾經混用、避免用)。

## 解法

名詞表改成**選配、只記 zawa 定案過的用語**:

- 新 repo 不預先建 `docs/glossary.md`;第一次有用語歧義且 zawa 定案時才建(從範本)。
- 一般新詞不收。AI 不自行推定義寫入,也不再用「(待確認)」。
- 讀:repo 有名詞表就讀並遵守;沒有就不建。
- 用語跟名詞表不一致、或發現同一詞兩義時,照舊問 zawa,定案後才寫入(含「曾經混用」)。
- 各 repo 現有名詞表與其中條目都保留,不刪(含實作細節詞)。

## 實作決定

### 名詞表開頭規則(repoManager `docs/glossary.md` 與 `templates/docs/glossary.md`,兩處一致)

把「規則(給 AI)」整段換成:

> 規則(給 AI):
> - 只記 zawa 定案過的用語:同一個詞有兩種意思、或兩個詞指同一件事,zawa 決定之後才寫。
> - 一般新詞不收;AI 不自行推定義寫入。
> - 定義寫「它是什麼」,一到兩句,用 zawa 定案的說法。
> - 對話或程式用語跟本表不一致時:問 zawa 哪個對,定案後更新本表並記進「曾經混用」。

標題下那句「程式命名、測試名稱、計畫與文件一律用這裡的詞」保留。repoManager `docs/glossary.md` 的「名詞表」條目定義改為:「選配的用語定案紀錄,只記 zawa 定案過的歧義用語;有這個檔時,程式命名與文件用詞以它為準。」其他條目不動。

### `docs/repo-standard.md`(單一真實來源)

- §1 必備結構表:移除 `docs/glossary.md` 那一列。在表後加一段短註:「`docs/glossary.md`(選配):只記 zawa 定案過的歧義用語,第一次需要時從 `templates/docs/glossary.md` 建立,不預先建空檔。一般新詞不收。」
- §3 第 3 步:「本 session 出現新業務名詞或改名,對照 `docs/glossary.md` 是否已更新」改為「本 session 有 zawa 定案的用語(歧義或改名),確認已寫進 `docs/glossary.md`(沒有該檔就從範本建)」。
- §4 結構檢查:拿掉 `docs/glossary.md`(缺少為 ❌)。

### `~/.kiro/skills/pipeline/SKILL.md`

- 第 1 步「先讀該 repo 的 `docs/glossary.md`...從範本建一份」改為:「repo 有 `docs/glossary.md` 就先讀;需求用語跟表不一致時列入問題。沒有這個檔不建。」
- 第 4 步審查「命名是否跟 `docs/glossary.md` 一致」改為「repo 有 `docs/glossary.md` 時,命名是否跟它一致」。
- 第 5 步「這次出現的新詞,依 `docs/glossary.md` 開頭規則補進去(...待確認)」改為:「本次有 zawa 定案的用語(歧義或改名)才寫進 `docs/glossary.md`,依該檔開頭規則;沒有該檔就從 `~/proj/my/repoManager/templates/docs/glossary.md` 建。一般新詞不補。」

### `~/.kiro/skills/pipeline/plan-template.md`

- 開頭「用語一律依該 repo 的 `docs/glossary.md`」改為「repo 有 `docs/glossary.md` 時,用語依它」。
- §9 標題改「用語歧義」,內容改為:「這次發現同一個詞有兩種意思、或兩個詞指同一件事時列出,附建議用哪個,請 zawa 定案。一般新詞不列。沒有寫「無」。」

### 其他提到名詞表的地方

用 grep(關鍵字 `glossary`、`名詞表`、`新詞`、`待確認`)找,範圍:
- 本 repo(略過 `tmp/`、`.git/`、`templates/.kiro/`(由 sync 產生)、`contexts/memory/OBSERVATIONS.md` 舊紀錄)
- `~/.kiro/skills/pipeline/`、`~/.kiro/skills/improve-codebase-architecture/`、`~/.kiro/skills/recall/`、`~/.kiro/agents/*.json`

已知要改:
- `AGENTS.md` 目錄結構那行 `glossary.md` 註解改「名詞表(選配,只記定案用語)」;「repo 標準(摘要)」必備清單拿掉 `docs/glossary.md`。
- `templates/AGENTS.md`:「業務名詞見 `docs/glossary.md`。」改「有用語定案時見 `docs/glossary.md`。」
- `.kiro/skills/create-repo/SKILL.md`:不再建 `docs/glossary.md`(description 的必備結構若有列也拿掉)。
- `.kiro/skills/check-repo/SKILL.md`:不再把缺少名詞表列為缺失。
- `.kiro/skills/close-session/SKILL.md`:對齊 §3 第 3 步新寫法。
- grep 到的其他地方,依同一原則改:「有就遵守,只記定案用語,不預建、不補新詞、不用(待確認)」。

### 收尾

- 跑 `scripts/sync-kiro.sh` 同步 `~/.kiro/` 回 `templates/.kiro/`。
- 在 `contexts/memory/OBSERVATIONS.md` 依檔內格式追加一筆:名詞表改為選配、只記 zawa 定案用語;理由:AI 推的新詞定義容易誤導,有用的只有歧義定案紀錄。
- commit、push;合進 main。

### 後續已完成的決定

1. hr、stocktake、psapi-dotnet 的名詞表開頭也換成新規則,條目不動。
2. `scripts/sync-kiro.sh` 同步 agent 時移除 name 以 `orca-` 開頭的 hook。

## 不做的範圍

- 不刪任何 repo 現有的 `docs/glossary.md`,也不刪其中條目。
- 不改 OBSERVATIONS.md 既有紀錄。
