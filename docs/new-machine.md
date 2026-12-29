# 新電腦(WSL)從零到可用

在另一台 Windows PC 的 WSL 上,建出和現有電腦幾乎相同的工作環境。流程:裝工具與 ssh key → clone repoManager → 舊電腦打包機密、新電腦還原 → 跑 bootstrap → 登入與 orca 設定 → 驗證。

名詞:orca 專案名、GitHub repo、config 名的定義見 `docs/glossary.md`。

| 腳本 | 做什麼 | 重跑 |
|------|--------|------|
| `scripts/secrets_bundle.py` | 舊電腦把機密打成一個 age 加密檔(export),新電腦還原(import) | import 不覆蓋既有檔 |
| `scripts/bootstrap_machine.py` | clone 缺的專案、還原 Kiro agents 與 skills、掛 steering 規則、連機密 symlink、檢查工具 | 可重跑;不刪檔、不覆蓋、不用 sudo、不改 crontab |

專案清單在 `scripts/machine-repos.txt`(單一來源,本文不重抄)。要加專案時改這個檔:一行一個專案,欄位依序是 orca 專案名、GitHub repo 的 ssh url、config 名、`~/proj/my/` 下的 symlink 名,沒有就填 `-`,欄位說明在檔頭註解。名稱只允許英數、`.`、`_`、`-`,不可以 `-` 開頭;GitHub repo 必須是 ssh url。

## 1. Windows 端與 WSL

1. 安裝 WSL 與 Ubuntu 24.04,使用者名稱用 `ubuntu`(腳本不寫死路徑,但現有文件與習慣都是 `/home/ubuntu`)。
2. 編輯 `/etc/wsl.conf`,開 systemd(cron 靠它啟動),並讓 `/mnt/c` 保留 Linux 權限:

   ```ini
   [boot]
   systemd=true

   [automount]
   options="metadata"
   ```

3. 在 Windows 執行 `wsl --shutdown`,再重新開啟 Ubuntu。確認 `systemctl is-system-running` 有回應。

## 2. 安裝工具

`bootstrap_machine.py` 會檢查下表的工具(來源:`scripts/bootstrap_report.py`)。缺必要工具算「需處理」,缺建議工具只列「建議安裝」。

| 工具 | 必要 | 安裝方式 |
|------|:--:|------|
| git、python3、crontab(套件 `cron`)、age 與 age-keygen | 是 | `sudo apt update && sudo apt install -y git age python3 python3-venv cron`。age 要 **1.1 以上**(`age --version`),舊版的密語提示可能看不到 |
| gitleaks | 是 | 從 GitHub release 下載 Linux x64 版,放到 `~/.local/bin/`(要在 PATH 內) |
| kiro-cli | 是 | 依 Kiro 官方安裝說明 |
| claude(Claude Code) | 否 | 依官方安裝說明 |
| node | 否 | 先裝 nvm,再 `nvm install 20` |
| psql、pg_dump、pg_restore | 否 | `sudo apt install -y postgresql-client`(hr、hr_db 用) |
| orca | 否 | 依 orca 官方說明安裝;bootstrap 也認 `~/.orca/cli/bin/orca` |

另外要設定 git 身分(未設定 user.email 時 bootstrap 標「需處理」):

```bash
git config --global user.name "<你的名字>"
git config --global user.email "<你的 email>"
```

## 3. ssh key 與 clone repoManager

新電腦自己產生 key,**不複製舊電腦的私鑰**。

```bash
ssh-keygen -t ed25519 -C "new-machine"
cat ~/.ssh/id_ed25519.pub        # 貼到 GitHub → Settings → SSH and GPG keys
ssh -T git@github.com            # 第一次要輸入 yes 接受 host key;看到 "Hi <帳號>!" 即成功
mkdir -p ~/orca/projects
git clone git@github.com:zawachu-cloud/repoManager.git ~/orca/projects/repoManager
```

這份 clone 是主 clone。steering 規則的 symlink 會長期指向它,不要搬動。

## 4. 舊電腦:打包機密

先確認舊電腦的 repoManager 是最新的:`cd ~/orca/projects/repoManager && git pull`。

```bash
python3 scripts/secrets_bundle.py export --out /mnt/c/Users/<帳號>/Desktop/machine-secrets.age
```

