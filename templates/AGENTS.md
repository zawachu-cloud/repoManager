# AGENTS.md

本檔提供給 AI 代理(以及新成員)理解本專案的規範與慣例。開工前先讀本檔與 `docs/` 內的文件。

## 專案總覽

**<專案名稱>** — <一句話描述這個 repo 要做什麼>。

核心目標:
- <目標 1>
- <目標 2>

> 完整需求、設計與決策見 `docs/`;**第 1 份工作**見根目錄 `firstTask.md`。有用語定案時見 `docs/glossary.md`。

## 技術棧

| 層 | 技術 | 說明 |
|----|------|------|
| <層> | <技術> | <說明> |

## 目錄結構

```
<repo>/
├── AGENTS.md          # 本檔:精簡規範,指向 docs/
├── README.md          # 入口說明(選配)
├── docs/               # 完整資訊:feature / issue / 待辦 / 設計 / 決策
├── firstTask.md       # 第 1 份工作(暫存,完成後可刪或歸檔到 docs/)
├── .env               # 機密(不進版控)
├── .env.example       # 環境變數範本(無真值)
├── tmp/               # 暫存 / 草稿 / 實驗(不進版控)
└── .gitignore
```

## 慣例

- **語言**:文件與 UI 文案用繁體中文;程式碼識別符用英文。
- **機密**:真實金鑰只放 `.env`(已 gitignore);版控只放 `.env.example`。
- **暫存**:草稿/實驗放 `tmp/`,不進版控。
- **文件分層**:AGENTS.md 只放摘要,細節放 `docs/`,避免兩處重複。
- **提交**:小步提交,訊息用祈使句;改功能後同步更新 `docs/`。

## 給 AI 代理的工作準則

- 動工前先讀 `docs/` 對應文件;修改功能後同步更新相關文件。
- 破壞性/難復原動作(drop/truncate、force push、`reset --hard`、`rm -rf`)先向 zawa 確認。
- 收尾(close session)依 repoManager `docs/repo-standard.md` §3:未辦事項 → git 乾淨 → 文件與程式一致 → 清理暫存。
