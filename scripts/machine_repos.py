"""Read the versioned list of projects to set up on a new machine (scripts/machine-repos.txt).

One data line per orca project, four whitespace-separated columns (`-` means empty):
    orca_project  github_repo  config_name  proj_my_name
Used by secrets_bundle.py and bootstrap_machine.py; this is the only place that parses the list.
Also holds the file-name rule for local secret files, shared by export, import and bootstrap.

github_repo must be an ssh url (`git@<host>:<path>.git` or `ssh://...`), so a value from the versioned
list can never be read by git as an option. Tests may set MACHINE_REPOS_ALLOW_LOCAL=1 to also allow an
absolute local path (a local bare repo); a value starting with `-` is never allowed.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

DEFAULT_LIST = Path(__file__).resolve().parent / "machine-repos.txt"
NAME_RE = re.compile(r"[A-Za-z0-9._][A-Za-z0-9._-]*")  # never starts with '-'
GITHUB_REPO_RE = re.compile(
    r"git@[A-Za-z0-9][A-Za-z0-9.-]*:[A-Za-z0-9._][A-Za-z0-9._/-]*\.git"
    r"|ssh://(?:[A-Za-z0-9._-]+@)?[A-Za-z0-9][A-Za-z0-9.-]*(?::[0-9]+)?/[A-Za-z0-9._~][A-Za-z0-9._~/-]*")
LOCAL_PATH_RE = re.compile(r"/[A-Za-z0-9._~/-]+")
ENV_RE = re.compile(r"\.env(?:\.[A-Za-z0-9_]+)?")
BACKUP_PREFIXES = ("bak", "old", "orig", "swp")
SETUP_SCRIPT_NAME = "orca-setup.sh"


class RepoListError(Exception):
    """The list file is unreadable or malformed; the message names the line or the duplicated name."""


@dataclass(frozen=True)
class RepoEntry:
    orca_project: str   # directory under ~/orca/projects/
    github_repo: str    # ssh url of the GitHub repo
    config_name: str    # directory under ~/.config/ ("" when the project has no local secrets)
    proj_my_name: str   # symlink name under ~/proj/my/ ("" for none)


def valid_name(name: str) -> bool:
    return bool(NAME_RE.fullmatch(name)) and name not in (".", "..")


def is_secret_filename(name: str) -> bool:
    """The only file names that are exported, imported and linked: orca-setup.sh, `.env`, `.env.<name>`
    (name = letters, digits, `_`; not starting with bak/old/orig/swp, so `.env~` `.env.old` etc. are out)."""
    if name == SETUP_SCRIPT_NAME:
        return True
    if not ENV_RE.fullmatch(name):
        return False
    return not name[len(".env."):].lower().startswith(BACKUP_PREFIXES)


def valid_github_repo(value: str) -> bool:
    if GITHUB_REPO_RE.fullmatch(value):
        return True
    return os.environ.get("MACHINE_REPOS_ALLOW_LOCAL") == "1" and bool(LOCAL_PATH_RE.fullmatch(value))


def _name(value: str, lineno: int, column: str, allow_empty: bool) -> str:
    if value == "-":
        if allow_empty:
            return ""
        raise RepoListError(f"line {lineno}: {column} must not be '-'")
    if not valid_name(value):
        raise RepoListError(f"line {lineno}: illegal {column} {value!r}")
    return value


def load(path: Path) -> list[RepoEntry]:
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        raise RepoListError(f"cannot read {path}: {exc.strerror}") from exc
    entries: list[RepoEntry] = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        fields = line.split()
        if len(fields) != 4:
            raise RepoListError(f"line {lineno}: expected 4 fields, got {len(fields)}")
        orca_project, github_repo, config_name, proj_my_name = fields
        if github_repo == "-":
            raise RepoListError(f"line {lineno}: github_repo must not be '-'")
        if not valid_github_repo(github_repo):
            raise RepoListError(f"line {lineno}: illegal github_repo {github_repo!r} (need an ssh url)")
        entries.append(RepoEntry(
            _name(orca_project, lineno, "orca_project", False), github_repo,
            _name(config_name, lineno, "config_name", True),
            _name(proj_my_name, lineno, "proj_my_name", True)))
    _reject_duplicates([e.orca_project for e in entries], "orca_project")
    _reject_duplicates([e.config_name for e in entries if e.config_name], "config_name")
    return entries


def _reject_duplicates(names: list[str], column: str) -> None:
    seen: set[str] = set()
    for name in names:
        if name in seen:
            raise RepoListError(f"duplicate {column}: {name}")
        seen.add(name)