- age 會問密語。**密語要夠長**:直接按 Enter,讓 age 自動產生一組,抄下來(不要存在任何檔案或對話裡)。bundle 只靠密語保護。
- `--out` 指向的檔已存在時會拒絕(exit 1),請換檔名。可以直接寫到插在 `/mnt/d` 之類的 USB。
- 輸出只有檔名清單、略過訊息(例如某個 config 名在 `~/.config/` 下沒有目錄)與「共 N 個檔」,不含內容。
- bundle 內容:清單中 config 名對應的 `~/.config/<config 名>/` 下的 `.env*` 與 `orca-setup.sh`(備份、雜檔、子目錄、symlink 不收)、`~/proj/my/age.txt`、`~/.kiro/settings/cli.json`。`~/.config/jira`、公司專案的機密不收。
- `~/proj/my/payroll-*.dump.age` 不在 bundle 內(已是加密檔),需要時手動複製。

exit code:0 完成;1 `--out` 已存在或無法建立;2 清單錯誤或加密失敗。

## 5. 新電腦:還原機密

把 bundle 用 USB 或 `/mnt/c` 帶到新電腦。**在第一次啟動 kiro-cli 之前**做這一步(包含 `kiro-cli login`、`kiro-cli chat`):kiro-cli 會先產生預設的 `~/.kiro/settings/cli.json`,之後 import 只會標「不同,未覆蓋」。

```bash
cd ~/orca/projects/repoManager
python3 scripts/secrets_bundle.py import <bundle 路徑> --dry-run   # 先看預計動作,檔案系統不變
python3 scripts/secrets_bundle.py import <bundle 路徑>
```

兩次都會問密語。輸出每個檔一行:

| 狀態 | 意思 |
|------|------|
| `會寫入` / `寫入` | 目的地不存在,dry-run 預告 / 實際寫入 |
| `相同` | 目的地已有且內容相同,不動 |
| `不同,未覆蓋` | 目的地已有但內容不同,不動,請自己比對後處理 |

最後一行列出寫入、相同、未覆蓋的數量。exit code:0 完成;1 有未覆蓋的檔;2 bundle 不合法(含不允許的成員、重複成員)、清單錯誤或解密失敗,此時什麼都沒寫。

權限:`~/.config/<config 名>/` 為 700,`.env*` 與 `age.txt`、`cli.json` 為 600,`orca-setup.sh` 為 700。

## 6. 刪除 bundle

import 成功後,從 USB、舊電腦、新電腦都刪掉 bundle(`rm`;若用檔案總管刪,記得清資源回收筒)。密語抄寫紙也一併銷毀。

## 7. 跑 bootstrap

```bash
python3 ~/orca/projects/repoManager/scripts/bootstrap_machine.py
```

做的事,依序:clone 清單中缺的專案到 `~/orca/projects/` → 還原 `~/.kiro/agents/` 與 `~/.kiro/skills/`(來源是 `templates/.kiro/`,`code-lab.json` 不複製)→ 執行主 clone 的 `link-rules.sh` → 為每個有 config 名的專案缺 `orca-setup.sh` 時從範本補上,並讓專案根目錄的 `.env*` 成為指向 `~/.config/<config 名>/` 的 symlink → 建 `~/proj/my/<名稱>` symlink → 檢查工具。

輸出狀態:

| 狀態 | 意思 |
|------|------|
| `已 clone` `已複製` `已連結` `已建立` `已執行` | 這次做了事 |
| `已存在` `相同` | 本來就正確,沒動 |
| `建議安裝` | 缺建議工具,不影響 exit code |
| `需處理:…` | 工具不敢自己處理,最後會再集中列出 |

常見的「需處理」:

| 訊息 | 處理 |
|------|------|
| 缺少必要工具 X | 照 §2 安裝 |
| git config user.email 未設定 | 照 §2 設定 |
| clone 失敗 | 確認 §3 的 ssh key 已加到 GitHub,重跑 |
| 缺機密,先跑 secrets_bundle.py import | 回 §5 |
| 目錄已存在但不是 git clone、或 origin 不同 | 自己看過後移走或修正 origin,不會被自動改 |
| agents / skills 內容不同,未覆蓋 | 用 diff 比較 `~/.kiro/` 與 `templates/.kiro/` 後決定 |
| `~/proj/my/<名稱>` 已存在但不是指向正確位置的 symlink | 自己處理 |

exit code:0 沒有需處理;1 有需處理(處理完重跑,直到 0);2 清單錯誤。最後的「剩餘手動步驟」是 §8 到 §11 的提醒,並印出每個專案實際的 orca hook 指令。

## 8. 登入

```bash
kiro-cli login
claude          # 依畫面登入
```

登入憑證不在 bundle 內,新電腦要自己登入。

## 9. orca

1. 安裝 orca,把 `~/orca/projects/` 下的專案加進去。
2. 在 orca UI 為每個有 config 名的專案設 setup hook。指令與原因見 `docs/repo-standard.md` §6;bootstrap 結尾會印出各專案的完整指令。

## 10. crontab

只裝 kiro-cli 自動更新這一行(`crontab -e`,已有其他內容就追加):

