"""Tests for scripts/secrets_bundle.py: run the CLI as a subprocess with HOME pointing at a temp dir.
Keys are generated with age-keygen inside the temp dir; the real HOME is never touched.
Run: python3 -m unittest discover -s scripts/tests"""

import io
import os
import shutil
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "secrets_bundle.py"
HAVE_AGE = bool(shutil.which("age") and shutil.which("age-keygen"))

LIST = """\
hr git@github.com:o/hr.git hr hr
hr_db git@github.com:o/hr_db.git hr_db hr_db
stocktake git@github.com:o/stocktake.git stocktake stocktake
store-menu git@github.com:o/store-menu.git - store-menu
"""


def snapshot(root):
    """Every path under root with its size and mtime, to prove nothing else was created or changed."""
    snap = {}
    for dirpath, dirnames, filenames in os.walk(root):
        for name in dirnames + filenames:
            path = Path(dirpath) / name
            st = path.lstat()
            snap[str(path.relative_to(root))] = (st.st_size, st.st_mtime_ns)
    return snap


@unittest.skipUnless(HAVE_AGE, "age / age-keygen not installed")
class BundleTestCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "tmp").mkdir()
        self.home = self.make_home("old")
        self.keys = self.root / "keys"
        self.keys.mkdir()
        self.identity = self.keys / "key.txt"
        subprocess.run(["age-keygen", "-o", str(self.identity)], check=True, capture_output=True)
        self.recipient = subprocess.run(["age-keygen", "-y", str(self.identity)], check=True,
                                        capture_output=True, text=True).stdout.strip()
        self.list_file = self.root / "list.txt"
        self.list_file.write_text(LIST, encoding="utf-8")
        self.out = self.root / "out" / "bundle.age"
        self.out.parent.mkdir()

    def make_home(self, name):
        home = self.root / name
        home.mkdir()
        return home

    def put(self, home, rel, text="x\n", mode=0o600):
        path = home / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        path.chmod(mode)
        return path

    def run_cli(self, home, *args, umask=None):
        env = {**os.environ, "HOME": str(home), "TMPDIR": str(self.root / "tmp")}
        return subprocess.run(["python3", str(SCRIPT), *args], capture_output=True, text=True,
                              env=env, timeout=60, stdin=subprocess.DEVNULL,
                              preexec_fn=(lambda: os.umask(umask)) if umask is not None else None)

    def export(self, home=None, *extra, out=None, recipient=None, umask=None):
        return self.run_cli(home or self.home, "export", "--out", str(out or self.out),
                            "--recipient", recipient or self.recipient, "--repos", str(self.list_file),
                            *extra, umask=umask)

    def bundle_members(self, path=None):
        """Decrypt the bundle in memory and return {name: (bytes, mode)}."""
        data = subprocess.run(["age", "-d", "-i", str(self.identity), str(path or self.out)],
                              check=True, capture_output=True).stdout
        with tarfile.open(fileobj=io.BytesIO(data)) as tar:
            return {m.name: (tar.extractfile(m).read(), m.mode & 0o777) for m in tar.getmembers()}


class ExecutableTest(unittest.TestCase):
    def test_script_has_executable_bit(self):
        self.assertTrue(os.access(SCRIPT, os.X_OK))


class ExportBasicTest(BundleTestCase):
    def test_export_contains_exactly_the_config_files_with_permissions(self):
        self.put(self.home, ".config/hr/.env.prod", "HR=1\n", 0o600)
        self.put(self.home, ".config/hr/orca-setup.sh", "#!/bin/bash\n", 0o700)
        self.put(self.home, ".config/hr_db/.env.prod", "DB=1\n", 0o600)
        self.put(self.home, ".config/hr_db/.env.dev", "DB=2\n", 0o600)
        result = self.export()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.bundle_members(), {
            "config/hr/.env.prod": (b"HR=1\n", 0o600),
            "config/hr/orca-setup.sh": (b"#!/bin/bash\n", 0o700),
            "config/hr_db/.env.prod": (b"DB=1\n", 0o600),
            "config/hr_db/.env.dev": (b"DB=2\n", 0o600),
        })

    def test_export_leaves_only_the_out_file_and_prints_names_not_contents(self):
        self.put(self.home, ".config/hr/.env.prod", "SECRET_VALUE_123\n")
        before = snapshot(self.root)
        result = self.export()
        self.assertEqual(result.returncode, 0, result.stderr)
        after = snapshot(self.root)
        new = {k for k in after if k not in before or after[k] != before[k]}
        self.assertEqual(new, {"out/bundle.age", "out"})
        self.assertIn("config/hr/.env.prod", result.stdout)
        self.assertNotIn("SECRET_VALUE_123", result.stdout + result.stderr)

    def test_bundle_is_not_readable_without_the_key(self):
        self.put(self.home, ".config/hr/.env.prod", "SECRET_VALUE_123\n")
        self.export()
        self.assertNotIn(b"SECRET_VALUE_123", self.out.read_bytes())


