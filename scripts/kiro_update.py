#!/usr/bin/env python3
"""Weekly kiro-cli update that catches up after the machine was off.

cron calls `kiro_update.py run` every hour; it only runs `kiro-cli update` when the last success is
7 days old. `kiro_update.py status` prints one line for /close-session. State and log live in
~/.local/state/kiro-update/ (override with KIRO_UPDATE_STATE_DIR; kiro-cli with KIRO_CLI;
update timeout seconds with KIRO_UPDATE_TIMEOUT; "now" with KIRO_UPDATE_NOW, tests only)."""

from __future__ import annotations

import fcntl
import json
import os
import shutil
import subprocess
import sys
import traceback
from datetime import datetime, timedelta
from pathlib import Path

UPDATE_TIMEOUT_SECONDS = 15 * 60
UPDATE_INTERVAL = timedelta(days=7)
RETRY_INTERVAL = timedelta(hours=24)
ERROR_TAIL_LINES = 5
STALE_AFTER = timedelta(days=14)


def state_dir() -> Path:
    override = os.environ.get("KIRO_UPDATE_STATE_DIR")
    return Path(override) if override else Path.home() / ".local" / "state" / "kiro-update"


def now() -> datetime:
    injected = os.environ.get("KIRO_UPDATE_NOW")
    return datetime.fromisoformat(injected) if injected else datetime.now().astimezone()


def find_kiro_cli() -> str | None:
    override = os.environ.get("KIRO_CLI")
    if override:
        return override if Path(override).is_file() else None
    found = shutil.which("kiro-cli")
    if found:
        return found
    fallback = Path.home() / ".local" / "bin" / "kiro-cli"
    return str(fallback) if fallback.is_file() else None


def update_timeout() -> float:
    return float(os.environ.get("KIRO_UPDATE_TIMEOUT") or UPDATE_TIMEOUT_SECONDS)


def read_version(cli: str) -> str:
    try:
        out = subprocess.run([cli, "--version"], capture_output=True, text=True, timeout=60).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return "unknown"
    return out.split()[-1] if out else "unknown"


def output_tail(text: str) -> str:
    return " | ".join(text.strip().splitlines()[-ERROR_TAIL_LINES:])


def load_state(directory: Path) -> dict:
    try:
        return json.loads((directory / "state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def should_run(state: dict, current: datetime) -> bool:
    if state.get("last_result") == "fail" and state.get("last_attempt"):
        if current - datetime.fromisoformat(state["last_attempt"]) < RETRY_INTERVAL:
            return False
    last_success = state.get("last_success")
    if not last_success:
        return True
    return current - datetime.fromisoformat(last_success) >= UPDATE_INTERVAL


def save_state(directory: Path, state: dict) -> None:
    temp = directory / "state.json.tmp"
    temp.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temp, directory / "state.json")


def append_log(directory: Path, line: str) -> None:
    with (directory / "update.log").open("a", encoding="utf-8") as log:
        log.write(line + "\n")


def attempt_update(cli: str | None) -> tuple[bool, str]:
    """Run the update once. Returns (ok, error text)."""
    if cli is None:
        return False, "找不到 kiro-cli(PATH 與 ~/.local/bin 都沒有)"
    timeout = update_timeout()
    env = {**os.environ, "PATH": f"{Path.home() / '.local' / 'bin'}:{os.environ.get('PATH', '')}"}
    try:
        proc = subprocess.run([cli, "update", "--non-interactive"], capture_output=True, text=True,
                              timeout=timeout, stdin=subprocess.DEVNULL, env=env)
    except subprocess.TimeoutExpired:
        return False, f"update 逾時(超過 {timeout:g} 秒)"
    except OSError as exc:
        return False, f"無法執行 kiro-cli:{exc.strerror or type(exc).__name__}"
    if proc.returncode != 0:
        return False, f"update exit {proc.returncode}: {output_tail(proc.stdout + "\n" + proc.stderr)}"
    return True, ""


def run() -> int:
    directory = state_dir()
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "lock").open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return 0  # another run is updating
        return run_locked(directory)


def run_locked(directory: Path) -> int:
    current = now()
    state = load_state(directory)
    if not should_run(state, current):
        return 0
    stamp = current.isoformat()
    cli = find_kiro_cli()
    before = read_version(cli) if cli else "unknown"
    ok, error = attempt_update(cli)
    after = read_version(cli) if cli else "unknown"
    save_state(directory, {
        **state,
        "last_attempt": stamp,
        "last_success": stamp if ok else state.get("last_success", ""),
        "last_result": "ok" if ok else "fail",
        "last_error": error,
        "version_before": before,
        "version_after": after,
    })
    append_log(directory, f"{stamp} {'ok' if ok else 'fail'} {before} → {after}" + (f" {error}" if error else ""))
    return 0


def status_line(state: dict, current: datetime, log_path: Path) -> str:
    """One line for /close-session: OK when healthy, otherwise WARN: with the reason."""
    last_success = state.get("last_success")
    if state.get("last_result") == "fail":
        when = datetime.fromisoformat(state["last_attempt"]).strftime("%Y-%m-%d %H:%M")
        return f"WARN: kiro-cli 自動更新 {when} 失敗:{state.get('last_error', '')}(log:{log_path})"
    if not last_success:
        return f"WARN: kiro-cli 從未自動更新成功(log:{log_path})"
    success_time = datetime.fromisoformat(last_success)
    if current - success_time > STALE_AFTER:
        days = (current - success_time).days
        return f"WARN: kiro-cli 已 {days} 天沒更新成功(超過 14 天,上次 {success_time:%Y-%m-%d};log:{log_path})"
    return f"OK: kiro-cli {state.get('version_after', 'unknown')},上次更新 {success_time:%Y-%m-%d}"


def status() -> int:
    directory = state_dir()
    print(status_line(load_state(directory), now(), directory / "update.log"))
    return 0


def main(argv: list[str]) -> int:
    command = argv[:1]
    if command not in (["run"], ["status"]):
        print("usage: kiro_update.py run|status", file=sys.stderr)
        return 2
    try:
        return run() if command == ["run"] else status()
    except Exception:
        detail = traceback.format_exc()
        try:
            directory = state_dir()
            directory.mkdir(parents=True, exist_ok=True)
            append_log(directory, f"unexpected error in {command[0]}:\n{detail.rstrip()}")
        except OSError:
            pass
        if command == ["status"]:
            print(f"WARN: kiro_update.py status 出錯,詳見 {state_dir() / 'update.log'}")
            return 0
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