```
17 * * * * /usr/bin/python3 ~/orca/projects/repoManager/scripts/kiro_update.py run
```

每小時跑一次,因為機器沒開的時段 cron 不會補跑。腳本自己判斷距上次成功滿 7 天才執行 `kiro-cli update --non-interactive`,所以開機後最多一小時就會補上。

狀態與 log 在 `~/.local/state/kiro-update/`(`state.json`、`update.log`),重開機不會消失。查看狀態:

```bash
python3 ~/orca/projects/repoManager/scripts/kiro_update.py status
```

輸出 `OK:` 或 `WARN:`(更新失敗、超過 14 天沒成功、從未成功)。`/close-session` 收工時也會印這一行。

**不要**裝 `session-export.sh`(12:30)與 `heartbeat.py reflect`(週三)。原因見下節。確認 cron 有跑:`systemctl is-active cron`。

## 11. ai_session_export venv

`/close-session` 的 `session-export.sh --current` 需要它(只匯出當下 session 到本機,不備份):

```bash
cd ~/proj/my/ai_session_export && python3 -m venv .venv && .venv/bin/pip install -e .
```

## 12. 驗證

| 檢查 | 預期 |
|------|------|
| `ls -la ~/.kiro/steering` | `SOUL.md`、`USER.md`、`COMMUNICATION.md` 是 symlink,指向 `~/orca/projects/repoManager/rules/` |
| `ls -la ~/orca/projects/hr/.env*`(其他有 config 名的專案同理) | symlink,指向 `~/.config/<config 名>/` |
| 在該專案 `git status` | 乾淨,`.env*` 不出現 |
| `ls -l ~/proj/my/` | 清單中有 symlink 名的專案都在 |
| 重跑 `bootstrap_machine.py` | exit 0,沒有 `已 clone` `已複製` `已連結` `已建立` |
| 新開 kiro session,問「我是誰」 | 讀得到 `USER.md` 的內容 |
| 用 hr_db 記帳前 | 確認 `~/proj/my/age.txt` 存在(`scripts/backup-prod.sh` 用它驗證備份) |

## 兩台並行使用的限制

| 項目 | 狀況 |
|------|------|
| 對話備份 cron | 只有舊電腦跑 `session-export.sh`(12:30)與 `heartbeat.py reflect`(週三)。`session_archive.py backup` 會刪掉 private_session_data 中本機沒有的 blob 並覆寫 manifest,兩台都跑會互刪對方的備份 |
| 新電腦的對話 | 只留在本機,不進備份,observer 與 reflector 看不到,不會進記憶。`/close-session` 的 `--current` 只匯出到本機 |
| `/recall` | 新電腦沒裝 Ollama 與 semantic-search-skill,不能用 |
| 機密 | 只搬一次。之後改機密要兩台各改一次;重新 import 不會覆蓋,只會標「不同,未覆蓋」 |
| 不搬的東西 | 公司 GitLab 專案(ansible、psapi-dotnet 等)、`~/.config/jira`、只在本機沒有 origin 的 repo、舊 ssh 私鑰、`~/.kiro/sessions`、`~/.claude`、`~/.orca` |

## 搬家時額外步驟(舊電腦不再用)

並行使用時不需要這一節。確定舊電腦停用時,在新電腦補做,並把舊電腦的 cron 停掉:

1. 舊電腦停用前,先跑一次 `scripts/session-export.sh`,確認最後的對話已備份(`~/.kiro/sessions/` 不會跟著走)。
2. 還原對話存檔與備份工具:

   ```bash
   mkdir -p ~/proj/my
   # ~/proj/my/ai_session_export、private_session_data 已由 bootstrap 建好 symlink
   # ~/proj/my/age.txt 已由 secrets bundle 還原(確認權限 600)
   cd ~/proj/my/ai_session_export && python3 -m venv .venv && .venv/bin/pip install -e .
   python3 ~/orca/projects/repoManager/scripts/session_archive.py restore
   ```

3. 重裝 crontab:`30 12 * * *`(session-export.sh)與 `0 13 * * 3`(heartbeat.py reflect),格式與路徑參考舊電腦的 `crontab -l`。細節見 `docs/context-system.md` §4a、§4c。
4. 要用 `/recall` 時裝語意搜尋:裝 Ollama(下載官方 `ollama-linux-amd64.tar.zst` 解壓到 `~/.local/opt/ollama`,複製 `~/.config/systemd/user/ollama.service`,`loginctl enable-linger`)→ `ollama pull qwen3-embedding:4b` → clone semantic-search-skill 到 `~/proj/my/semantic-search-skill` 並建 venv → `scripts/semantic_search.py index`(約 25 分鐘)。設計見 `docs/context-system.md` §4b。