class ExportExclusionTest(BundleTestCase):
    def test_backup_files_subdirs_symlinks_and_other_files_are_not_bundled(self):
        cfg = self.home / ".config" / "hr"
        self.put(self.home, ".config/hr/.env.prod", "KEEP\n")
        self.put(self.home, ".config/hr/.env.bak-202611241439", "OLD\n")
        self.put(self.home, ".config/hr/.env.prod.bak.20261215105407", "OLD\n")
        self.put(self.home, ".config/hr/sub/.env", "NESTED\n")
        self.put(self.home, ".config/hr/notes.txt", "NOTES\n")
        self.put(self.home, "elsewhere/real", "TARGET\n")
        (cfg / ".env.local").symlink_to(self.home / "elsewhere" / "real")
        result = self.export()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(set(self.bundle_members()), {"config/hr/.env.prod"})

    def test_only_whitelisted_file_names_are_bundled(self):
        keep = [".env", ".env.prod", ".env.dev_2", "orca-setup.sh"]
        drop = [".env~", ".env.old", ".env.orig", ".env.swp", ".env.bak", ".env.bak-1", ".env.prod.bak.2",
                ".env.my-prod", ".envrc", "notes.txt", "orca-setup.sh.bak"]
        for name in keep + drop:
            self.put(self.home, f".config/hr/{name}", "V\n")
        result = self.export()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(set(self.bundle_members()), {f"config/hr/{n}" for n in keep})

    def test_config_not_in_the_list_is_not_bundled(self):
        self.put(self.home, ".config/hr/.env.prod", "HR\n")
        self.put(self.home, ".config/jira/.env", "JIRA_TOKEN_VALUE\n")
        result = self.export()
        self.assertEqual(set(self.bundle_members()), {"config/hr/.env.prod"})
        self.assertNotIn("jira", result.stdout)

    def test_missing_config_dir_is_skipped_with_a_message(self):
        self.put(self.home, ".config/hr/.env.prod", "HR\n")
        result = self.export()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("略過 stocktake(沒有 ~/.config/stocktake)", result.stdout)


class ExportHomeFilesTest(BundleTestCase):
    def test_age_key_and_kiro_cli_settings_are_bundled_when_present(self):
        self.put(self.home, "proj/my/age.txt", "AGE-KEY\n")
        self.put(self.home, ".kiro/settings/cli.json", "{}\n")
        result = self.export()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.bundle_members(), {
            "home/proj/my/age.txt": (b"AGE-KEY\n", 0o600),
            "home/.kiro/settings/cli.json": (b"{}\n", 0o600),
        })

    def test_missing_home_files_are_skipped_not_failed(self):
        result = self.export()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("略過 ~/proj/my/age.txt(不存在)", result.stdout)
        self.assertIn("略過 ~/.kiro/settings/cli.json(不存在)", result.stdout)


class ExportGuardsTest(BundleTestCase):
    def test_existing_out_file_is_refused_and_left_unchanged(self):
        self.out.write_bytes(b"PRECIOUS")
        self.put(self.home, ".config/hr/.env.prod", "HR\n")
        result = self.export()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.out.read_bytes(), b"PRECIOUS")

    def test_dangling_symlink_as_out_is_refused_and_its_target_is_not_created(self):
        target = self.root / "out" / "nowhere.age"
        self.out.symlink_to(target)
        self.put(self.home, ".config/hr/.env.prod", "HR\n")
        result = self.export()
        self.assertEqual(result.returncode, 1)
        self.assertTrue(self.out.is_symlink())
        self.assertFalse(target.exists())

    def test_bad_list_exits_2_and_writes_nothing(self):
        self.list_file.write_text("only three fields\n", encoding="utf-8")
        result = self.export()
        self.assertEqual(result.returncode, 2)
        self.assertFalse(self.out.exists())

    def test_list_with_a_dash_github_repo_exits_2_and_writes_nothing(self):
        self.list_file.write_text("hr --upload-pack=x hr hr\n", encoding="utf-8")
        result = self.export()
        self.assertEqual(result.returncode, 2)
        self.assertFalse(self.out.exists())


