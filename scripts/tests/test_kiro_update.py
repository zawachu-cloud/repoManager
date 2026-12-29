"""Tests for scripts/kiro_update.py: run it as a subprocess with a temp state dir and a fake kiro-cli script.
Run: python3 -m unittest discover -s scripts/tests"""

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "kiro_update.py"

FAKE_KIRO = """#!/bin/bash
# Fake kiro-cli. FAKE_DIR/version holds the installed version; update moves it to FAKE_NEW_VERSION.
echo "$*" >> "$FAKE_DIR/calls"
case "$1" in
  --version) echo "kiro-cli $(cat "$FAKE_DIR/version")" ;;
  update)
    echo "$PATH" > "$FAKE_DIR/update_path"
    readlink /proc/self/fd/0 > "$FAKE_DIR/update_stdin"
    [ -n "$FAKE_SLEEP" ] && sleep "$FAKE_SLEEP"
    if [ "${FAKE_EXIT:-0}" != "0" ]; then
      for i in 1 2 3 4 5 6 7 8; do echo "noise line $i"; done
      [ -n "$FAKE_PARTIAL" ] && printf "partial tail"
      echo "update exploded" >&2
      exit "$FAKE_EXIT"
    fi
    echo "${FAKE_NEW_VERSION:-9.9.9}" > "$FAKE_DIR/version" ;;
esac
"""


class KiroUpdateTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.state_dir = root / "state"
        self.fake_dir = root / "fake"
        self.fake_dir.mkdir()
        (self.fake_dir / "version").write_text("1.0.0\n")
        self.fake = self.fake_dir / "kiro-cli"
        self.fake.write_text(FAKE_KIRO)
        self.fake.chmod(0o755)
        self.env = {
            **os.environ,
            "KIRO_UPDATE_STATE_DIR": str(self.state_dir),
            "KIRO_CLI": str(self.fake),
            "FAKE_DIR": str(self.fake_dir),
            "FAKE_NEW_VERSION": "2.0.0",
        }
        self.env.pop("KIRO_UPDATE_NOW", None)

    def run_script(self, *args, now=None, **extra_env):
        env = {**self.env, **extra_env}
        if now:
            env["KIRO_UPDATE_NOW"] = now
        return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, env=env)

    def state(self):
        return json.loads((self.state_dir / "state.json").read_text())

    def log_lines(self):
        path = self.state_dir / "update.log"
        return path.read_text().splitlines() if path.exists() else []

    def fake_calls(self):
        path = self.fake_dir / "calls"
        return path.read_text().splitlines() if path.exists() else []

    def update_calls(self):
        return [c for c in self.fake_calls() if c.startswith("update")]


class FirstRunTest(KiroUpdateTestCase):
    def test_first_run_runs_non_interactive_update_and_records_success(self):
        result = self.run_script("run", now="2026-01-10T08:00:00+08:00")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.update_calls(), ["update --non-interactive"])
        state = self.state()
        self.assertEqual(state["last_result"], "ok")
        self.assertEqual(state["last_success"], "2026-01-10T08:00:00+08:00")
        self.assertEqual(state["version_before"], "1.0.0")
        self.assertEqual(state["version_after"], "2.0.0")

    def test_every_real_update_appends_one_log_line_with_versions(self):
        self.run_script("run", now="2026-01-10T08:00:00+08:00")
        lines = self.log_lines()
        self.assertEqual(len(lines), 1)
        self.assertIn("2026-01-10T08:00:00+08:00", lines[0])
        self.assertIn("ok", lines[0])
        self.assertIn("1.0.0 → 2.0.0", lines[0])


class WeeklyScheduleTest(KiroUpdateTestCase):
    def first_success(self):
        self.run_script("run", now="2026-01-10T08:00:00+08:00")
        (self.fake_dir / "calls").unlink()

    def test_run_within_7_days_does_not_update_or_log(self):
        self.first_success()
        before_log = self.log_lines()
        result = self.run_script("run", now="2026-01-17T07:59:59+08:00")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(self.fake_calls(), [])
        self.assertEqual(self.log_lines(), before_log)
        self.assertEqual(self.state()["last_success"], "2026-01-10T08:00:00+08:00")

    def test_run_at_exactly_7_days_updates(self):
        self.first_success()
        result = self.run_script("run", now="2026-01-17T08:00:00+08:00", FAKE_NEW_VERSION="3.0.0")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(self.update_calls(), ["update --non-interactive"])
        self.assertEqual(self.state()["last_success"], "2026-01-17T08:00:00+08:00")
        self.assertEqual(self.state()["version_after"], "3.0.0")


