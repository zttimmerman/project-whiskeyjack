#!/usr/bin/env python3
"""Tests for worktree_guard.py and scripts/tools/retire_worktree.py. Run: python3 .claude/hooks/test_worktree_guard.py"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import worktree_guard as guard  # noqa: E402

RETIRE = HERE.parents[1] / "scripts" / "tools" / "retire_worktree.py"


class Guard(unittest.TestCase):
    def test_blocks(self):
        for c in ("git worktree remove ../x", "git -C /a/b worktree remove --force /a/x", "ls; git worktree remove x 2>&1 | head",
                  "gh pr merge 12 --merge --delete-branch", "cd /a && gh pr merge -d 12",
                  "rm -rf /Users/z/repos/project-whiskeyjack-clothes"):
            self.assertIsNotNone(guard.reason(c), c)

    def test_allows(self):
        for c in ("git worktree list", "git worktree add ../x", "gh pr merge 12 --merge", "git worktree prune",
                  "python3 scripts/tools/retire_worktree.py ../x", "scripts/tools/playtest-branch.sh --done",
                  "grep -rn 'git worktree remove' docs", "rm -rf /Users/z/repos/project-whiskeyjack-gear/.replay-out/tmp"):
            self.assertIsNone(guard.reason(c), c)


class Retire(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name).resolve()
        self.main, self.tree, origin = root / "main", root / "main-x", root / "origin.git"
        self.git(root, "init", "-q", "--bare", str(origin))
        self.git(root, "init", "-q", "-b", "main", str(self.main))
        (self.main / ".gitignore").write_text(".replay-out/\n.godot/\nsecret.txt\n")
        self.git(self.main, "add", ".")
        self.commit(self.main)
        self.git(self.main, "remote", "add", "origin", str(origin))
        self.git(self.main, "push", "-q", "-u", "origin", "main")
        self.git(self.main, "worktree", "add", "-q", "-b", "x", str(self.tree))
        (self.tree / ".replay-out").mkdir()
        (self.tree / ".replay-out" / "photo.png").write_text("photo")
        (self.tree / ".godot").mkdir()
        (self.tree / ".godot" / "cache").write_text("cache")

    def git(self, where, *args):
        subprocess.run(["git", "-C", str(where), *args], check=True, capture_output=True)

    def commit(self, where):
        self.git(where, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "--allow-empty", "-m", "c")

    def retire(self, *args):
        return subprocess.run([sys.executable, str(RETIRE), str(self.tree), *args], capture_output=True, text=True)

    def test_keeps_the_photos_and_removes_the_rest(self):
        r = self.retire()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(self.tree.exists())
        self.assertEqual((self.main / ".replay-out/retired/main-x/.replay-out/photo.png").read_text(), "photo")

    def test_dry_run_changes_nothing(self):
        self.assertEqual(self.retire("--dry-run").returncode, 0)
        self.assertTrue((self.tree / ".replay-out/photo.png").exists())

    def refuses(self, words):
        r = self.retire()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn(words, r.stderr)
        self.assertTrue((self.tree / ".replay-out/photo.png").exists())

    def test_refuses_uncommitted_work(self):
        (self.tree / "new.txt").write_text("x")
        self.refuses("uncommitted")

    def test_refuses_unpushed_commits(self):
        self.commit(self.tree)
        self.refuses("aren't pushed")

    def test_refuses_an_unknown_ignored_file(self):
        (self.tree / "secret.txt").write_text("x")
        self.refuses("secret.txt")


if __name__ == "__main__":
    unittest.main()
