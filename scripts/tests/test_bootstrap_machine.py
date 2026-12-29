"""Tests for scripts/bootstrap_machine.py: run the CLI as a subprocess with HOME pointing at a temp dir.
The script runs from a throw-away copy of the repo layout (scripts/ + small templates fixture), PATH holds
only symlinks to the real git/bash/coreutils plus stub tools, and project urls are local bare repos.
The real HOME, ~/.kiro, ~/.config, ~/proj and ~/orca are never touched.
Run: python3 -m unittest discover -s scripts/tests"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent
REPO = SCRIPTS.parent
GIT_ENV = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@t"}
REAL_TOOLS = ["git", "bash", "sh", "env", "ln", "mkdir", "readlink", "dirname", "basename", "cat"]
REQUIRED_STUBS = ["kiro-cli", "gitleaks", "age", "age-keygen", "crontab"]


def snapshot(root):
    snap = {}
    for dirpath, dirnames, filenames in os.walk(root):
        for name in dirnames + filenames:
            path = Path(dirpath) / name
            st = path.lstat()
            snap[str(path.relative_to(root))] = (st.st_size, st.st_mtime_ns,
                                                 os.readlink(path) if path.is_symlink() else None)
    return snap


class BootstrapTestCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.home = self.root / "home"
        self.home.mkdir()
        (self.root / "tmp").mkdir()
        self.calls = self.root / "calls.log"   # stub tools append their name here when invoked
        self.make_bin()
        self.make_source()
        self.entries = []

    # ---- fixtures ----
    def make_bin(self):
        self.bin = self.root / "bin"
        self.bin.mkdir()
        for name in REAL_TOOLS:
            (self.bin / name).symlink_to(shutil.which(name))
        (self.bin / "python3").symlink_to(sys.executable)
        for name in REQUIRED_STUBS + ["sudo"]:
            self.add_stub(name)

    def add_stub(self, name, body=""):
        path = self.bin / name
        path.write_text(f"#!/bin/sh\necho {name} >> '{self.calls}'\n{body}\nexit 0\n")
        path.chmod(0o755)

    def remove_tool(self, name):
        (self.bin / name).unlink()

    def make_source(self):
        """A fake repoManager checkout: bootstrap scripts plus a tiny templates fixture."""
        self.src = self.root / "src"
        (self.src / "scripts").mkdir(parents=True)
        for path in list(SCRIPTS.glob("bootstrap_*.py")) + [SCRIPTS / "machine_repos.py"]:
            shutil.copy(path, self.src / "scripts" / path.name)
        agents = self.src / "templates/.kiro/agents"
        agents.mkdir(parents=True)
        (agents / "alpha.json").write_text(json.dumps({"name": "alpha", "model": "m1"}))
        (agents / "code-lab.json").write_text(json.dumps({"name": "code-lab"}))
        skill = self.src / "templates/.kiro/skills/sk"
        (skill / "sub").mkdir(parents=True)
        (skill / "SKILL.md").write_text("skill body\n")
        (skill / "sub/extra.md").write_text("extra\n")
        shutil.copy(REPO / "templates/orca-setup.sh", self.src / "templates/orca-setup.sh")

    def git(self, *args, cwd=None):
        out = subprocess.run(["git", "-c", "commit.gpgsign=false", *args], cwd=cwd, env=GIT_ENV,
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        return out.stdout.strip()

    def make_remote(self, name, files=None):
        """A local bare repo with one commit; its path is used as the project's github_repo."""
        files = files or {"README.md": "hi\n", ".gitignore": ".env*\n"}
        seed = self.root / "seeds" / name
        seed.mkdir(parents=True)
        self.git("init", "-q", "-b", "main", cwd=seed)
        for rel, text in files.items():
            (seed / rel).parent.mkdir(parents=True, exist_ok=True)
            (seed / rel).write_text(text)
            if rel.endswith(".sh"):
                (seed / rel).chmod(0o755)
        self.git("add", "-A", cwd=seed)
        self.git("commit", "-q", "-m", "init", cwd=seed)
        remote = self.root / "remotes" / f"{name}.git"
        remote.parent.mkdir(exist_ok=True)
        self.git("clone", "-q", "--bare", str(seed), str(remote))
        return str(remote)

    def set_list(self, *entries):
        """entries: (orca_project, github_repo, config_name or '-', proj_my_name or '-')."""
        self.entries = entries
        self.list_file = self.root / "list.txt"
        self.list_file.write_text("".join(" ".join(e) + "\n" for e in entries))

    def set_git_identity(self):
        (self.home / ".gitconfig").write_text("[user]\n\temail = t@t\n\tname = t\n")

    def run_bootstrap(self, extra_env=None):
        env = {"PATH": str(self.bin), "HOME": str(self.home), "TMPDIR": str(self.root / "tmp"),
               "GIT_CONFIG_NOSYSTEM": "1", "PYTHONDONTWRITEBYTECODE": "1",
               "MACHINE_REPOS_ALLOW_LOCAL": "1",  # project urls are local bare repos (a real list needs ssh urls)
               **(extra_env or {})}
        return subprocess.run([sys.executable, str(self.src / "scripts/bootstrap_machine.py"),
                               "--repos", str(self.list_file)], capture_output=True, text=True,
                              env=env, timeout=120, stdin=subprocess.DEVNULL)

    @property
    def projects(self):
        return self.home / "orca/projects"