class FailureTest(KiroUpdateTestCase):
    def test_failed_update_records_exit_code_and_output_tail_and_keeps_last_success(self):
        self.run_script("run", now="2026-01-10T08:00:00+08:00")
        result = self.run_script("run", now="2026-01-17T08:00:00+08:00", FAKE_EXIT="3")
        self.assertEqual(result.returncode, 0)
        state = self.state()
        self.assertEqual(state["last_result"], "fail")
        self.assertEqual(state["last_attempt"], "2026-01-17T08:00:00+08:00")
        self.assertEqual(state["last_success"], "2026-01-10T08:00:00+08:00")
        self.assertIn("exit 3", state["last_error"])
        self.assertIn("update exploded", state["last_error"])
        self.assertNotIn("noise line 3", state["last_error"])
        self.assertIn("fail", self.log_lines()[-1])

    def test_timeout_is_recorded_as_failure(self):
        result = self.run_script("run", now="2026-01-10T08:00:00+08:00",
                                 FAKE_SLEEP="5", KIRO_UPDATE_TIMEOUT="1")
        self.assertEqual(result.returncode, 0)
        state = self.state()
        self.assertEqual(state["last_result"], "fail")
        self.assertIn("逾時", state["last_error"])
        self.assertFalse(state.get("last_success"))

    def test_missing_kiro_cli_is_recorded_as_failure(self):
        result = self.run_script("run", now="2026-01-10T08:00:00+08:00",
                                 KIRO_CLI=str(self.fake_dir / "nope"))
        self.assertEqual(result.returncode, 0)
        state = self.state()
        self.assertEqual(state["last_result"], "fail")
        self.assertIn("找不到 kiro-cli", state["last_error"])

    def test_output_without_trailing_newline_is_not_glued_to_stderr(self):
        self.run_script("run", now="2026-01-10T08:00:00+08:00", FAKE_EXIT="3", FAKE_PARTIAL="1")
        self.assertIn("partial tail | update exploded", self.state()["last_error"])

    def test_failed_attempt_is_not_retried_within_24_hours(self):
        self.run_script("run", now="2026-01-10T08:00:00+08:00", FAKE_EXIT="3")
        (self.fake_dir / "calls").unlink()
        self.run_script("run", now="2026-01-11T07:59:59+08:00")
        self.assertEqual(self.fake_calls(), [])
        self.assertEqual(self.state()["last_attempt"], "2026-01-10T08:00:00+08:00")

    def test_failed_attempt_is_retried_after_24_hours(self):
        self.run_script("run", now="2026-01-10T08:00:00+08:00", FAKE_EXIT="3")
        self.run_script("run", now="2026-01-11T08:00:00+08:00")
        self.assertEqual(self.state()["last_result"], "ok")
        self.assertEqual(self.state()["last_success"], "2026-01-11T08:00:00+08:00")


class CronEnvironmentTest(KiroUpdateTestCase):
    """cron gives PATH=/usr/bin:/bin and no KIRO_CLI; kiro-cli is only found under ~/.local/bin."""

    def setUp(self):
        super().setUp()
        self.home = Path(self.tmp.name) / "home"
        self.local_bin = self.home / ".local" / "bin"
        self.local_bin.mkdir(parents=True)
        self.env.pop("KIRO_CLI")
        self.env["PATH"] = "/usr/bin:/bin"
        self.env["HOME"] = str(self.home)

    def test_run_finds_kiro_cli_in_local_bin_when_path_is_minimal(self):
        (self.local_bin / "kiro-cli").write_text(FAKE_KIRO)
        (self.local_bin / "kiro-cli").chmod(0o755)
        result = self.run_script("run", now="2026-01-10T08:00:00+08:00")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.update_calls(), ["update --non-interactive"])
        self.assertEqual(self.state()["last_result"], "ok")

    def test_run_records_failure_when_local_bin_has_no_kiro_cli(self):
        result = self.run_script("run", now="2026-01-10T08:00:00+08:00")
        self.assertEqual(result.returncode, 0, result.stderr)
        state = self.state()
        self.assertEqual(state["last_result"], "fail")
        self.assertIn("找不到 kiro-cli", state["last_error"])

    def test_update_runs_with_local_bin_first_on_path_and_no_stdin(self):
        (self.local_bin / "kiro-cli").write_text(FAKE_KIRO)
        (self.local_bin / "kiro-cli").chmod(0o755)
        self.run_script("run", now="2026-01-10T08:00:00+08:00")
        path = (self.fake_dir / "update_path").read_text().strip()
        self.assertEqual(path, f"{self.local_bin}:/usr/bin:/bin")
        self.assertEqual((self.fake_dir / "update_stdin").read_text().strip(), "/dev/null")


