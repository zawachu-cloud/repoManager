"""Secret and path links for bootstrap_machine.py: orca-setup.sh per project, ~/proj/my symlinks."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from bootstrap_kiro import copy_new
from bootstrap_report import Report
from machine_repos import RepoEntry, is_secret_filename

SETUP_SCRIPT = "orca-setup.sh"
SETUP_TIMEOUT = 60
SETUP_TEMPLATE = Path(__file__).resolve().parent.parent / "templates" / SETUP_SCRIPT


def _exists(path: Path) -> bool:
    return path.exists() or path.is_symlink()


def _links_to(link: Path, target: Path) -> bool:
    return link.is_symlink() and link.resolve() == target.resolve()


def link_secrets(entry: RepoEntry, home: Path, report: Report, template: Path = SETUP_TEMPLATE) -> None:
    """Make the clone's local config files symlinks into ~/.config/<config_name>/ via orca-setup.sh."""
    clone = home / "orca" / "projects" / entry.orca_project
    if not entry.config_name or not clone.is_dir():
        return
    config = home / ".config" / entry.config_name
    if not config.is_dir():
        report.todo(f"{entry.orca_project} 缺機密,先跑 secrets_bundle.py import(~/.config/{entry.config_name} 不存在)")
        return
    script = config / SETUP_SCRIPT
    if not _exists(script):
        copy_new(template, script, mode=0o700)
        report.say("已複製", f".config/{entry.config_name}/{SETUP_SCRIPT}")
    files = sorted(p for p in config.iterdir()
                   if p.is_file() and p.name != SETUP_SCRIPT and is_secret_filename(p.name))
    pending = [p for p in files if not _links_to(clone / p.name, p)]
    wrong_links = [p for p in pending if (clone / p.name).is_symlink()]
    for path in wrong_links:
        report.todo(f"{entry.orca_project}/{path.name} 是指向別處的 symlink,未動")
    if wrong_links or not pending:
        if not pending:
            report.say("已存在", f"{entry.orca_project} 的機密連結")
        return
    proc = subprocess.run(["bash", str(script), str(clone)], capture_output=True, text=True,
                          timeout=SETUP_TIMEOUT)
    if proc.returncode != 0:
        report.todo(f"{entry.orca_project} 的 {SETUP_SCRIPT} 執行失敗(exit {proc.returncode})")
        return
    for path in pending:
        if _links_to(clone / path.name, path):
            report.say("已連結", f"{entry.orca_project}/{path.name}")
        else:
            report.todo(f"{entry.orca_project}/{path.name} 沒有連結(clone 已有實體檔,或不在 .gitignore),未動")


def link_proj_my(entry: RepoEntry, home: Path, report: Report) -> None:
    """~/proj/my/<proj_my_name> -> ~/orca/projects/<orca_project>."""
    target = home / "orca" / "projects" / entry.orca_project
    if not entry.proj_my_name or not target.is_dir():
        return
    link = home / "proj" / "my" / entry.proj_my_name
    label = f"~/proj/my/{entry.proj_my_name}"
    if not _exists(link):
        link.parent.mkdir(parents=True, exist_ok=True)
        os.symlink(target, link)
        report.say("已建立", label)
    elif _links_to(link, target):
        report.say("已存在", label)
    else:
        report.todo(f"{label} 已存在但不是指向 ~/orca/projects/{entry.orca_project} 的 symlink,未動")