class ExecutableTest(unittest.TestCase):
    def test_script_has_executable_bit(self):
        self.assertTrue(os.access(SCRIPTS / "bootstrap_machine.py", os.X_OK))


class ListErrorTest(BootstrapTestCase):
    def test_bad_list_exits_2_and_does_nothing(self):
        self.list_file = self.root / "list.txt"
        self.list_file.write_text("only three fields\n")
        before = snapshot(self.root)
        result = self.run_bootstrap()
        self.assertEqual(result.returncode, 2)
        self.assertEqual(snapshot(self.root), before)


class CloneTest(BootstrapTestCase):
    def test_missing_project_is_cloned(self):
        self.set_list(("hr", self.make_remote("hr"), "-", "-"))
        result = self.run_bootstrap()
        self.assertIn("已 clone hr", result.stdout)
        self.assertTrue((self.projects / "hr/.git").is_dir())
        self.assertTrue((self.projects / "hr/README.md").is_file())

    def test_existing_clone_with_same_origin_is_left_alone(self):
        remote = self.make_remote("hr")
        self.git("clone", "-q", remote, str(self.projects / "hr"))
        (self.projects / "hr/local-note.txt").write_text("mine\n")
        self.set_list(("hr", remote, "-", "-"))
        result = self.run_bootstrap()
        self.assertIn("已存在 hr", result.stdout)
        self.assertEqual((self.projects / "hr/local-note.txt").read_text(), "mine\n")

    def test_existing_directory_that_is_not_git_needs_attention_and_is_untouched(self):
        (self.projects / "hr").mkdir(parents=True)
        (self.projects / "hr/file.txt").write_text("x\n")
        self.set_list(("hr", self.make_remote("hr"), "-", "-"))
        result = self.run_bootstrap()
        self.assertIn("需處理:hr", result.stdout)
        self.assertIn("未動", result.stdout)
        self.assertEqual(sorted(p.name for p in (self.projects / "hr").iterdir()), ["file.txt"])

    def test_existing_clone_with_different_origin_needs_attention_and_is_untouched(self):
        other = self.make_remote("other")
        self.git("clone", "-q", other, str(self.projects / "hr"))
        self.set_list(("hr", self.make_remote("hr"), "-", "-"))
        result = self.run_bootstrap()
        self.assertIn("需處理:hr", result.stdout)
        self.assertIn("origin 與清單的 GitHub repo 不同", result.stdout)
        self.assertEqual(self.git("-C", str(self.projects / "hr"), "remote", "get-url", "origin"), other)

    def test_failed_clone_is_reported_and_the_next_project_is_still_cloned(self):
        self.set_list(("hr", str(self.root / "nonexistent.git"), "-", "-"),
                      ("hr_db", self.make_remote("hr_db"), "-", "-"))
        result = self.run_bootstrap()
        self.assertIn("需處理:hr clone 失敗", result.stdout)
        self.assertFalse((self.projects / "hr").exists())
        self.assertIn("已 clone hr_db", result.stdout)

    def test_clone_over_ssh_is_non_interactive(self):
        record = self.root / "ssh-record.txt"
        self.add_stub("ssh", f'echo "$@" > \'{record}\'; echo "prompt=$GIT_TERMINAL_PROMPT" >> \'{record}\'; exit 255')
        self.set_list(("hr", "git@github.com:o/hr.git", "-", "-"))
        result = self.run_bootstrap()
        self.assertIn("需處理:hr clone 失敗", result.stdout)
        text = record.read_text()
        self.assertIn("BatchMode=yes", text)
        self.assertIn("prompt=0", text)


