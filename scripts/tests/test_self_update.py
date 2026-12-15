"""Tests for scripts/self-update.sh: run the script against real local git repos (bare origin + clone).
Run: python3 -m unittest discover -s scripts/tests"""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent
SCRIPT = SCRIPTS / "self-update.sh"
ENV = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1",
       "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
       "GIT_COMMITTER_EMAIL": "t@t"}


def git(repo, *args, check=True):
    proc = subprocess.run(["git", "-c", "commit.gpgsign=false", "-C", str(repo), *args],
                          capture_output=True, text=True, env=ENV)
    if check and proc.returncode != 0:
        raise AssertionError(f"git {args} failed: {proc.stderr}")
    return proc.stdout.strip()


def commit_file(repo, rel, text):
    path = Path(repo) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    git(repo, "add", rel)
    git(repo, "commit", "-q", "-m", f"change {rel}")


def run_update(repo, env=None):
    # Run the script directly (not via bash) so a missing +x bit is caught, as cron does.
    return subprocess.run([str(SCRIPT), str(repo)], capture_output=True, text=True,
                          env=env or ENV, timeout=120)


class SelfUpdateTestCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.origin = root / "origin.git"
        self.clone = root / "clone"
        self.other = root / "other"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(self.origin)],
                       check=True, env=ENV)
        subprocess.run(["git", "clone", "-q", str(self.origin), str(self.clone)],
                       check=True, capture_output=True, env=ENV)
        git(self.clone, "checkout", "-q", "-B", "main")
        commit_file(self.clone, "a.txt", "one\n")
        git(self.clone, "push", "-q", "-u", "origin", "main")
        subprocess.run(["git", "clone", "-q", str(self.origin), str(self.other)],
                       check=True, capture_output=True, env=ENV)

    def push_from_other(self, rel="b.txt", text="two\n"):
        commit_file(self.other, rel, text)
        git(self.other, "push", "-q", "origin", "HEAD:main")
        return git(self.other, "rev-parse", "HEAD")

    def head(self):
        return git(self.clone, "rev-parse", "HEAD")


class ExecutableTest(unittest.TestCase):
    def test_script_has_executable_bit(self):
        self.assertTrue(os.access(SCRIPT, os.X_OK))


class FastForwardTest(SelfUpdateTestCase):
    def test_behind_clean_clone_fast_forwards_to_upstream(self):
        upstream = self.push_from_other()
        result = run_update(self.clone)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(self.head(), upstream)

    def test_up_to_date_clone_is_unchanged_and_says_so(self):
        before = self.head()
        result = run_update(self.clone)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(self.head(), before)
        self.assertIn("已是最新", result.stdout)


class DirtyTreeTest(SelfUpdateTestCase):
    def test_modified_tracked_file_skips_pull_and_keeps_edit(self):
        self.push_from_other()
        before = self.head()
        (self.clone / "a.txt").write_text("local edit\n", encoding="utf-8")
        result = run_update(self.clone)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(self.head(), before)
        self.assertEqual((self.clone / "a.txt").read_text(encoding="utf-8"), "local edit\n")
        self.assertIn("略過", result.stdout)
        self.assertIn("未 commit", result.stdout)

    def test_untracked_file_does_not_block_pull(self):
        upstream = self.push_from_other()
        (self.clone / "scratch.txt").write_text("x\n", encoding="utf-8")
        result = run_update(self.clone)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(self.head(), upstream)


class DivergedTest(SelfUpdateTestCase):
    def test_diverged_clone_is_skipped_and_head_unchanged(self):
        self.push_from_other()
        commit_file(self.clone, "local.txt", "mine\n")
        before = self.head()
        result = run_update(self.clone)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(self.head(), before)
        self.assertIn("略過", result.stdout)
        self.assertIn("分岔", result.stdout)

    def test_untracked_file_clashing_with_upstream_file_is_skipped_as_ff_failure(self):
        self.push_from_other("b.txt", "upstream\n")
        (self.clone / "b.txt").write_text("local untracked\n", encoding="utf-8")
        before = self.head()
        result = run_update(self.clone)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(self.head(), before)
        self.assertEqual((self.clone / "b.txt").read_text(encoding="utf-8"), "local untracked\n")
        self.assertIn("略過", result.stdout)
        self.assertIn("快轉失敗", result.stdout)
        self.assertNotIn("分岔", result.stdout)


