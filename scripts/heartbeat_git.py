"""Git sync for heartbeat commits: fetch, rebase onto upstream, push. Never raises, never forces."""

from __future__ import annotations

import os
import signal
import subprocess
from pathlib import Path
from typing import Callable

NETWORK_TIMEOUT = 120  # seconds, for fetch and push
STDERR_TAIL_LINES = 5


def _tail(text: str) -> str:
    """Last few whole lines of git stderr; never cut mid-line, so redact() still sees complete tokens."""
    return "\n".join(text.strip().splitlines()[-STDERR_TAIL_LINES:])


def _env() -> dict:
    env = dict(os.environ)
    env["GIT_TERMINAL_PROMPT"] = "0"
    env.setdefault("GIT_SSH_COMMAND", "ssh -o BatchMode=yes")
    return env


def _git(repo: Path, *args: str, timeout: float | None = None) -> subprocess.CompletedProcess:
    """Run git in its own process group so a timeout also kills ssh / hooks that hold the pipes open."""
    cmd = ["git", "-C", str(repo), *args]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=_env(),
                            start_new_session=True)
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        proc.communicate()
        raise
    return subprocess.CompletedProcess(cmd, proc.returncode, out, err)


def _rebase_in_progress(repo: Path) -> bool:
    for name in ("rebase-merge", "rebase-apply"):
        path = _git(repo, "rev-parse", "--git-path", name).stdout.strip()
        if path and (repo / path).exists():  # absolute paths (linked worktrees) override `repo /`
            return True
    return False


def _config(repo: Path, key: str) -> str:
    return _git(repo, "config", "--get", key).stdout.strip()


def _upstream_target(repo: Path) -> tuple[str, str] | None:
    """(remote, ref) the current branch tracks, e.g. ('origin', 'refs/heads/main')."""
    branch = _git(repo, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if _git(repo, "rev-parse", "--abbrev-ref", "@{u}").returncode != 0 or not branch:
        return None
    remote, ref = _config(repo, f"branch.{branch}.remote"), _config(repo, f"branch.{branch}.merge")
    return (remote, ref) if remote and remote != "." and ref else None


def _net(repo: Path, what: str, log: Callable[[str], None], *args: str) -> bool:
    try:
        proc = _git(repo, *args, timeout=NETWORK_TIMEOUT)
    except subprocess.TimeoutExpired:
        log(f"{what} 逾時({NETWORK_TIMEOUT} 秒),未 push")
        return False
    if proc.returncode != 0:
        log(f"{what} 失敗,未 push:{_tail(proc.stderr)}")
        return False
    return True


def sync_and_push(repo: Path, log: Callable[[str], None]) -> bool:
    if _rebase_in_progress(repo):
        log("repo 已在 rebase 中,不處理,略過同步與 push")
        return False
    if _git(repo, "status", "--porcelain", "--untracked-files=no").stdout.strip():
        log("已追蹤檔有未 commit 變更,略過同步與 push")
        return False
    target = _upstream_target(repo)
    if target is None:
        log("目前 branch 沒有上游,略過同步與 push")
        return False
    if not _net(repo, "fetch", log, "fetch", "-q"):
        return False
    rebase = _git(repo, "rebase", "-q", "@{u}")
    if rebase.returncode != 0:
        if not _rebase_in_progress(repo):  # rebase never started (e.g. index.lock): nothing to abort
            log(f"rebase 失敗(未開始),未 push:{_tail(rebase.stderr)}")
            return False
        conflicts = _git(repo, "diff", "--name-only", "--diff-filter=U").stdout.split()
        abort = _git(repo, "rebase", "--abort")
        if abort.returncode != 0:
            log(f"rebase --abort 失敗,repo 停在 rebase 中,需手動處理:{_tail(abort.stderr)}")
            return False
        if conflicts:
            log(f"rebase 衝突:{', '.join(conflicts)};已 abort,未 push")
        else:
            log(f"rebase 失敗:{_tail(rebase.stderr)};已 abort,未 push")
        return False
    remote, ref = target
    if not _net(repo, "push", log, "push", "-q", remote, f"HEAD:{ref}"):
        return False
    log("pushed")
    return True