class KiroRestoreTest(BootstrapTestCase):
    def setUp(self):
        super().setUp()
        self.set_list(("hr", self.make_remote("hr"), "-", "-"))
        self.agents = self.home / ".kiro/agents"
        self.skills = self.home / ".kiro/skills"

    def test_missing_agents_are_copied_except_code_lab(self):
        result = self.run_bootstrap()
        self.assertIn("已複製 agents/alpha.json", result.stdout)
        self.assertEqual(json.loads((self.agents / "alpha.json").read_text()), {"name": "alpha", "model": "m1"})
        self.assertFalse((self.agents / "code-lab.json").exists())

    def test_existing_agent_equal_after_dropping_orca_hooks_is_same_and_untouched(self):
        self.agents.mkdir(parents=True)
        local = {"name": "alpha", "model": "m1",
                 "hooks": [{"name": "orca-status", "command": "/home/x/orca/hook"}]}
        (self.agents / "alpha.json").write_text(json.dumps(local))
        result = self.run_bootstrap()
        self.assertIn("相同 agents/alpha.json", result.stdout)
        self.assertEqual(json.loads((self.agents / "alpha.json").read_text()), local)

    def test_existing_agent_with_different_content_needs_attention_and_is_untouched(self):
        self.agents.mkdir(parents=True)
        (self.agents / "alpha.json").write_text(json.dumps({"name": "alpha", "model": "OTHER"}))
        result = self.run_bootstrap()
        self.assertIn("需處理:agents/alpha.json 內容不同,未覆蓋", result.stdout)
        self.assertEqual(json.loads((self.agents / "alpha.json").read_text())["model"], "OTHER")

    def test_skill_missing_files_are_added_and_different_or_extra_files_are_kept(self):
        (self.skills / "sk").mkdir(parents=True)
        (self.skills / "sk/SKILL.md").write_text("my edited skill\n")
        (self.skills / "sk/mine.md").write_text("only here\n")
        result = self.run_bootstrap()
        self.assertEqual((self.skills / "sk/sub/extra.md").read_text(), "extra\n")
        self.assertIn("已複製 skills/sk/sub/extra.md", result.stdout)
        self.assertIn("需處理:skills/sk/SKILL.md 內容不同,未覆蓋", result.stdout)
        self.assertEqual((self.skills / "sk/SKILL.md").read_text(), "my edited skill\n")
        self.assertEqual((self.skills / "sk/mine.md").read_text(), "only here\n")


class LinkRulesTest(BootstrapTestCase):
    RULES = {"rules/SOUL.md": "s\n", "rules/USER.md": "u\n", "rules/COMMUNICATION.md": "c\n",
             "scripts/link-rules.sh": (REPO / "scripts/link-rules.sh").read_text()}

    def test_steering_links_point_at_the_main_repoManager_clone(self):
        self.set_list(("repoManager", self.make_remote("repoManager", self.RULES), "-", "-"))
        result = self.run_bootstrap()
        link = self.home / ".kiro/steering/SOUL.md"
        self.assertEqual(os.readlink(link), str(self.projects / "repoManager/rules/SOUL.md"))
        self.assertTrue((self.home / ".kiro/steering/USER.md").is_symlink())
        self.assertNotIn("需處理:link-rules.sh", result.stdout)

    def test_link_rules_failure_needs_attention(self):
        steering = self.home / ".kiro/steering"
        steering.mkdir(parents=True)
        (steering / "SOUL.md").write_text("a real file\n")
        self.set_list(("repoManager", self.make_remote("repoManager", self.RULES), "-", "-"))
        result = self.run_bootstrap()
        self.assertIn("需處理:link-rules.sh", result.stdout)
        self.assertEqual((steering / "SOUL.md").read_text(), "a real file\n")


