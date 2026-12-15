"""Tests for scripts/heartbeat_git.py: sync_and_push against real local bare remotes (git is not mocked).
Run: python3 -m unittest discover -s scripts/tests"""

import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from heartbeat_git import _tail, sync_and_push  # noqa: E402

ENV = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}
OBS = "contexts/memory/OBSERVATIONS.md"
USER = "rules/USER.md"


def git(repo, *args, check=True):
    proc = subprocess.run(["git", "-c", "commit.gpgsign=false", "-C", str(repo), *args],
                          capture_output=True, text=True, env=ENV)
    if check and proc.returncode != 0:
        raise AssertionError(f"git {args} failed: {proc.stderr}")
    return proc.stdout.strip()


def write(repo, rel, text, mode="w"):
    path = Path(repo) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, mode, encoding="utf-8") as f:
        f.write(text)


def commit_file(repo, rel, text, mode="w"):
    write(repo, rel, text, mode)
    git(repo, "add", rel)
    git(repo, "commit", "-q", "-m", f"change {rel}")


class SyncAndPushCase(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"})
        patcher.start()
        self.addCleanup(patcher.stop)
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        base = Path(self._tmp.name)
        self.remote = base / "remote.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(self.remote)], check=True, env=ENV)
        seed = self.clone(base / "seed")
        write(seed, ".gitattributes", f"{OBS} merge=union\n")
        write(seed, OBS, "# obs\n")
        write(seed, USER, "line1\nline2\nline3\n")
        git(seed, "add", ".")
        git(seed, "commit", "-q", "-m", "init")
        git(seed, "push", "-q", "-u", "origin", "main")
        self.orca = self.clone(base / "orca")
        self.hb = self.clone(base / "hb")
        self.logs = []

    def clone(self, path):
        subprocess.run(["git", "clone", "-q", str(self.remote), str(path)], check=True, env=ENV,
                       capture_output=True)
        git(path, "config", "user.name", "t")
        git(path, "config", "user.email", "t@example.com")
        git(path, "config", "commit.gpgsign", "false")
        git(path, "checkout", "-q", "-B", "main", "--track", "origin/main", check=False)
        return path

    def remote_head(self):
        return git(self.remote, "rev-parse", "main")

    def sync(self):
        return sync_and_push(self.hb, self.logs.append)

    def test_pushes_when_remote_has_no_new_commits(self):
        commit_file(self.hb, OBS, "- hb entry\n", "a")
        self.assertTrue(self.sync())
        self.assertEqual(self.remote_head(), git(self.hb, "rev-parse", "HEAD"))
        self.assertTrue(any("pushed" in m for m in self.logs))

    def test_rebases_onto_remote_commits_in_other_files(self):
        commit_file(self.orca, "docs/a.md", "orca\n")
        git(self.orca, "push", "-q")
        orca_sha = git(self.orca, "rev-parse", "HEAD")
        commit_file(self.hb, OBS, "- hb entry\n", "a")
        self.assertTrue(self.sync())
        self.assertEqual(self.remote_head(), git(self.hb, "rev-parse", "HEAD"))
        self.assertEqual(git(self.remote, "rev-parse", "main~1"), orca_sha)
        self.assertEqual(git(self.remote, "rev-list", "--merges", "main"), "")

    def test_obs_appends_on_both_sides_are_kept(self):
        commit_file(self.orca, OBS, "- orca entry\n", "a")
        git(self.orca, "push", "-q")
        commit_file(self.hb, OBS, "- hb entry\n", "a")
        self.assertTrue(self.sync())
        lines = (self.hb / OBS).read_text().splitlines()
        self.assertIn("- orca entry", lines)
        self.assertIn("- hb entry", lines)
        self.assertEqual(self.remote_head(), git(self.hb, "rev-parse", "HEAD"))

    def test_conflict_in_other_file_aborts_without_push(self):
        commit_file(self.orca, USER, "line1\norca\nline3\n")
        git(self.orca, "push", "-q")
        remote_before = self.remote_head()
        commit_file(self.hb, USER, "line1\nhb\nline3\n")
        head_before = git(self.hb, "rev-parse", "HEAD")
        self.assertFalse(self.sync())
        self.assertEqual(self.remote_head(), remote_before)
        self.assertEqual(git(self.hb, "rev-parse", "HEAD"), head_before)
        for d in ("rebase-merge", "rebase-apply"):
            self.assertFalse((self.hb / ".git" / d).exists())
        self.assertEqual(git(self.hb, "status", "--porcelain"), "")
        joined = "\n".join(self.logs)
        self.assertIn(USER, joined)
        self.assertIn("未 push", joined)

    def test_tracked_changes_skip_sync_and_keep_edits(self):
        commit_file(self.orca, "docs/a.md", "orca\n")
        git(self.orca, "push", "-q")
        remote_before = self.remote_head()
        tracking_before = git(self.hb, "rev-parse", "origin/main")
        commit_file(self.hb, OBS, "- hb entry\n", "a")
        write(self.hb, USER, "edited\n")
        self.assertFalse(self.sync())
        self.assertEqual(self.remote_head(), remote_before)
        self.assertEqual(git(self.hb, "rev-parse", "origin/main"), tracking_before)  # no fetch
        self.assertEqual((self.hb / USER).read_text(), "edited\n")
        self.assertIn("未 commit", "\n".join(self.logs))

    def test_untracked_files_do_not_block_push(self):
        commit_file(self.hb, OBS, "- hb entry\n", "a")
        write(self.hb, "tmp/scratch.txt", "x\n")
        self.assertTrue(self.sync())
        self.assertEqual(self.remote_head(), git(self.hb, "rev-parse", "HEAD"))

    def test_branch_without_upstream_is_not_pushed(self):
        git(self.hb, "checkout", "-q", "-b", "feature")
        commit_file(self.hb, OBS, "- hb entry\n", "a")
        head = git(self.hb, "rev-parse", "HEAD")
        self.assertFalse(self.sync())
        self.assertEqual(git(self.hb, "rev-parse", "HEAD"), head)
        self.assertEqual(git(self.remote, "branch", "--list", "feature"), "")
        self.assertIn("上游", "\n".join(self.logs))

    def test_fetch_failure_keeps_local_commit_and_does_not_push(self):
        commit_file(self.hb, OBS, "- hb entry\n", "a")
        head = git(self.hb, "rev-parse", "HEAD")
        remote_before = self.remote_head()
        git(self.hb, "remote", "set-url", "origin", str(Path(self._tmp.name) / "missing.git"))
        self.assertFalse(self.sync())
        self.assertEqual(git(self.hb, "rev-parse", "HEAD"), head)
        self.assertEqual(self.remote_head(), remote_before)
        self.assertIn("fetch 失敗", "\n".join(self.logs))

    def test_push_rejected_by_remote_is_logged_and_returns_false(self):
        hook = self.remote / "hooks" / "pre-receive"
        hook.write_text("#!/bin/sh\necho rejected-by-test >&2\nexit 1\n")
        hook.chmod(0o755)
        commit_file(self.hb, OBS, "- hb entry\n", "a")
        remote_before = self.remote_head()
        self.assertFalse(self.sync())
        self.assertEqual(self.remote_head(), remote_before)
        self.assertIn("rejected-by-test", "\n".join(self.logs))
        self.assertFalse(any("pushed" == m for m in self.logs))

    # ---------- review fixes ----------

    def make_stuck_rebase(self, repo):
        """Leave `repo` in the middle of a conflicted rebase (a manual `rebase` the user is resolving)."""
        commit_file(self.orca, USER, "line1\norca\nline3\n")
        git(self.orca, "push", "-q")
        commit_file(repo, USER, "line1\nhb\nline3\n")
        git(repo, "fetch", "-q")
        git(repo, "rebase", "origin/main", check=False)
        self.assertNotEqual(git(repo, "rev-parse", "--git-path", "rebase-merge"), "")
        self.assertTrue((repo / git(repo, "rev-parse", "--git-path", "rebase-merge")).exists())

    def test_existing_rebase_in_progress_is_left_alone(self):
        self.make_stuck_rebase(self.hb)
        path = self.hb / git(self.hb, "rev-parse", "--git-path", "rebase-merge")
        self.assertFalse(self.sync())
        self.assertTrue(path.exists())
        self.assertIn("rebase", "\n".join(self.logs))
        self.assertFalse(any("pushed" == m for m in self.logs))

    def test_existing_rebase_in_linked_worktree_is_left_alone(self):
        wt = Path(self._tmp.name) / "wt"
        git(self.hb, "worktree", "add", "-q", "-b", "wtbranch", str(wt), "main")
        git(wt, "config", "user.name", "t")
        git(wt, "config", "user.email", "t@example.com")
        self.make_stuck_rebase(wt)
        path = wt / git(wt, "rev-parse", "--git-path", "rebase-merge")
        self.assertFalse(sync_and_push(wt, self.logs.append))
        self.assertTrue(path.exists())
        self.assertIn("rebase", "\n".join(self.logs))

    def test_rebase_failure_without_conflict_files_is_not_called_a_conflict(self):
        commit_file(self.orca, "docs/a.md", "orca\n")
        git(self.orca, "push", "-q")
        commit_file(self.hb, OBS, "- hb entry\n", "a")
        git(self.hb, "config", "commit.gpgsign", "true")
        git(self.hb, "config", "gpg.program", "/bin/false")  # replaying the commit fails: no conflict files
        head = git(self.hb, "rev-parse", "HEAD")
        self.assertFalse(self.sync())
        joined = "\n".join(self.logs)
        self.assertIn("rebase 失敗", joined)
        self.assertNotIn("衝突", joined)
        self.assertEqual(git(self.hb, "rev-parse", "HEAD"), head)
        self.assertFalse((self.hb / git(self.hb, "rev-parse", "--git-path", "rebase-merge")).exists())

    def test_rebase_that_never_started_is_not_aborted_or_called_manual(self):
        commit_file(self.orca, "docs/a.md", "orca\n")
        git(self.orca, "push", "-q")
        remote_before = self.remote_head()
        commit_file(self.hb, OBS, "- hb entry\n", "a")
        (self.hb / ".git" / "index.lock").write_text("")  # rebase cannot start
        self.assertFalse(self.sync())
        self.assertEqual(self.remote_head(), remote_before)
        joined = "\n".join(self.logs)
        self.assertIn("rebase 失敗(未開始),未 push", joined)
        self.assertNotIn("需手動處理", joined)
        self.assertNotIn("--abort", joined)
        self.assertIn("could not detach HEAD", joined)  # stderr tail is attached

    def shim_git_failing_rebase_abort(self):
        """Put a `git` first on PATH that behaves like real git except `rebase --abort` fails."""
        real = subprocess.run(["which", "git"], capture_output=True, text=True, check=True).stdout.strip()
        shim_dir = Path(self._tmp.name) / "shim"
        shim_dir.mkdir()
        shim = shim_dir / "git"
        shim.write_text(f'#!/bin/sh\ncase " $* " in *" rebase --abort "*) echo "fatal: abort blocked" >&2; exit 1;; esac\n'
                        f'exec {real} "$@"\n')
        shim.chmod(0o755)
        patcher = mock.patch.dict(os.environ, {"PATH": f"{shim_dir}{os.pathsep}{os.environ['PATH']}"})
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_abort_failure_while_stuck_in_rebase_is_logged_as_manual(self):
        commit_file(self.orca, USER, "line1\norca\nline3\n")
        git(self.orca, "push", "-q")
        remote_before = self.remote_head()
        commit_file(self.hb, USER, "line1\nhb\nline3\n")
        self.shim_git_failing_rebase_abort()
        self.assertFalse(self.sync())
        self.assertEqual(self.remote_head(), remote_before)
        self.assertTrue((self.hb / git(self.hb, "rev-parse", "--git-path", "rebase-merge")).exists())
        joined = "\n".join(self.logs)
        self.assertIn("rebase --abort 失敗", joined)
        self.assertIn("需手動處理", joined)
        self.assertIn("abort blocked", joined)

    def test_long_stderr_keeps_token_whole_at_old_200_char_boundary(self):
        token = "ghp_" + "A1b2C3d4E5" * 4
        hook = self.remote / "hooks" / "pre-receive"
        # 'To ...' and 'error: ...' lines git adds after the hook output total well over 200 chars,
        # so the token line sits across the old stderr[-200:] boundary.
        hook.write_text(f"#!/bin/sh\necho 'old noise 1' >&2\necho 'old noise 2' >&2\n"
                        f"echo 'leaked {token} end' >&2\nexit 1\n")
        hook.chmod(0o755)
        commit_file(self.hb, OBS, "- hb entry\n", "a")
        self.assertFalse(self.sync())
        joined = "\n".join(self.logs)
        self.assertIn(token, joined)  # whole token, so redact() can mask it
        self.assertNotIn("old noise 1", joined)  # but only the last 5 lines are kept


    def test_hanging_fetch_times_out_and_returns_false(self):
        script = Path(self._tmp.name) / "slow-upload-pack.sh"
        script.write_text("#!/bin/sh\nsleep 30\n")
        script.chmod(0o755)
        git(self.hb, "config", "remote.origin.uploadpack", str(script))
        commit_file(self.hb, OBS, "- hb entry\n", "a")
        remote_before = self.remote_head()
        with mock.patch("heartbeat_git.NETWORK_TIMEOUT", 1):
            started = time.monotonic()
            self.assertFalse(self.sync())
        self.assertLess(time.monotonic() - started, 15)
        self.assertEqual(self.remote_head(), remote_before)
        self.assertIn("fetch", "\n".join(self.logs))
        self.assertIn("逾時", "\n".join(self.logs))

    def test_hanging_push_times_out_and_returns_false(self):
        hook = self.remote / "hooks" / "pre-receive"
        hook.write_text("#!/bin/sh\nsleep 30\n")
        hook.chmod(0o755)
        commit_file(self.hb, OBS, "- hb entry\n", "a")
        remote_before = self.remote_head()
        with mock.patch("heartbeat_git.NETWORK_TIMEOUT", 1):
            started = time.monotonic()
            self.assertFalse(self.sync())
        self.assertLess(time.monotonic() - started, 15)
        self.assertEqual(self.remote_head(), remote_before)
        self.assertIn("push", "\n".join(self.logs))
        self.assertIn("逾時", "\n".join(self.logs))

    def run_sync_and_capture_hook_env(self):
        seen = Path(self._tmp.name) / "seen-env.txt"
        hook = self.remote / "hooks" / "pre-receive"
        hook.write_text(f'#!/bin/sh\necho "$GIT_TERMINAL_PROMPT|$GIT_SSH_COMMAND" > {seen}\n')
        hook.chmod(0o755)
        commit_file(self.hb, OBS, "- hb entry\n", "a")
        self.assertTrue(self.sync())
        return seen.read_text().strip()

    def test_git_runs_non_interactively_with_batch_mode_ssh(self):
        os.environ.pop("GIT_SSH_COMMAND", None)
        self.assertEqual(self.run_sync_and_capture_hook_env(), "0|ssh -o BatchMode=yes")

    def test_existing_git_ssh_command_is_not_overridden(self):
        os.environ["GIT_SSH_COMMAND"] = "ssh -i /custom/key"
        self.assertEqual(self.run_sync_and_capture_hook_env(), "0|ssh -i /custom/key")

    def test_push_goes_to_upstream_branch_even_when_push_default_would_differ(self):
        git(self.hb, "checkout", "-q", "-b", "local", "--track", "origin/main")
        git(self.hb, "config", "push.default", "current")  # would push to origin/local
        commit_file(self.hb, OBS, "- hb entry\n", "a")
        self.assertTrue(self.sync())
        self.assertEqual(self.remote_head(), git(self.hb, "rev-parse", "HEAD"))
        self.assertEqual(git(self.remote, "branch", "--list", "local"), "")

    def test_push_goes_to_upstream_remote_even_when_push_remote_differs(self):
        other = Path(self._tmp.name) / "other.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(other)], check=True, env=ENV)
        git(self.hb, "remote", "add", "other", str(other))
        git(self.hb, "config", "branch.main.pushRemote", "other")
        commit_file(self.hb, OBS, "- hb entry\n", "a")
        self.assertTrue(self.sync())
        self.assertEqual(self.remote_head(), git(self.hb, "rev-parse", "HEAD"))
        self.assertEqual(git(other, "branch", "--list"), "")


class StderrTail(unittest.TestCase):
    def test_keeps_last_five_whole_lines(self):
        text = "\n".join(f"line{i} " + "x" * 80 for i in range(1, 9)) + "\n"
        out = _tail(text)
        self.assertEqual(out.splitlines(), [f"line{i} " + "x" * 80 for i in range(4, 9)])

    def test_short_text_is_unchanged_apart_from_trailing_whitespace(self):
        self.assertEqual(_tail("a\nb\n\n"), "a\nb")

    def test_very_long_single_line_is_not_cut(self):
        line = "tok_" + "z" * 500
        self.assertEqual(_tail(line + "\n"), line)

class RepoAttributes(unittest.TestCase):
    def attr(self, rel):
        repo = Path(__file__).resolve().parent.parent.parent
        return git(repo, "check-attr", "merge", "--", rel)

    def test_only_observations_uses_union_merge(self):
        self.assertTrue(self.attr(OBS).endswith("merge: union"))
        self.assertFalse(self.attr(USER).endswith("merge: union"))


if __name__ == "__main__":
    unittest.main()
