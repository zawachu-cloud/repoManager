"""Tests for heartbeat_common.log() file output and commit() push wiring.
Needs ~/proj/my/ai_session_export/src (redact module). Run: python3 -m unittest discover -s scripts/tests"""

import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import heartbeat_common  # noqa: E402

ENV = {"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout.strip()


class LogFile(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)

    def test_log_prints_and_appends_to_log_file(self):
        target = self.base / "ai-heartbeat" / "heartbeat.log"
        out = io.StringIO()
        with mock.patch.object(heartbeat_common, "LOG_FILE", target), contextlib.redirect_stdout(out):
            heartbeat_common.log("first")
            heartbeat_common.log("second")
        lines = target.read_text().splitlines()
        self.assertEqual(len(lines), 2)
        self.assertTrue(lines[0].endswith("] first"))
        self.assertTrue(lines[1].endswith("] second"))
        self.assertIn("first", out.getvalue())

    def test_log_survives_unwritable_log_file(self):
        blocker = self.base / "file"
        blocker.write_text("x")
        out = io.StringIO()
        with mock.patch.object(heartbeat_common, "LOG_FILE", blocker / "sub" / "heartbeat.log"), \
                contextlib.redirect_stdout(out):
            heartbeat_common.log("still prints")
        self.assertIn("still prints", out.getvalue())


class CommitPushes(unittest.TestCase):
    def test_commit_pushes_to_remote_after_committing(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, ENV):
            base = Path(tmp)
            remote, clone = base / "remote.git", base / "clone"
            subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
            subprocess.run(["git", "clone", "-q", str(remote), str(clone)], check=True, capture_output=True)
            for k, v in (("user.name", "t"), ("user.email", "t@example.com"), ("commit.gpgsign", "false")):
                git(clone, "config", k, v)
            (clone / "a.md").write_text("a\n")
            git(clone, "add", "a.md")
            git(clone, "commit", "-q", "-m", "init")
            git(clone, "push", "-q", "-u", "origin", "HEAD:main")
            git(clone, "checkout", "-q", "-B", "main", "--track", "origin/main")
            (clone / "b.md").write_text("b\n")
            with mock.patch.object(heartbeat_common, "REPO", clone), \
                    mock.patch.object(heartbeat_common, "LOG_FILE", base / "heartbeat.log"), \
                    contextlib.redirect_stdout(io.StringIO()):
                heartbeat_common.commit([clone / "b.md"], "add b", dry_run=False)
            self.assertEqual(git(remote, "rev-parse", "main"), git(clone, "rev-parse", "HEAD"))

    def test_commit_redacts_secrets_from_push_error_in_log_file(self):
        token = "ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8"
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, ENV):
            base = Path(tmp)
            remote, clone = base / f"{token}.git", base / "clone"  # git echoes the URL in its push error
            subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
            hook = remote / "hooks" / "pre-receive"
            hook.write_text(f"#!/bin/sh\nexit 1\n")
            hook.chmod(0o755)
            subprocess.run(["git", "clone", "-q", str(remote), str(clone)], check=True, capture_output=True)
            for k, v in (("user.name", "t"), ("user.email", "t@example.com"), ("commit.gpgsign", "false")):
                git(clone, "config", k, v)
            (clone / "a.md").write_text("a\n")
            git(clone, "add", "a.md")
            git(clone, "commit", "-q", "-m", "init")
            git(clone, "branch", "-M", "main")
            git(clone, "config", "branch.main.remote", "origin")
            git(clone, "config", "branch.main.merge", "refs/heads/main")
            git(clone, "update-ref", "refs/remotes/origin/main", "HEAD")
            (clone / "b.md").write_text("b\n")
            log_file = base / "heartbeat.log"
            with mock.patch.object(heartbeat_common, "REPO", clone), \
                    mock.patch.object(heartbeat_common, "LOG_FILE", log_file), \
                    contextlib.redirect_stdout(io.StringIO()):
                heartbeat_common.commit([clone / "b.md"], "add b", dry_run=False)
            text = log_file.read_text()
            self.assertIn("push 失敗", text)
            self.assertIn("[REDACTED]", text)
            self.assertNotIn(token, text)


if __name__ == "__main__":
    unittest.main()
