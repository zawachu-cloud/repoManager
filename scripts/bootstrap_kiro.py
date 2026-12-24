"""Restore the global Kiro setup (agents, skills, steering links) for bootstrap_machine.py.

Sources are the templates/.kiro/ backup of the repo this script lives in. Existing files are never
overwritten or deleted; a difference is reported as 需處理.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

from bootstrap_report import Report

TEMPLATES_KIRO = Path(__file__).resolve().parent.parent / "templates" / ".kiro"
SKIP_AGENTS = {"code-lab.json"}  # a per-repo template (repo-standard §5b), not a global agent
LINK_RULES_TIMEOUT = 60


def copy_new(src: Path, dest: Path, mode: int | None = None) -> None:
    """Copy `src` to `dest`, failing if `dest` exists. With `mode`, the file is created with exactly that
    mode from the start (O_EXCL, then fchmod against umask); without it the default 666 & ~umask applies."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o666 if mode is None else mode)
    with open(src, "rb") as reader, os.fdopen(fd, "wb") as writer:
        if mode is not None:
            os.fchmod(writer.fileno(), mode)
        shutil.copyfileobj(reader, writer)


def without_orca_hooks(data):
    """Same rule as sync-kiro.sh: drop hooks whose name starts with `orca-` (injected by the orca app)."""
    if isinstance(data, dict) and isinstance(data.get("hooks"), list):
        data = dict(data)
        data["hooks"] = [h for h in data["hooks"]
                         if not (isinstance(h, dict) and str(h.get("name", "")).startswith("orca-"))]
        if not data["hooks"]:
            del data["hooks"]
    return data


def _load_json(path: Path):
    try:
        return without_orca_hooks(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return None


def restore_agents(home: Path, report: Report, templates: Path = TEMPLATES_KIRO) -> None:
    for src in sorted((templates / "agents").glob("*.json")):
        if src.name in SKIP_AGENTS:
            continue
        label, dest = f"agents/{src.name}", home / ".kiro" / "agents" / src.name
        with report.guard(label):
            if not (dest.exists() or dest.is_symlink()):
                copy_new(src, dest)
                report.say("已複製", label)
            elif _load_json(dest) is not None and _load_json(dest) == _load_json(src):
                report.say("相同", label)
            else:
                report.todo(f"{label} 內容不同,未覆蓋")


def restore_skills(home: Path, report: Report, templates: Path = TEMPLATES_KIRO) -> None:
    for src in sorted(p for p in (templates / "skills").rglob("*") if p.is_file()):
        rel = src.relative_to(templates / "skills")
        label, dest = f"skills/{rel}", home / ".kiro" / "skills" / rel
        with report.guard(label):
            if not (dest.exists() or dest.is_symlink()):
                copy_new(src, dest)
                report.say("已複製", label)
            elif dest.is_file() and dest.read_bytes() == src.read_bytes():
                report.say("相同", label)
            else:
                report.todo(f"{label} 內容不同,未覆蓋")


def link_rules(home: Path, report: Report) -> None:
    """Run link-rules.sh of the main repoManager clone, so steering links never point into a worktree."""
    script = home / "orca" / "projects" / "repoManager" / "scripts" / "link-rules.sh"
    if not script.is_file():
        report.todo("link-rules.sh:找不到 ~/orca/projects/repoManager/scripts/link-rules.sh(repoManager 尚未 clone)")
        return
    proc = subprocess.run(["bash", str(script)], capture_output=True, text=True, timeout=LINK_RULES_TIMEOUT)
    if proc.returncode == 0:
        report.say("已執行", "link-rules.sh(steering 規則)")
    else:
        detail = proc.stderr.strip().splitlines()[-1] if proc.stderr.strip() else f"exit {proc.returncode}"
        report.todo(f"link-rules.sh 失敗:{detail}")