class ExportOutputFileTest(BundleTestCase):
    def test_out_file_is_created_with_mode_600_even_with_umask_0(self):
        self.put(self.home, ".config/hr/.env.prod", "HR\n")
        result = self.export(umask=0)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.out.stat().st_mode & 0o777, 0o600)

    def test_failed_encryption_exits_2_and_leaves_no_out_file_or_temp_file(self):
        self.put(self.home, ".config/hr/.env.prod", "SECRET_VALUE_123\n")
        result = self.export(recipient="not-an-age-recipient")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(list(self.out.parent.iterdir()), [])
        self.assertNotIn("SECRET_VALUE_123", result.stdout + result.stderr)

    def test_failed_encryption_does_not_touch_a_file_that_appeared_at_the_out_path(self):
        # --out names an existing file: refused before anything is created, so it is never removed.
        self.out.write_bytes(b"PRECIOUS")
        result = self.export(recipient="not-an-age-recipient")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.out.read_bytes(), b"PRECIOUS")

    def test_missing_out_directory_exits_1_without_a_traceback(self):
        result = self.export(out=self.root / "no-such-dir" / "b.age")
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("Traceback", result.stderr)


class ImportTestCase(BundleTestCase):
    def populate_old_home(self):
        self.put(self.home, ".config/hr/.env.prod", "HR=1\n")
        self.put(self.home, ".config/hr/orca-setup.sh", "#!/bin/bash\n", 0o700)
        self.put(self.home, ".config/hr_db/.env.prod", "DB=1\n")
        self.put(self.home, ".config/hr_db/.env.dev", "DB=2\n")
        self.put(self.home, "proj/my/age.txt", "AGE-KEY\n", 0o644)
        self.put(self.home, ".kiro/settings/cli.json", "{}\n", 0o644)
        self.assertEqual(self.export().returncode, 0)

    def do_import(self, home, *extra, bundle=None, umask=None):
        return self.run_cli(home, "import", str(bundle or self.out), "--identity", str(self.identity),
                            "--repos", str(self.list_file), *extra, umask=umask)

    def mode(self, path):
        return path.stat().st_mode & 0o777


class ImportBasicTest(ImportTestCase):
    def test_import_into_empty_home_restores_contents_and_permissions(self):
        self.populate_old_home()
        new = self.make_home("new")
        result = self.do_import(new)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((new / ".config/hr/.env.prod").read_text(), "HR=1\n")
        self.assertEqual((new / ".config/hr_db/.env.dev").read_text(), "DB=2\n")
        self.assertEqual((new / "proj/my/age.txt").read_text(), "AGE-KEY\n")
        self.assertEqual((new / ".kiro/settings/cli.json").read_text(), "{}\n")
        self.assertEqual(self.mode(new / ".config/hr"), 0o700)
        self.assertEqual(self.mode(new / ".config/hr/.env.prod"), 0o600)
        self.assertEqual(self.mode(new / ".config/hr/orca-setup.sh"), 0o700)
        self.assertEqual(self.mode(new / "proj/my/age.txt"), 0o600)
        self.assertEqual(self.mode(new / ".kiro/settings/cli.json"), 0o600)

    def test_import_leaves_no_plaintext_outside_the_restored_files(self):
        self.populate_old_home()
        new = self.make_home("new")
        before = snapshot(self.root)
        result = self.do_import(new)
        self.assertEqual(result.returncode, 0, result.stderr)
        created = {k for k in snapshot(self.root) if k not in before}
        self.assertTrue(all(k.startswith("new/") for k in created), created)
        self.assertEqual(list((self.root / "tmp").iterdir()), [])


