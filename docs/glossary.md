# 名詞表

repoManager 的業務名詞。程式命名、測試名稱、計畫與文件一律用這裡的詞。

> 規則(給 AI):
> - 只記 zawa 定案過的用語:同一個詞有兩種意思、或兩個詞指同一件事,zawa 決定之後才寫。
> - 一般新詞不收;AI 不自行推定義寫入。
> - 定義寫「它是什麼」,一到兩句,用 zawa 定案的說法。
> - 對話或程式用語跟本表不一致時:問 zawa 哪個對,定案後更新本表並記進「曾經混用」。

## 名詞

| 詞 | 程式名稱 | 定義 | 避免用 |
|----|---------|------|--------|
| pipeline | `/pipeline` skill | orchestrator 依序派 planner、code、review、doc 完成一項任務的自動化流程。 | |
| orchestrator | `orchestrator` agent | 總架構師角色。負責釐清需求、拆子項目、跟 zawa 確認並整合各階段結果,不自己實作。 | |
| 子項目 | `plan-<子項目>`、`tmp/plan-<子項目>.md` | 任務拆出來的一塊獨立工作,每個子項目有自己的計畫檔,做完能從頭到尾驗證。 | |
| 驗證入口(seam) | | 測試從哪裡進去驗證行為的位置,不用改該處程式就能換掉行為。 | 邊界 |
| 小功能切片 | | 計畫裡依序列出的一小步,貫穿必要的層,做完能獨立驗證。 | |
| 深模組 | | 介面小、背後做很多事的模組。 | |
| 淺模組 | | 介面跟內部一樣複雜、只是轉手的模組。 | |
| 名詞表 | `docs/glossary.md` | 選配的用語定案紀錄,只記 zawa 定案過的歧義用語;有這個檔時,程式命名與文件用詞以它為準。 | 詞彙表 |
| orca 專案名 | `orca_project` | `~/orca/projects/` 下的目錄名,例如 `food-delivery`。 | repo 名 |
| GitHub repo | `github_repo` | GitHub 上的 repo,以 ssh url 表示,例如 `zawachu-cloud/food_delivery`。 | repo 名 |
| config 名 | `config_name` | `~/.config/` 下放本機機密的目錄名,例如 `food_delivery`。 | repo 名 |

## 關係

- 一項任務在 pipeline 裡拆成多個子項目,每個子項目有多個小功能切片。
- 每個小功能切片在驗證入口寫測試。
- 一個專案有一個 orca 專案名、一個 GitHub repo,以及零或一個 config 名。三者可以不同(food-delivery:orca 專案名 `food-delivery`,GitHub repo 與 config 名都是 `food_delivery`),所以不要用「repo 名」泛指其中任何一個。

## 曾經混用

「repo 名」曾同時指 GitHub repo、orca 專案目錄名與 `~/.config/` 子目錄名(orca-setup.sh 註解、`/orca-onboard`)。2026-12-24 zawa 定案拆成上面三個詞,不再單獨說「repo 名」。
