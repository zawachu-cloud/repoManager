"""Output helpers for bootstrap_machine.py: status lines and the list of things that need attention."""

from __future__ import annotations

import shutil
import subprocess
from contextlib import contextmanager
from pathlib import Path

from machine_repos import RepoEntry


class Report:
    def __init__(self) -> None:
        self.todos: list[str] = []

    def say(self, status: str, text: str) -> None:
        print(f"{status} {text}")

    def todo(self, text: str) -> None:
        """Something zawa has to handle by hand; printed now and again in the final summary."""
        self.todos.append(text)
        print(f"需處理:{text}")


    @contextmanager
    def guard(self, label: str):
        """An OSError inside the block becomes one 需處理 item (no path or content), and the run goes on."""
        try:
            yield
        except OSError as exc:
            self.todo(f"{label} 失敗:{exc.strerror or type(exc).__name__}")


REQUIRED_TOOLS = ["git", "age", "age-keygen", "python3", "kiro-cli", "gitleaks", "crontab"]
RECOMMENDED_TOOLS = ["claude", "node", "psql", "pg_dump", "pg_restore", "orca"]
ORCA_CLI = Path(".orca") / "cli" / "bin" / "orca"


def check_tools(home: Path, report: Report) -> None:
    for tool in REQUIRED_TOOLS:
        if not shutil.which(tool):
            report.todo(f"缺少必要工具 {tool}")
    for tool in RECOMMENDED_TOOLS:
        if shutil.which(tool) or (tool == "orca" and (home / ORCA_CLI).is_file()):
            continue
        report.say("建議安裝", tool)
    try:
        email = subprocess.run(["git", "config", "--global", "user.email"], capture_output=True, text=True).stdout.strip()
    except OSError:
        email = ""
    if not email:
        report.todo("git config --global user.email 未設定(請同時設定 user.name)")


def print_summary(report: Report, entries: list[RepoEntry]) -> None:
    if report.todos:
        print(f"\n== 需處理 ({len(report.todos)}) ==")
        for text in report.todos:
            print(f"- {text}")
    else:
        print("\n== 無需處理 ==")
    print("\n== 剩餘手動步驟 ==")
    print("1. orca UI:替有 config 名的專案加 setup hook,指令:")
    for entry in entries:
        if entry.config_name:
            print(f'   {entry.orca_project}: bash ~/.config/{entry.config_name}/orca-setup.sh "$ORCA_WORKTREE_PATH"')
    print("2. crontab 只加這一行(不要加 session-export 與 heartbeat):")
    print("   17 * * * * /usr/bin/python3 ~/orca/projects/repoManager/scripts/kiro_update.py run")
    print("3. 建 ai_session_export 的 venv(/close-session 的 session-export.sh --current 需要)。")
    print("4. 登入:kiro-cli login、claude。")
