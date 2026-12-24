# 第二台 PC(WSL)建立同樣的工作環境

狀態:已完成
日期:2026-12-24
由 /pipeline 計畫存檔

使用方式見 `docs/new-machine.md`。

## 問題

zawa 要在另一台 PC 的 WSL 上用 GitHub 個人專案(hr、hr_db 等),工作環境要和現在幾乎一樣:全域 Kiro 設定(agents、skills、steering 規則)、`~/.config/<config 名>/` 的機密、orca workspace 自動帶 `.env`。原本只有零散的「換電腦」段落,而且是「搬家」思維(假設舊電腦停用)。手動做要逐一 clone 10 個專案、逐一複製機密、手動建 symlink,容易漏,也容易把明文機密留在 USB 或 `/mnt/c`。

兩台並行時還有一個陷阱:`session_archive.py backup` 會刪掉 private_session_data 中本機沒有的 blob 並覆寫 manifest,兩台都跑備份 cron 會互刪對話備份。

## 解法

三件交付物:

1. `scripts/secrets_bundle.py`:舊電腦 `export` 把機密打包成 age 密語加密的單一檔(經 USB 或 `/mnt/c` 帶過去,不經 GitHub),新電腦 `import` 還原到原位置,不覆蓋既有檔。
2. `scripts/bootstrap_machine.py`:依版控中的專案清單 clone 缺的專案、還原 Kiro agents 與 skills、掛 steering 規則、把機密 symlink 進每個 clone、建 `~/proj/my/<名稱>` symlink、檢查工具,最後印出還要手動做的事。
3. `docs/new-machine.md`:從零到可用的完整步驟、驗證方式、兩台並行的限制。

兩支腳本都可重跑,不刪檔、不覆蓋、不用 sudo。

## 實作決定

**語言與結構**
- 用 Python。打包要在記憶體中產生 tar 再 pipe 給 age,解密時從 age 的 stdout 讀進記憶體再驗證成員名稱,明文不落地;成員驗證與內容比對(sha256)在 Python 好寫好測。測試沿用 `scripts/tests/` 的 unittest。
- 模組:`machine_repos`(清單的唯一讀取點與機密檔名規則)、`secrets_bundle.py`、`bootstrap_machine.py`,bootstrap 另拆 `bootstrap_kiro.py`、`bootstrap_links.py`、`bootstrap_report.py` 以維持單檔 300 行內。

**專案清單**(`scripts/machine-repos.txt`,單一來源)
- 一行一個專案,四欄:orca 專案名、GitHub repo(ssh url)、config 名、`~/proj/my` symlink 名;`-` 代表空。收 10 個個人專案,不含 jira 與公司專案。
- 名稱只允許 `[A-Za-z0-9._-]`、不可以 `-` 開頭、不可為 `.` 或 `..`;重複的 orca 專案名或 config 名拒絕。清單錯誤時兩支腳本都 exit 2、不做任何事。
- config 名與 orca 專案名不同時以 config 欄為準(food-delivery 的 config 名是 `food_delivery`)。
- `~/proj/my` symlink 全部建,讓舊習慣路徑可用;實際必要的是 ai_session_export、private_session_data(腳本寫死路徑)與 repoManager。
- 用語依 `docs/glossary.md`:orca 專案名、GitHub repo、config 名,不單說「repo 名」。

**bundle 格式與機密處理**
- age 加密的 tar,成員只允許三種路徑:`config/<config 名>/<檔名>`、`home/proj/my/age.txt`、`home/.kiro/settings/cli.json`。
- age.txt 與 cli.json 都放進 bundle(zawa 定案)。bundle 用密語加密,密語要夠長。cli.json 要在新電腦第一次啟動 kiro-cli 前 import,否則會標「不同,未覆蓋」。
- 寫檔用 `O_CREAT|O_EXCL` 搭配最終權限建立,不留先寬後緊的空窗;config 目錄用 `mkdir(mode=0o700)`;已存在目錄比 700 寬時只警告。
- 輸出只有檔名、狀態與數量,不印檔案內容。

