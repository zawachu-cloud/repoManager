#!/usr/bin/env bash
# 讓 repo 跟上遠端:對目標 repo 做 git pull --ff-only。無法安全快轉就略過並印原因,永遠 exit 0。
# 目標 repo 預設是本腳本所在的 repo;第 1 個參數可覆寫(測試用)。
# 不 force、不 stash、不 rebase。設計見 docs/context-system.md。
set -uo pipefail

REPO="${1:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"

log() { echo "[self-update $(date '+%F %T')] $*"; }
skip() { log "略過:$*"; exit 0; }
g() { git -C "${REPO}" "$@"; }

git_dir="$(g rev-parse --absolute-git-dir 2>/dev/null)" || skip "${REPO} 不是 git repo"

if [[ -d "${git_dir}/rebase-merge" || -d "${git_dir}/rebase-apply" ]]; then
  skip "正在 rebase 中"
fi
if [[ -f "${git_dir}/MERGE_HEAD" ]]; then
  skip "正在 merge 中"
fi
if [[ -n "$(g status --porcelain --untracked-files=no)" ]]; then
  skip "有已追蹤檔未 commit 的變更"
fi
if ! g rev-parse --abbrev-ref '@{u}' >/dev/null 2>&1; then
  skip "目前 branch 沒有上游"
fi

# 不卡在密碼提示;逾時 60 秒
if ! GIT_TERMINAL_PROMPT=0 GIT_SSH_COMMAND="${GIT_SSH_COMMAND:-ssh -o BatchMode=yes -o ConnectTimeout=10}" \
     timeout 60 git -C "${REPO}" fetch -q >/dev/null 2>&1; then
  skip "fetch 失敗(網路或 remote 不可用)"
fi

before="$(g rev-parse HEAD)"
if ! g merge -q --ff-only '@{u}' >/dev/null 2>&1; then
  if g merge-base --is-ancestor HEAD '@{u}' >/dev/null 2>&1; then
    skip "快轉失敗(可能未追蹤檔與上游新增檔衝突)"
  fi
  skip "無法快轉(本機與上游分岔)"
fi
after="$(g rev-parse HEAD)"
if [[ "${before}" == "${after}" ]]; then
  log "已是最新"
else
  log "已更新 ${before:0:7} → ${after:0:7}"
fi
exit 0