class UnsafeStateTest(SelfUpdateTestCase):
    def test_branch_without_upstream_is_skipped(self):
        git(self.clone, "checkout", "-q", "-b", "local-only")
        before = self.head()
        result = run_update(self.clone)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(self.head(), before)
        self.assertIn("略過", result.stdout)
        self.assertIn("上游", result.stdout)

    def test_rebase_in_progress_is_skipped(self):
        self.push_from_other("a.txt", "remote\n")
        commit_file(self.clone, "a.txt", "local\n")
        git(self.clone, "fetch", "-q")
        git(self.clone, "rebase", "origin/main", check=False)  # conflicts and stops mid-rebase
        before = self.head()
        result = run_update(self.clone)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(self.head(), before)
        self.assertIn("略過", result.stdout)
        self.assertIn("rebase", result.stdout)

    def test_merge_in_progress_is_skipped(self):
        self.push_from_other("a.txt", "remote\n")
        commit_file(self.clone, "a.txt", "local\n")
        git(self.clone, "fetch", "-q")
        git(self.clone, "merge", "origin/main", check=False)  # conflicts and leaves MERGE_HEAD
        before = self.head()
        result = run_update(self.clone)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(self.head(), before)
        self.assertIn("略過", result.stdout)
        self.assertIn("merge", result.stdout)

    def test_unreachable_remote_is_skipped(self):
        git(self.clone, "remote", "set-url", "origin", str(self.origin.parent / "missing.git"))
        before = self.head()
        result = run_update(self.clone)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(self.head(), before)
        self.assertIn("略過", result.stdout)
        self.assertIn("fetch", result.stdout)


class SshCommandTest(SelfUpdateTestCase):
    def test_existing_git_ssh_command_is_not_overridden(self):
        # a fake ssh wrapper records that it ran; the origin is an ssh-style URL so git uses it
        marker = self.origin.parent / "ssh-used"
        fake = self.origin.parent / "fake-ssh.sh"
        fake.write_text(f"#!/bin/sh\ntouch {marker}\nexit 1\n", encoding="utf-8")
        fake.chmod(0o755)
        git(self.clone, "remote", "set-url", "origin", "ssh://git@example.invalid/x.git")
        result = run_update(self.clone, env={**ENV, "GIT_SSH_COMMAND": str(fake)})
        self.assertEqual(result.returncode, 0)
        self.assertTrue(marker.exists())


class SessionExportCallsSelfUpdateTest(unittest.TestCase):
    """Static check of call order in session-export.sh (the real export is never run)."""

    def setUp(self):
        self.lines = (SCRIPTS / "session-export.sh").read_text(encoding="utf-8").splitlines()

    def index_of(self, needle):
        for i, line in enumerate(self.lines):
            if needle in line and not line.lstrip().startswith("#"):
                return i
        self.fail(f"{needle!r} not found in session-export.sh")

    def test_full_mode_runs_self_update_after_lock_before_export_and_never_aborts(self):
        call = self.index_of("self-update.sh")
        self.assertIn("|| true", self.lines[call])
        self.assertGreater(call, self.index_of("flock -n 9"))
        self.assertLess(call, self.index_of("export_sessions.py\" --source kiro --kiro-exclude-cwd"))

    def test_current_mode_does_not_call_self_update(self):
        call = self.index_of("self-update.sh")
        self.assertGreater(call, self.index_of("exit 0"))  # first exit 0 ends the --current branch


if __name__ == "__main__":
    unittest.main()
