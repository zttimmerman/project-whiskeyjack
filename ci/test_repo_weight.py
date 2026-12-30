#!/usr/bin/env python3
"""Tests for repo_weight.py. Run: python3 ci/test_repo_weight.py"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "repo_weight.py"


class RepoWeight(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.git("init", "-q", "-b", "main")
        self.commit("start")

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.root, env=self.env, check=True, capture_output=True)

    def commit(self, message):
        self.git("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "--allow-empty", "-m", message)

    def add(self, path, size):
        f = self.root / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(os.urandom(size))
        self.git("add", path)

    def run_it(self, mode):
        return subprocess.run([sys.executable, str(SCRIPT), mode], cwd=self.root, env=self.env, capture_output=True, text=True)

    def test_a_model_needs_a_brief(self):
        self.add("assets/meshes/crate.glb", 100)
        self.assertIn("no brief", self.run_it("--staged").stderr)
        self.add("assets/briefs/crate.yaml", 10)
        self.assertEqual(self.run_it("--staged").returncode, 0)

    def test_a_huge_picture_is_refused(self):
        self.add("docs/big.png", 5_000_001)
        self.assertIn("big.png is 5.0 MB", self.run_it("--staged").stderr)

    def test_scrap_in_unpushed_commits_is_refused(self):
        self.add("docs/trial.png", 1_500_000)
        self.commit("try")
        self.assertEqual(self.run_it("--push").returncode, 0)
        self.git("rm", "-q", "docs/trial.png")
        self.commit("tidy")
        self.assertIn("docs/trial.png", self.run_it("--push").stderr)

    def test_replaced_versions_count_as_scrap(self):
        for _ in range(3):
            self.add("docs/trial.png", 700_000)
            self.commit("again")
        self.assertIn("1.4 MB", self.run_it("--push").stderr)


if __name__ == "__main__":
    unittest.main()
