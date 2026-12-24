#!/usr/bin/env python3
"""Pack the local secrets of the projects in machine-repos.txt into one age-encrypted file, and unpack it
on another machine. Plaintext lives only in memory and in pipes, never in a temp file.

  secrets_bundle.py export --out FILE [--recipient AGE_PUBLIC_KEY] [--repos LIST]
  secrets_bundle.py import FILE [--identity AGE_KEY_FILE] [--dry-run] [--repos LIST]

Without --recipient / --identity, age asks for a passphrase on the terminal (age >= 1.1 reads it from
/dev/tty even though its stdin and stdout are pipes; older age may not work, so use age 1.1 or newer).
Only file names accepted by machine_repos.is_secret_filename are exported or imported.
Exit codes: 0 ok, 1 something was not done (out file exists / cannot be created / file differs and was
not overwritten), 2 bad list, bad bundle, or encryption / decryption failure.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import os
import subprocess
import sys
import tarfile
from pathlib import Path

from machine_repos import DEFAULT_LIST, RepoListError, is_secret_filename, load


HOME_FILES = [  # (member name in the bundle, path relative to HOME, label for messages)
    ("home/proj/my/age.txt", "proj/my/age.txt", "~/proj/my/age.txt"),
    ("home/.kiro/settings/cli.json", ".kiro/settings/cli.json", "~/.kiro/settings/cli.json"),
]


def _is_plain_file(path: Path) -> bool:
    return path.is_file() and not path.is_symlink()


def collect(home: Path, config_names: list[str]) -> tuple[list[tuple[str, bytes, int]], list[str]]:
    """((member name, content, mode) for every file that belongs in the bundle, skip messages)."""
    items, skipped = [], []
    for config_name in config_names:
        config_dir = home / ".config" / config_name
        if not config_dir.is_dir():
            skipped.append(f"略過 {config_name}(沒有 ~/.config/{config_name})")
            continue
        for path in sorted(config_dir.iterdir()):
            if is_secret_filename(path.name) and _is_plain_file(path):
                items.append((f"config/{config_name}/{path.name}", path.read_bytes(),
                              path.stat().st_mode & 0o777))
    for member, rel, label in HOME_FILES:
        path = home / rel
        if _is_plain_file(path):
            items.append((member, path.read_bytes(), 0o600))
        else:
            skipped.append(f"略過 {label}(不存在)")
    return items, skipped


def build_tar(items: list[tuple[str, bytes, int]]) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tar:
        for name, data, mode in items:
            info = tarfile.TarInfo(name)
            info.size, info.mode = len(data), mode
            tar.addfile(info, io.BytesIO(data))
    return buf.getvalue()


class EncryptError(Exception):
    """age failed to encrypt."""


def encrypt(data: bytes, out: Path, recipient: str | None) -> None:
    """Create `out` (O_EXCL, mode 600: never overwrites or follows a symlink), let age write the ciphertext
    to a pipe and write it from here. If anything fails, remove only the file this call created.
    No hard link and no temp file, so it also works on FAT/exFAT (USB sticks). The passphrase mode needs a
    terminal: age reads the passphrase from /dev/tty (age >= 1.1.1) even when its stdout is a pipe."""
    fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)  # FileExistsError / OSError to caller
    done = False
    try:
        with os.fdopen(fd, "wb") as handle:
            cmd = ["age", "-r", recipient] if recipient else ["age", "-p"]
            try:
                proc = subprocess.run(cmd, input=data, stdout=subprocess.PIPE)
            except OSError as exc:
                raise EncryptError(f"無法執行 age:{exc.strerror}") from exc
            if proc.returncode != 0:
                raise EncryptError("加密失敗(age 回傳錯誤)")
            handle.write(proc.stdout)
        done = True
    finally:
        if not done:
            out.unlink(missing_ok=True)


class BundleError(Exception):
    """Decryption failed or the bundle holds something other than the allowed files."""


def decrypt(bundle: Path, identity: Path | None) -> bytes:
    cmd = ["age", "-d", "-i", str(identity), str(bundle)] if identity else ["age", "-d", str(bundle)]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE)  # age's stderr (no plaintext) shows the reason
    if proc.returncode != 0:
        raise BundleError("解密失敗(金鑰或密語錯誤,或檔案損壞)")
    return proc.stdout


def is_allowed(member: str, config_names: list[str]) -> bool:
    parts = tuple(member.split("/"))
    if parts in {tuple(m.split("/")) for m, _, _ in HOME_FILES}:
        return True
    return (len(parts) == 3 and parts[0] == "config" and parts[1] in config_names
            and is_secret_filename(parts[2]))


def read_members(data: bytes, config_names: list[str]) -> dict[str, bytes]:
    """Check every member before returning any content, so a bad bundle is rejected as a whole."""
    try:
        with tarfile.open(fileobj=io.BytesIO(data)) as tar:
            infos = tar.getmembers()
            seen: set[str] = set()
            for info in infos:
                if not info.isreg() or not is_allowed(info.name, config_names):
                    raise BundleError(f"bundle 含不允許的成員:{info.name!r}")
                if info.name in seen:
                    raise BundleError(f"bundle 含重複的成員:{info.name}")
                seen.add(info.name)
            return {m.name: tar.extractfile(m).read() for m in infos}
    except tarfile.TarError as exc:
        raise BundleError("bundle 不是有效的 tar") from exc


def target_for(home: Path, member: str) -> tuple[Path, int]:
    """Where a bundle member is restored and with which file mode."""
    if member.startswith("config/"):
        mode = 0o700 if member.endswith("/orca-setup.sh") else 0o600
        return home / ".config" / member[len("config/"):], mode
    return home / member[len("home/"):], 0o600


def write_new(path: Path, data: bytes, mode: int) -> None:
    """Create `path` with its final mode from the start (O_EXCL: never replaces an existing file)."""
    parent = path.parent
    if not parent.is_dir():
        if parent.parent.name == ".config":  # a config name directory: never wider than 700, not even briefly
            parent.parent.mkdir(parents=True, exist_ok=True)
            parent.mkdir(mode=0o700)
            parent.chmod(0o700)  # in case umask removed bits
        else:
            parent.mkdir(parents=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
    with os.fdopen(fd, "wb") as handle:
        os.fchmod(handle.fileno(), mode)
        handle.write(data)


def same_content(path: Path, data: bytes) -> bool:
    return path.is_file() and hashlib.sha256(path.read_bytes()).digest() == hashlib.sha256(data).digest()


def warn_wide_config_dirs(home: Path, config_names: list[str]) -> None:
    for name in config_names:
        path = home / ".config" / name
        if path.is_dir() and path.stat().st_mode & 0o077:
            print(f"警告:~/.config/{name} 權限比 700 寬(未變更)", file=sys.stderr)


def cmd_import(args, entries) -> int:
    config_names = [e.config_name for e in entries if e.config_name]
    try:
        members = read_members(decrypt(args.bundle, args.identity), config_names)
    except BundleError as exc:
        print(f"錯誤:{exc}", file=sys.stderr)
        return 2
    written = same = kept = 0
    for member, data in members.items():
        path, mode = target_for(Path.home(), member)
        if not (path.exists() or path.is_symlink()):
            print(f"{'會寫入' if args.dry_run else '寫入'} {member}")
            if not args.dry_run:
                write_new(path, data, mode)
            written += 1
        elif same_content(path, data):
            print(f"相同 {member}")
            same += 1
        else:
            print(f"不同{'' if args.dry_run else ',未覆蓋'} {member}")
            kept += 1
    warn_wide_config_dirs(Path.home(), config_names)
    print(f"{'會寫入' if args.dry_run else '寫入'} {written} 個、相同 {same} 個、未覆蓋 {kept} 個")
    return 1 if kept else 0


def cmd_export(args, entries) -> int:
    home = Path.home()
    if args.out.exists() or args.out.is_symlink():
        print(f"拒絕執行:{args.out} 已存在,不覆蓋", file=sys.stderr)
        return 1
    items, skipped = collect(home, [e.config_name for e in entries if e.config_name])
    try:
        encrypt(build_tar(items), args.out, args.recipient)
    except FileExistsError:
        print(f"拒絕執行:{args.out} 已存在,不覆蓋", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"拒絕執行:無法建立 {args.out}:{exc.strerror}", file=sys.stderr)
        return 1
    except EncryptError as exc:
        print(f"錯誤:{exc}", file=sys.stderr)
        return 2
    for name, _, _ in items:
        print(name)
    for message in skipped:
        print(message)
    print(f"共 {len(items)} 個檔")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--repos", type=Path, default=DEFAULT_LIST, help="project list (default: machine-repos.txt)")
    sub = parser.add_subparsers(dest="command", required=True)
    exp = sub.add_parser("export", parents=[common])
    exp.add_argument("--out", type=Path, required=True)
    exp.add_argument("--recipient")
    imp = sub.add_parser("import", parents=[common])
    imp.add_argument("bundle", type=Path)
    imp.add_argument("--identity", type=Path)
    imp.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    try:
        entries = load(args.repos)
    except RepoListError as exc:
        print(f"清單錯誤:{exc}", file=sys.stderr)
        return 2
    return (cmd_export if args.command == "export" else cmd_import)(args, entries)


if __name__ == "__main__":
    sys.exit(main())