class ImportExistingFilesTest(ImportTestCase):
    def test_identical_existing_file_is_reported_same_and_untouched(self):
        self.populate_old_home()
        new = self.make_home("new")
        self.put(new, ".config/hr/.env.prod", "HR=1\n")
        mtime = (new / ".config/hr/.env.prod").stat().st_mtime_ns
        result = self.do_import(new)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("相同 config/hr/.env.prod", result.stdout)
        self.assertEqual((new / ".config/hr/.env.prod").stat().st_mtime_ns, mtime)

    def test_different_existing_file_is_kept_others_written_and_exit_1(self):
        self.populate_old_home()
        new = self.make_home("new")
        self.put(new, ".config/hr/.env.prod", "LOCAL_EDIT_VALUE\n")
        result = self.do_import(new)
        self.assertEqual(result.returncode, 1)
        self.assertIn("不同,未覆蓋 config/hr/.env.prod", result.stdout)
        self.assertEqual((new / ".config/hr/.env.prod").read_text(), "LOCAL_EDIT_VALUE\n")
        self.assertEqual((new / ".config/hr_db/.env.dev").read_text(), "DB=2\n")
        self.assertIn("未覆蓋 1", result.stdout.strip().splitlines()[-1])
        for secret in ("LOCAL_EDIT_VALUE", "HR=1", "DB=2", "AGE-KEY"):
            self.assertNotIn(secret, result.stdout + result.stderr)

    def test_dry_run_reports_each_status_and_changes_nothing(self):
        self.populate_old_home()
        new = self.make_home("new")
        self.put(new, ".config/hr/.env.prod", "HR=1\n")
        self.put(new, ".config/hr_db/.env.prod", "DIFFERENT\n")
        before = snapshot(self.root)
        result = self.do_import(new, "--dry-run")
        self.assertEqual(snapshot(self.root), before)
        self.assertIn("相同 config/hr/.env.prod", result.stdout)
        self.assertIn("不同 config/hr_db/.env.prod", result.stdout)
        self.assertIn("會寫入 config/hr_db/.env.dev", result.stdout)


class ImportRejectionTest(ImportTestCase):
    def evil_bundle(self, *members):
        """members: (name, data, tar type). Always starts with one legitimate file."""
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w") as tar:
            for name, data, kind in (("config/hr/.env.prod", b"GOOD\n", tarfile.REGTYPE), *members):
                info = tarfile.TarInfo(name)
                info.type, info.size = kind, (len(data) if kind == tarfile.REGTYPE else 0)
                if kind == tarfile.SYMTYPE:
                    info.linkname = "/etc/passwd"
                if kind == tarfile.LNKTYPE:
                    info.linkname = "config/hr/.env.prod"
                tar.addfile(info, io.BytesIO(data) if kind == tarfile.REGTYPE else None)
        path = self.root / "evil.age"
        subprocess.run(["age", "-r", self.recipient, "-o", str(path)], input=buf.getvalue(), check=True)
        return path

    def assertRejects(self, bundle):
        new = Path(tempfile.mkdtemp(dir=self.root))
        before = snapshot(self.root)
        result = self.do_import(new, bundle=bundle)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertEqual(snapshot(self.root), before)

    def test_absolute_path_member_is_rejected(self):
        self.assertRejects(self.evil_bundle(("/tmp/evil", b"x", tarfile.REGTYPE)))

    def test_dotdot_member_is_rejected(self):
        self.assertRejects(self.evil_bundle(("config/hr/../../escape", b"x", tarfile.REGTYPE)))

    def test_config_name_not_in_list_is_rejected(self):
        self.assertRejects(self.evil_bundle(("config/jira/.env", b"x", tarfile.REGTYPE)))

    def test_symlink_member_is_rejected(self):
        self.assertRejects(self.evil_bundle(("config/hr/.env.local", b"", tarfile.SYMTYPE)))

    def test_directory_member_is_rejected(self):
        self.assertRejects(self.evil_bundle(("config/hr/.env.d", b"", tarfile.DIRTYPE)))

    def test_hardlink_member_is_rejected(self):
        self.assertRejects(self.evil_bundle(("config/hr/.env.dev", b"", tarfile.LNKTYPE)))

    def test_duplicate_member_rejects_the_whole_bundle(self):
        self.assertRejects(self.evil_bundle(("config/hr/.env.prod", b"EVIL\n", tarfile.REGTYPE)))

    def test_member_name_with_control_characters_is_rejected(self):
        self.assertRejects(self.evil_bundle(("config/hr/.env.prod\nFAKE", b"x", tarfile.REGTYPE)))
        self.assertRejects(self.evil_bundle(("config/hr/.env.\x1b[31m", b"x", tarfile.REGTYPE)))

    def test_backup_and_editor_file_names_are_rejected_like_on_export(self):
        for name in (".env~", ".env.old", ".env.orig", ".env.swp", ".env.prod.bak.1", ".envrc"):
            with self.subTest(name=name):
                self.assertRejects(self.evil_bundle((f"config/hr/{name}", b"x", tarfile.REGTYPE)))

    def test_path_outside_the_three_allowed_kinds_is_rejected(self):
        self.assertRejects(self.evil_bundle(("home/.bashrc", b"x", tarfile.REGTYPE)))
        self.assertRejects(self.evil_bundle(("config/hr/notes.txt", b"x", tarfile.REGTYPE)))
        self.assertRejects(self.evil_bundle(("config/hr/sub/.env", b"x", tarfile.REGTYPE)))
        self.assertRejects(self.evil_bundle(("config/hr/.env.bak-1", b"x", tarfile.REGTYPE)))


