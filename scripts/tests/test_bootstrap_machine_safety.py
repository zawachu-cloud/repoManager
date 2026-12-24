"""Bootstrap safety tests: list validation, git argument injection, secret file name filter, and
per-item error handling (an OSError on one item must not stop the rest).
Same fixtures as test_bootstrap_machine.py; HOME is always a temp dir, the real one is never touched.
Run: python3 -m unittest discover -s scripts/tests"""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from test_bootstrap_machine import BootstrapTestCase, SCRIPTS

sys.path.insert(0, str(SCRIPTS))
from bootstrap_machine import ensure_clone  # noqa: E402
from bootstrap_report import Report  # noqa: E402
from machine_repos import RepoEntry  # noqa: E402


class ListValidationTest(BootstrapTestCase):
    def test_github_repo_starting_with_dash_exits_2_and_clones_nothing(self):
        self.set_list(("hr", "--upload-pack=x", "-", "-"))
        result = self.run_bootstrap()
        self.assertEqual(result.returncode, 2)
        self.assertIn("清單錯誤", result.stderr)
        self.assertFalse((self.projects / "hr").exists())

    def test_github_repo_that_is_not_an_ssh_url_exits_2(self):
        self.set_list(("hr", "https://github.com/o/hr.git", "-", "-"))
        self.assertEqual(self.run_bootstrap().returncode, 2)

    def test_name_starting_with_dash_exits_2(self):
        self.set_list(("-hr", "git@github.com:o/hr.git", "-", "-"))
        self.assertEqual(self.run_bootstrap().returncode, 2)


class CloneArgumentsTest(unittest.TestCase):
    def test_url_is_passed_to_git_clone_after_a_double_dash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "bin").mkdir()
            git = root / "bin" / "git"
            git.write_text(f"#!/bin/sh\nprintf '%s\\n' \"$@\" > '{root}/args.txt'\nexit 1\n")
            git.chmod(0o755)
            entry = RepoEntry("hr", "--upload-pack=touch-x", "", "")
            with mock.patch.dict(os.environ, {"PATH": str(root / "bin")}):
                ensure_clone(entry, root / "projects", Report())
            args = (root / "args.txt").read_text().splitlines()
        self.assertEqual(args[:2], ["clone", "--quiet"])
        self.assertEqual(args[args.index("--upload-pack=touch-x") - 1], "--")


class SecretFileFilterTest(BootstrapTestCase):
    def setUp(self):
        super().setUp()
        self.set_list(("food-delivery", self.make_remote("fd"), "food_delivery", "-"))
        self.config = self.home / ".config/food_delivery"
        self.config.mkdir(parents=True, mode=0o700)
        self.clone = self.projects / "food-delivery"

    def test_files_outside_the_name_whitelist_are_ignored_and_do_not_need_attention(self):
        for name in (".env.prod", ".env.bak-1", ".env.old", ".env~", "notes.txt", ".env.prod.bak.2"):
            (self.config / name).write_text("K=1\n")
        result = self.run_bootstrap()
        self.assertEqual(os.readlink(self.clone / ".env.prod"), str(self.config / ".env.prod"))
        self.assertNotIn("需處理:food-delivery", result.stdout)
        self.assertNotIn("notes.txt", result.stdout)
        self.assertNotIn(".env.old", result.stdout)

    def test_config_dir_with_only_non_whitelisted_files_reports_nothing_to_link(self):
        (self.config / "notes.txt").write_text("hi\n")
        result = self.run_bootstrap()
        self.assertNotIn("需處理:food-delivery", result.stdout)


class MessageWordsTest(BootstrapTestCase):
    def test_messages_use_the_agreed_terms_not_field_identifiers(self):
        self.git("clone", "-q", self.make_remote("other"), str(self.projects / "hr"))
        self.set_list(("hr", self.make_remote("hr"), "-", "-"))
        out = self.run_bootstrap().stdout
        self.assertIn("需處理:hr 的 origin", out)
        self.assertNotIn("github_repo", out)
        self.assertNotIn("config_name", out)
        self.assertNotIn("repo 名", out)


class OsErrorIsolationTest(BootstrapTestCase):
    """A path blocked by a regular file makes mkdir raise OSError; the run must go on and report it."""

    def assertCompletedWithTodo(self, result, needle):
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn(f"需處理:{needle}", result.stdout)
        self.assertIn("剩餘手動步驟", result.stdout)

    def test_blocked_projects_dir_reports_each_project_and_continues(self):
        self.home.joinpath("orca").mkdir()
        self.projects.write_text("not a directory\n")
        self.set_list(("hr", self.make_remote("hr"), "-", "-"), ("hr_db", self.make_remote("hr_db"), "-", "-"))
        result = self.run_bootstrap()
        self.assertCompletedWithTodo(result, "hr clone 失敗")
        self.assertIn("需處理:hr_db clone 失敗", result.stdout)

    def test_blocked_kiro_agents_dir_reports_the_agent_and_still_restores_skills(self):
        (self.home / ".kiro").mkdir()
        (self.home / ".kiro/agents").write_text("not a directory\n")
        self.set_list(("hr", self.make_remote("hr"), "-", "-"))
        result = self.run_bootstrap()
        self.assertCompletedWithTodo(result, "agents/alpha.json")
        self.assertEqual((self.home / ".kiro/skills/sk/SKILL.md").read_text(), "skill body\n")

    def test_blocked_kiro_skills_dir_reports_each_skill_file_and_continues(self):
        (self.home / ".kiro").mkdir()
        (self.home / ".kiro/skills").write_text("not a directory\n")
        self.set_list(("hr", self.make_remote("hr"), "-", "-"))
        result = self.run_bootstrap()
        self.assertCompletedWithTodo(result, "skills/sk/SKILL.md")
        self.assertIn("需處理:skills/sk/sub/extra.md", result.stdout)
        self.assertTrue((self.home / ".kiro/agents/alpha.json").is_file())

    def test_blocked_proj_my_reports_each_link_and_continues(self):
        (self.home / "proj").write_text("not a directory\n")
        self.set_list(("hr", self.make_remote("hr"), "-", "hr"), ("hr_db", self.make_remote("hr_db"), "-", "hr_db"))
        result = self.run_bootstrap()
        self.assertCompletedWithTodo(result, "~/proj/my/hr")
        self.assertIn("需處理:~/proj/my/hr_db", result.stdout)
        self.assertTrue((self.projects / "hr_db/.git").is_dir())

    @unittest.skipIf(os.geteuid() == 0, "root ignores directory permissions")
    def test_read_only_config_dir_reports_the_project_and_the_next_one_is_linked(self):
        self.set_list(("hr", self.make_remote("hr"), "hr", "-"), ("hr_db", self.make_remote("hr_db"), "hr_db", "-"))
        for name in ("hr", "hr_db"):
            config = self.home / ".config" / name
            config.mkdir(parents=True, mode=0o700)
            (config / ".env.prod").write_text("K=1\n")
        (self.home / ".config/hr").chmod(0o500)
        self.addCleanup((self.home / ".config/hr").chmod, 0o700)
        result = self.run_bootstrap()
        self.assertCompletedWithTodo(result, "hr 的機密連結")
        self.assertTrue((self.projects / "hr_db/.env.prod").is_symlink())


if __name__ == "__main__":
    unittest.main()