class SecretLinksTest(BootstrapTestCase):
    def setUp(self):
        super().setUp()
        self.set_list(("food-delivery", self.make_remote("fd"), "food_delivery", "-"))
        self.config = self.home / ".config/food_delivery"
        self.clone = self.projects / "food-delivery"

    def put_secret(self, name=".env.prod"):
        self.config.mkdir(parents=True, mode=0o700)
        (self.config / name).write_text("K=1\n")

    def test_missing_orca_setup_is_copied_then_env_files_become_symlinks_and_git_is_clean(self):
        self.put_secret()
        result = self.run_bootstrap()
        script = self.config / "orca-setup.sh"
        self.assertIn("已複製 .config/food_delivery/orca-setup.sh", result.stdout)
        self.assertEqual(script.stat().st_mode & 0o777, 0o700)
        self.assertEqual(script.read_text(), (REPO / "templates/orca-setup.sh").read_text())
        self.assertEqual(os.readlink(self.clone / ".env.prod"), str(self.config / ".env.prod"))
        self.assertEqual(self.git("-C", str(self.clone), "status", "--porcelain"), "")

    def test_existing_orca_setup_is_not_replaced(self):
        self.put_secret()
        custom = (REPO / "templates/orca-setup.sh").read_text() + "# custom\n"
        (self.config / "orca-setup.sh").write_text(custom)
        (self.config / "orca-setup.sh").chmod(0o700)
        self.run_bootstrap()
        self.assertEqual((self.config / "orca-setup.sh").read_text(), custom)
        self.assertTrue((self.clone / ".env.prod").is_symlink())

    def test_missing_config_dir_needs_attention_and_is_not_created(self):
        result = self.run_bootstrap()
        self.assertIn("需處理:food-delivery 缺機密,先跑 secrets_bundle.py import", result.stdout)
        self.assertFalse(self.config.exists())

    def test_real_file_in_the_clone_is_not_replaced_and_needs_attention(self):
        self.put_secret()
        self.git("clone", "-q", str(self.root / "remotes/fd.git"), str(self.clone))
        (self.clone / ".env.prod").write_text("LOCAL=1\n")
        result = self.run_bootstrap()
        self.assertIn("需處理:food-delivery/.env.prod", result.stdout)
        self.assertFalse((self.clone / ".env.prod").is_symlink())
        self.assertEqual((self.clone / ".env.prod").read_text(), "LOCAL=1\n")

    def test_symlink_pointing_elsewhere_in_the_clone_is_not_replaced(self):
        self.put_secret()
        self.git("clone", "-q", str(self.root / "remotes/fd.git"), str(self.clone))
        (self.clone / ".env.prod").symlink_to(self.root)
        result = self.run_bootstrap()
        self.assertIn("需處理:food-delivery/.env.prod 是指向別處的 symlink", result.stdout)
        self.assertEqual(os.readlink(self.clone / ".env.prod"), str(self.root))


class ProjMyLinkTest(BootstrapTestCase):
    def setUp(self):
        super().setUp()
        self.remote = self.make_remote("hr")
        self.link = self.home / "proj/my/hr_link"
        self.set_list(("hr", self.remote, "-", "hr_link"))

    def test_missing_link_is_created_pointing_at_the_orca_project(self):
        result = self.run_bootstrap()
        self.assertIn("已建立 ~/proj/my/hr_link", result.stdout)
        self.assertEqual(os.readlink(self.link), str(self.projects / "hr"))

    def test_correct_existing_link_is_reported_as_existing(self):
        self.link.parent.mkdir(parents=True)
        self.link.symlink_to(self.projects / "hr")
        self.git("clone", "-q", self.remote, str(self.projects / "hr"))
        result = self.run_bootstrap()
        self.assertIn("已存在 ~/proj/my/hr_link", result.stdout)

    def test_link_pointing_elsewhere_needs_attention_and_is_untouched(self):
        self.link.parent.mkdir(parents=True)
        self.link.symlink_to(self.root)
        result = self.run_bootstrap()
        self.assertIn("需處理:~/proj/my/hr_link", result.stdout)
        self.assertEqual(os.readlink(self.link), str(self.root))

    def test_real_directory_needs_attention_and_is_untouched(self):
        self.link.mkdir(parents=True)
        (self.link / "old.txt").write_text("old\n")
        result = self.run_bootstrap()
        self.assertIn("需處理:~/proj/my/hr_link", result.stdout)
        self.assertEqual((self.link / "old.txt").read_text(), "old\n")

    def test_no_link_when_the_clone_failed(self):
        self.set_list(("hr", str(self.root / "nonexistent.git"), "-", "hr_link"))
        self.run_bootstrap()
        self.assertFalse(self.link.is_symlink())


class CompleteMachineTestCase(BootstrapTestCase):
    """Everything present: all required tools, git identity, a repoManager clone with rules, one secret."""
    def setUp(self):
        super().setUp()
        rules = LinkRulesTest.RULES
        self.set_list(("repoManager", self.make_remote("repoManager", rules), "-", "repoManager"),
                      ("food-delivery", self.make_remote("fd"), "food_delivery", "food_delivery"))
        config = self.home / ".config/food_delivery"
        config.mkdir(parents=True, mode=0o700)
        (config / ".env.prod").write_text("K=1\n")
        self.set_git_identity()


