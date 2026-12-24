#!/usr/bin/env python3
"""Set up a new machine from the versioned project list (scripts/machine-repos.txt).

Clones missing GitHub repos into ~/orca/projects/<orca_project>. Safe to re-run: never deletes, never
overwrites, never calls sudo, never touches crontab. Anything it cannot do safely is printed as 需處理.

Exit codes: 0 nothing left to handle, 1 something needs handling, 2 bad project list.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

from bootstrap_kiro import link_rules, restore_agents, restore_skills
from bootstrap_links import link_proj_my, link_secrets
from bootstrap_report import Report, check_tools, print_summary
from machine_repos import DEFAULT_LIST, RepoEntry, RepoListError, load

NETWORK_TIMEOUT = 300  # seconds for one clone


def git_env() -> dict:
    """Never wait for a password or a host key prompt."""
    env = dict(os.environ)
    env["GIT_TERMINAL_PROMPT"] = "0"
    env.setdefault("GIT_SSH_COMMAND", "ssh -o BatchMode=yes")
    return env


def _git(*args: str, timeout: float | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], capture_output=True, text=True, env=git_env(), timeout=timeout)


def ensure_clone(entry: RepoEntry, projects: Path, report: Report) -> None:
    dest = projects / entry.orca_project
    if not dest.exists() and not dest.is_symlink():
        projects.mkdir(parents=True, exist_ok=True)
        try:
            proc = _git("clone", "--quiet", "--", entry.github_repo, str(dest), timeout=NETWORK_TIMEOUT)
        except subprocess.TimeoutExpired:
            report.todo(f"{entry.orca_project} clone 失敗(逾時),請確認 ssh key 已加到 GitHub")
            return
        if proc.returncode == 0:
            report.say("已 clone", entry.orca_project)
        else:
            report.todo(f"{entry.orca_project} clone 失敗,請確認 ssh key 已加到 GitHub 後重跑")
        return
    origin = _git("-C", str(dest), "remote", "get-url", "origin")
    if origin.returncode != 0:
        report.todo(f"{entry.orca_project} 已存在但不是 git clone(或沒有 origin),未動")
    elif origin.stdout.strip() != entry.github_repo:
        report.todo(f"{entry.orca_project} 的 origin 與清單的 GitHub repo 不同,未動")
    else:
        report.say("已存在", entry.orca_project)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repos", type=Path, default=DEFAULT_LIST, help="project list (default: machine-repos.txt)")
    args = parser.parse_args(argv)
    try:
        entries = load(args.repos)
    except RepoListError as exc:
        print(f"清單錯誤:{exc}", file=sys.stderr)
        return 2
    report = Report()
    projects = Path.home() / "orca" / "projects"
    for entry in entries:
        with report.guard(f"{entry.orca_project} clone"):
            ensure_clone(entry, projects, report)
    home = Path.home()
    restore_agents(home, report)
    restore_skills(home, report)
    with report.guard("link-rules.sh"):
        link_rules(home, report)
    for entry in entries:
        with report.guard(f"{entry.orca_project} 的機密連結"):
            link_secrets(entry, home, report)
        if entry.proj_my_name:
            with report.guard(f"~/proj/my/{entry.proj_my_name}"):
                link_proj_my(entry, home, report)
    check_tools(home, report)
    print_summary(report, entries)
    return 1 if report.todos else 0


if __name__ == "__main__":
    sys.exit(main())
