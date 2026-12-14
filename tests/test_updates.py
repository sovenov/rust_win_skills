"""Exercise the repository updater only against temporary Git history and temporary skills."""

import contextlib
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from test_skills import ROOT, load_script

update = load_script(ROOT / "tools/update_skills.py")


class Updates(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = Path(tmp.name)
        repo = folder / "source"
        repo.mkdir()
        self.install = folder / "profile" / "skills"
        self.enter = contextlib.ExitStack()
        self.addCleanup(self.enter.close)
        self.enter.enter_context(patch.object(update, "ROOT", repo))
        self.enter.enter_context(contextlib.redirect_stdout(io.StringIO()))
        subprocess.run(["git", "init", "--quiet", "--object-format=sha1"], cwd=repo, check=True)
        for name in update.NAMES:
            for base in (repo / "skills", self.install):
                skill = base / name
                skill.mkdir(parents=True)
                body = f'---\nname: {name}\nmetadata:\n  version: "1.0.0"\n---\nOld skill\n'
                (skill / "SKILL.md").write_bytes(body.replace("\n", "\r\n" if base == self.install else "\n").encode())
                (skill / "obsolete").write_bytes(b"old")
        self.commit()
        for name in update.NAMES:
            skill = repo / "skills" / name
            (skill / "obsolete").unlink()
            (skill / "assets").mkdir()
            (skill / "assets" / "icon.bin").write_bytes(b"\0\r\n\xff")
        self.head = self.commit()

    def commit(self):
        update.git("-c", "core.autocrlf=false", "add", "skills")
        update.git("-c", "user.name=Test", "-c", "user.email=unit@example.invalid",
                   "-c", "commit.gpgSign=false", "commit", "-qm", "test fixture")
        return update.git("rev-parse", "HEAD").decode().strip()

    def plan(self):
        return update.plan(self.install, update.NAMES, self.head)

    def test_preview_and_backup(self):
        before = update.inventory(self.install)
        staged = self.plan()
        self.assertEqual(len(staged), 2)
        self.assertEqual(update.inventory(self.install), before)
        update.apply(self.install, staged)
        self.assertEqual(self.plan(), [])
        run, = (self.install.parent / "skill-backups").iterdir()
        self.assertEqual(update.inventory(run), before)
        for name in update.NAMES:
            self.assertFalse((self.install / name / "obsolete").exists())
            self.assertEqual((self.install / name / "assets/icon.bin").read_bytes(), b"\0\r\n\xff")

    def test_local_changes(self):
        skill = self.install / update.NAMES[1]
        (skill / "custom.ini").write_bytes(b"private")
        with self.assertRaisesRegex(ValueError, "No folders changed"):
            self.plan()
        self.assertFalse((self.install.parent / "skill-backups").exists())
        self.assertEqual((skill / "custom.ini").read_bytes(), b"private")

    def test_skips_missing(self):
        (self.install / update.NAMES[0]).rename(self.install.parent / "outside")
        self.assertEqual(len(self.plan()), 1)

    def test_second_swap_failure_restores_both(self):
        before = update.inventory(self.install)
        staged = self.plan()
        rename = Path.rename

        def simulate(path, target):
            if path.name == update.NAMES[1] + ".new":
                raise PermissionError("simulated file lock")
            return rename(path, target)

        with patch.object(Path, "rename", simulate), self.assertRaises(PermissionError):
            update.apply(self.install, staged)
        self.assertEqual(update.inventory(self.install), before)

    def test_mid_update_edit(self):
        staged = self.plan()
        (staged[1][0] / "local").write_bytes(b"edit")
        current = update.inventory(self.install)
        with self.assertRaisesRegex(ValueError, "changed during staging"):
            update.apply(self.install, staged)
        self.assertEqual(update.inventory(self.install), current)

    def test_link_is_not_followed(self):
        target = self.install / update.NAMES[0]
        try:
            (target / "linked").symlink_to(self.install / update.NAMES[1], target_is_directory=True)
        except OSError:
            self.skipTest("symlink creation unavailable")
        with self.assertRaises(ValueError):
            self.plan()