class ImportDecryptFailureTest(ImportTestCase):
    def test_wrong_key_exits_2_and_writes_nothing(self):
        self.put(self.home, ".config/hr/.env.prod", "SECRET_VALUE_123\n")
        self.export()
        other = self.keys / "other.txt"
        subprocess.run(["age-keygen", "-o", str(other)], check=True, capture_output=True)
        new = self.make_home("new")
        before = snapshot(self.root)
        result = self.run_cli(new, "import", str(self.out), "--identity", str(other),
                              "--repos", str(self.list_file))
        self.assertEqual(result.returncode, 2)
        self.assertEqual(snapshot(self.root), before)
        self.assertNotIn("SECRET_VALUE_123", result.stdout + result.stderr)

    def test_age_error_message_is_shown_to_the_user(self):
        self.put(self.home, ".config/hr/.env.prod", "SECRET_VALUE_123\n")
        self.export()
        other = self.keys / "other.txt"
        subprocess.run(["age-keygen", "-o", str(other)], check=True, capture_output=True)
        result = self.run_cli(self.make_home("new"), "import", str(self.out), "--identity", str(other),
                              "--repos", str(self.list_file))
        self.assertIn("age:", result.stderr)
        self.assertNotIn("SECRET_VALUE_123", result.stdout + result.stderr)

    def test_corrupted_bundle_exits_2_and_writes_nothing(self):
        self.put(self.home, ".config/hr/.env.prod", "SECRET_VALUE_123\n")
        self.export()
        raw = bytearray(self.out.read_bytes())
        raw[len(raw) // 2] ^= 0xFF
        self.out.write_bytes(bytes(raw))
        new = self.make_home("new")
        before = snapshot(self.root)
        result = self.do_import(new)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(snapshot(self.root), before)
        self.assertNotIn("SECRET_VALUE_123", result.stdout + result.stderr)


class ImportListAndDirTest(ImportTestCase):
    def test_bad_list_exits_2_and_writes_nothing(self):
        self.populate_old_home()
        self.list_file.write_text("hr git@github.com:o/hr.git hr hr\nhr git@github.com:o/x.git - -\n")
        new = self.make_home("new")
        before = snapshot(self.root)
        result = self.do_import(new)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(snapshot(self.root), before)

    def test_new_config_dir_is_700_even_with_a_restrictive_or_open_umask(self):
        self.populate_old_home()
        for umask in (0o077, 0o000):
            with self.subTest(umask=oct(umask)):
                new = self.make_home(f"new{umask}")
                result = self.do_import(new, umask=umask)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(self.mode(new / ".config/hr"), 0o700)
                self.assertEqual(self.mode(new / ".config/hr/.env.prod"), 0o600)

    def test_existing_wide_config_dir_keeps_its_mode_and_gets_a_warning(self):
        self.populate_old_home()
        new = self.make_home("new")
        (new / ".config/hr").mkdir(parents=True)
        (new / ".config/hr").chmod(0o755)
        result = self.do_import(new)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.mode(new / ".config/hr"), 0o755)
        self.assertIn("警告", result.stdout + result.stderr)
        self.assertIn(".config/hr", result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