**審查後修正**(對照 `tmp/review-new-machine.md`)
- 機密檔名改白名單:只收 `orca-setup.sh`、`.env`、`.env.<字母數字底線>`,名稱以 bak、old、orig、swp 開頭的不收(`.env.old`、`.env~`、`.env.swp` 都排除)。export、import、bootstrap 連結共用同一條規則;import 端也套用,擋掉含換行或控制字元的檔名。
- export 輸出檔改用 `O_EXCL` 直接建立(600),由 Python 把 age 的 stdout 寫進去;不用暫存檔與 hard link,所以可寫到 FAT/exFAT 的 USB;`--out` 已存在或是 dangling symlink 時拒絕;失敗時只刪自己建的檔。
- import 拒絕重複的 tar 成員與 hardlink 成員,整份拒絕、什麼都不寫。
- GitHub repo 欄位驗證:只接受 ssh url(`git@host:path.git` 或 `ssh://`),不接受以 `-` 開頭的值;clone 指令加 `--`,避免清單值被 git 當成選項。環境變數 `MACHINE_REPOS_ALLOW_LOCAL=1` 只供測試放行本機 bare repo 路徑,不用於正式流程。
- bootstrap 逐項處理 OSError,轉成「需處理」後繼續,不因單一專案失敗而中斷。
- decrypt 不攔截 age 的 stderr,讓密語提示與失敗原因顯示在終端;文件註明 age 要 1.1 以上。
- 輸出訊息用「GitHub repo」「config 名」,不用欄位識別符;`templates/orca-setup.sh` 註解改用 config 名。

**bootstrap**
- 順序:讀清單 → clone → 還原 agents 與 skills → link-rules → 各專案 orca-setup.sh → `~/proj/my` symlink → 工具檢查 → 印需處理與剩餘手動步驟。exit 0 無需處理、1 有需處理、2 清單錯誤。
- clone 非互動:`GIT_TERMINAL_PROMPT=0`,未設 `GIT_SSH_COMMAND` 時用 `ssh -o BatchMode=yes`。
- Kiro 範本來源是 bootstrap 所在 repo 的 `templates/.kiro/`;`code-lab.json` 不複製;比對 agent 時兩邊都去掉 `orca-` 開頭的 hook。已存在且不同的檔不覆蓋,標「需處理」。
- link-rules 一律用主 clone(`~/orca/projects/repoManager`),steering symlink 不會指向 worktree。
- `~/.config/<config 名>/` 缺 `orca-setup.sh` 時從 `templates/orca-setup.sh` 補(700)。
- 必要工具:git、age、age-keygen、python3、kiro-cli、gitleaks、crontab;建議工具:claude、node、psql、pg_dump、pg_restore、orca。缺 git `user.email` 也算需處理。
- 不改 crontab、不建 venv、不裝工具、不設 orca hook,只印出剩餘手動步驟。

**文件**
- `docs/new-machine.md` 收錄步驟、驗證、兩台並行的限制、搬家額外步驟;`context-system.md` 的換電腦段落改為指向它;`docs/glossary.md` 收錄三個定案用語。

## 不做的範圍

- 多機對話備份(session_archive 兩台互刪的問題)另案;新電腦不裝 session-export、heartbeat cron,也不跑 `session_archive.py restore`。
- 新電腦不裝 Ollama 與 semantic-search-skill,`/recall` 不可用。
- 公司 GitLab 專案(ansible、psapi-dotnet、go-accounting-etl、psbackstage_v2、dbupgrade)與其機密、`~/.config/jira` 不搬。
- 只在本機、沒有 origin 的 repo(db_add_game、debDB、lamda-stage-Seoul)與非 git 目錄(income_ana、line、modelRouting)不搬。
- 不複製舊 ssh 私鑰;不搬 `~/.ssh`、`~/.kiro/sessions`、`~/.claude`、`~/.orca`(orca 在新電腦重新安裝)。
- `~/proj/my/payroll-*.dump.age` 不進 bundle。
- 兩台之間機密的持續同步:只做一次性搬移,之後改機密要兩邊各改。
- bootstrap 不改 crontab、不建 venv、不裝工具、不設 orca hook。
- 舊電腦 `~/proj/my/hr`、`hr_db` 的過時 clone 另案處理;hr_db 的 `.env.dev` 已廢棄,不在範圍。
