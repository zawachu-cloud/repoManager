"""Tests for scripts/machine_repos.py and the versioned scripts/machine-repos.txt (stdlib unittest).
Run: python3 -m unittest discover -s scripts/tests"""

import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS))

from machine_repos import RepoEntry, RepoListError, load  # noqa: E402

REAL_LIST = SCRIPTS / "machine-repos.txt"


def write_list(text):
    tmp = tempfile.TemporaryDirectory()
    path = Path(tmp.name) / "list.txt"
    path.write_text(text, encoding="utf-8")
    return tmp, path


def load_text(test, text):
    tmp, path = write_list(text)
    test.addCleanup(tmp.cleanup)
    return load(path)


def ten_lines():
    return "".join(f"proj{i}  git@github.com:o/proj{i}.git  cfg{i}  my{i}\n" for i in range(10))


class LoadValidListTest(unittest.TestCase):
    def test_ten_data_lines_with_comments_and_blanks_give_ten_entries(self):
        lines = ten_lines().splitlines(keepends=True)
        text = "# header\n\n" + "".join(lines[:5]) + "\n# mid comment\n" + "".join(lines[5:])
        entries = load_text(self, text)
        self.assertEqual(len(entries), 10)

    def test_entry_has_four_fields_and_dash_means_empty(self):
        entries = load_text(self, "store-menu git@github.com:o/store-menu.git - store-menu\n"
                                  "hr git@github.com:o/hr.git hr -\n")
        self.assertEqual(entries[0], RepoEntry("store-menu", "git@github.com:o/store-menu.git", "", "store-menu"))
        self.assertEqual(entries[1], RepoEntry("hr", "git@github.com:o/hr.git", "hr", ""))


class LoadInvalidListTest(unittest.TestCase):
    def assertRejected(self, text, *needles):
        with self.assertRaises(RepoListError) as ctx:
            load_text(self, text)
        for needle in needles:
            self.assertIn(needle, str(ctx.exception))

    def test_wrong_field_count_names_the_line_number(self):
        self.assertRejected("# c\nhr git@github.com:o/hr.git hr hr\nbad git@github.com:o/bad.git hr\n", "3")

    def test_name_with_slash_is_rejected_with_line_number(self):
        self.assertRejected("a/b git@github.com:o/a.git - -\n", "1")

    def test_dotdot_and_dot_are_rejected(self):
        self.assertRejected("ok git@github.com:o/ok.git - -\n.. git@github.com:o/x.git - -\n", "2")
        self.assertRejected("ok git@github.com:o/ok.git . -\n", "1")

    def test_name_with_illegal_character_is_rejected(self):
        self.assertRejected("ok git@github.com:o/ok.git - my$dir\n", "1")

    def test_duplicate_orca_project_is_rejected_by_name(self):
        self.assertRejected("hr git@github.com:o/hr.git hr hr\nhr git@github.com:o/hr2.git - -\n", "hr")

    def test_duplicate_config_name_is_rejected_by_name(self):
        self.assertRejected("a git@github.com:o/a.git shared -\nb git@github.com:o/b.git shared -\n", "shared")

    def test_missing_file_is_a_list_error(self):
        with self.assertRaises(RepoListError):
            load(Path("/nonexistent-dir-for-test/list.txt"))


class VersionedListTest(unittest.TestCase):
    def test_list_has_exactly_the_ten_orca_projects(self):
        names = {e.orca_project for e in load(REAL_LIST)}
        self.assertEqual(names, {"hr", "hr_db", "stocktake", "food-delivery", "store-menu", "ai_mkt",
                                 "innerDoc", "repoManager", "ai_session_export", "private_session_data"})
        self.assertEqual(len(load(REAL_LIST)), 10)

    def test_config_names_are_only_the_four_with_secrets(self):
        configs = {e.config_name for e in load(REAL_LIST) if e.config_name}
        self.assertEqual(configs, {"hr", "hr_db", "stocktake", "food_delivery"})

    def test_food_delivery_orca_project_differs_from_github_repo_and_config_name(self):
        entry = next(e for e in load(REAL_LIST) if e.orca_project == "food-delivery")
        self.assertEqual(entry.github_repo, "git@github.com:zawachu-cloud/food_delivery.git")
        self.assertEqual(entry.config_name, "food_delivery")


if __name__ == "__main__":
    unittest.main()