class ToolCheckTest(CompleteMachineTestCase):
    def test_complete_machine_has_nothing_to_handle_and_exits_0(self):
        result = self.run_bootstrap()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertNotIn("需處理:", result.stdout)

    def test_each_missing_required_tool_needs_attention(self):
        for tool in ["age", "age-keygen", "python3", "kiro-cli", "gitleaks", "crontab"]:
            with self.subTest(tool=tool):
                (self.bin / tool).rename(self.root / f"hidden-{tool}")
                result = self.run_bootstrap()
                (self.root / f"hidden-{tool}").rename(self.bin / tool)
                self.assertIn(f"需處理:缺少必要工具 {tool}", result.stdout)
                self.assertEqual(result.returncode, 1)

    def test_missing_git_needs_attention(self):
        self.set_list()
        self.remove_tool("git")
        result = self.run_bootstrap()
        self.assertIn("需處理:缺少必要工具 git", result.stdout)

    def test_missing_recommended_tools_are_only_suggestions(self):
        result = self.run_bootstrap()
        self.assertEqual(result.returncode, 0, result.stdout)
        for tool in ["claude", "node", "psql", "pg_dump", "pg_restore", "orca"]:
            self.assertIn(f"建議安裝 {tool}", result.stdout)

    def test_orca_installed_under_dot_orca_is_found(self):
        orca = self.home / ".orca/cli/bin/orca"
        orca.parent.mkdir(parents=True)
        orca.write_text("#!/bin/sh\n")
        result = self.run_bootstrap()
        self.assertNotIn("建議安裝 orca", result.stdout)

    def test_unset_git_email_needs_attention(self):
        (self.home / ".gitconfig").unlink()
        result = self.run_bootstrap()
        self.assertIn("需處理:git config --global user.email", result.stdout)
        self.assertEqual(result.returncode, 1)


class SummaryTest(CompleteMachineTestCase):
    def test_summary_lists_the_fixed_manual_steps_with_the_real_config_name(self):
        result = self.run_bootstrap()
        out = result.stdout
        self.assertIn("剩餘手動步驟", out)
        self.assertIn("替有 config 名的專案加 setup hook", out)
        self.assertIn('bash ~/.config/food_delivery/orca-setup.sh "$ORCA_WORKTREE_PATH"', out)
        self.assertIn("17 * * * * /usr/bin/python3 ~/orca/projects/repoManager/scripts/kiro_update.py run", out)
        self.assertNotIn("0 8 * * 1", out)
        self.assertIn("ai_session_export", out)
        self.assertIn("kiro-cli login", out)
        self.assertIn("claude", out.split("剩餘手動步驟")[1])

    def test_summary_repeats_the_items_that_need_attention(self):
        (self.home / ".gitconfig").unlink()
        out = self.run_bootstrap().stdout
        summary = out.split("== 需處理")[1].split("剩餘手動步驟")[0]
        self.assertIn("git config --global user.email", summary)


class SafetyTest(CompleteMachineTestCase):
    def test_bootstrap_never_calls_sudo_or_crontab(self):
        self.run_bootstrap()
        calls = self.calls.read_text() if self.calls.exists() else ""
        self.assertNotIn("sudo", calls)
        self.assertNotIn("crontab", calls)


class IdempotenceTest(BootstrapTestCase):
    def test_second_run_changes_nothing_and_clones_nothing(self):
        self.set_list(("hr", self.make_remote("hr"), "-", "-"))
        self.run_bootstrap()
        before = snapshot(self.root)
        second = self.run_bootstrap()
        self.assertEqual(snapshot(self.root), before)
        self.assertNotIn("已 clone", second.stdout)


class FullIdempotenceTest(CompleteMachineTestCase):
    def test_second_run_creates_nothing_and_gives_the_same_exit_code(self):
        first = self.run_bootstrap()
        before = snapshot(self.root)
        second = self.run_bootstrap()
        self.assertEqual(snapshot(self.root), before)
        for word in ["已 clone", "已複製", "已建立", "已連結"]:
            self.assertNotIn(word, second.stdout)
        self.assertEqual(second.returncode, first.returncode)

    def test_second_run_keeps_the_same_exit_code_when_something_needs_attention(self):
        (self.home / ".gitconfig").unlink()
        first = self.run_bootstrap()
        second = self.run_bootstrap()
        self.assertEqual((first.returncode, second.returncode), (1, 1))


if __name__ == "__main__":
    unittest.main()