class LockTest(KiroUpdateTestCase):
    def test_run_exits_quietly_while_another_run_is_updating(self):
        slow = subprocess.Popen([sys.executable, str(SCRIPT), "run"], env={
            **self.env, "KIRO_UPDATE_NOW": "2026-01-10T08:00:00+08:00", "FAKE_SLEEP": "3"},
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(slow.wait)
        for _ in range(100):
            if self.update_calls():
                break
            time.sleep(0.05)
        self.assertEqual(len(self.update_calls()), 1, "first run never started its update")
        second = self.run_script("run", now="2026-01-10T08:00:01+08:00")
        self.assertEqual(second.returncode, 0)
        self.assertEqual(len(self.update_calls()), 1)
        slow.wait()
        self.assertEqual(self.state()["last_result"], "ok")


class StatusTest(KiroUpdateTestCase):
    def status_line(self, now):
        result = self.run_script("status", now=now)
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = result.stdout.strip().splitlines()
        self.assertEqual(len(lines), 1, result.stdout)
        return lines[0]

    def test_status_ok_shows_version_and_last_update_date(self):
        self.run_script("run", now="2026-01-10T08:00:00+08:00")
        self.assertEqual(self.status_line("2026-01-24T08:00:00+08:00"),
                         "OK: kiro-cli 2.0.0,上次更新 2026-01-10")

    def test_status_warns_when_last_attempt_failed_with_time_reason_and_log_path(self):
        self.run_script("run", now="2026-01-10T08:00:00+08:00")
        self.run_script("run", now="2026-01-17T09:30:00+08:00", FAKE_EXIT="3")
        line = self.status_line("2026-01-17T10:00:00+08:00")
        self.assertTrue(line.startswith("WARN:"), line)
        self.assertIn("2026-01-17 09:30", line)
        self.assertIn("exit 3", line)
        self.assertIn(str(self.state_dir / "update.log"), line)

    def test_status_warns_when_last_success_is_older_than_14_days(self):
        self.run_script("run", now="2026-01-10T08:00:00+08:00")
        line = self.status_line("2026-01-24T08:00:01+08:00")
        self.assertTrue(line.startswith("WARN:"), line)
        self.assertIn("14", line)
        self.assertIn("2026-01-10", line)

    def test_status_shows_actual_days_when_20_days_stale(self):
        self.run_script("run", now="2026-01-10T08:00:00+08:00")
        line = self.status_line("2026-01-30T08:00:00+08:00")
        self.assertTrue(line.startswith("WARN:"), line)
        self.assertIn("已 20 天沒更新成功", line)

    def test_status_warns_when_never_updated(self):
        line = self.status_line("2026-01-10T08:00:00+08:00")
        self.assertTrue(line.startswith("WARN:"), line)
        self.assertIn("從未", line)


class UnexpectedErrorTest(KiroUpdateTestCase):
    def test_status_with_unreadable_timestamps_still_exits_0_with_a_warning(self):
        self.state_dir.mkdir(parents=True)
        (self.state_dir / "state.json").write_text('{"last_result": "fail", "last_attempt": "garbage"}')
        result = self.run_script("status", now="2026-01-10T08:00:00+08:00")
        self.assertEqual(result.returncode, 0)
        self.assertTrue(result.stdout.startswith("WARN:"), result.stdout)

    def test_run_exception_writes_traceback_to_the_log(self):
        result = self.run_script("run", now="not-a-time")
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(any("Traceback" in line for line in self.log_lines()))


if __name__ == "__main__":
    unittest.main()
