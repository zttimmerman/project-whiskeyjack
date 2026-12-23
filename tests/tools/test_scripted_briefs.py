#!/usr/bin/env python3
"""Tests for scripted assets in the pipeline (brief `source: scripted`): the brief's rules, and that every committed one
passes the numeric checks, joins its neighbours and was built from the committed generators.
Pure Python: python3 tests/tools/test_scripted_briefs.py"""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "scripted_props")]
import check  # noqa: E402
import pipeline as P  # noqa: E402

GOOD = """asset_id: demo
type: prop
source: scripted
generator: wall
variant: plain
seed: 3
brief: "A wall."
triangle_budget: 1320
atlas: stone
texture_size: 256
size_m: [4.0, 4.0, 1.0]
size_tolerance_m: 0.06
pivot: base
palette: [Wet Slate]
"""


class ScriptedBriefs(unittest.TestCase):
    def load(self, text):
        with tempfile.TemporaryDirectory(dir=ROOT / "assets" / "briefs") as d:
            (Path(d) / "demo.yaml").write_text(text)
            keep, P.BRIEFS = P.BRIEFS, Path(d)
            try:
                return P.load_brief("demo")
            finally:
                P.BRIEFS = keep

    def assert_rejects(self, text, why):
        with self.assertRaises(P.PipelineError) as e:
            self.load(text)
        self.assertIn(why, str(e.exception))

    def test_complete_brief_loads(self):
        self.assertTrue(P.is_scripted(self.load(GOOD)))

    def test_needs_a_known_generator(self):
        self.assert_rejects(GOOD.replace("generator: wall", "generator: cathedral"), "generator")

    def test_needs_a_seed_and_a_size(self):
        self.assert_rejects(GOOD.replace("seed: 3\n", ""), "seed")
        self.assert_rejects(GOOD.replace("[4.0, 4.0, 1.0]", "[4.0, 4.0]"), "size_m")

    def test_takes_no_generation_or_download_fields(self):
        self.assert_rejects(GOOD + "face_limit: 1000\n", "face_limit")
        self.assert_rejects(GOOD + "source_file: .downloads/x/y.glb\n", "source_file")


class CommittedPieces(unittest.TestCase):
    briefs = [b for b in (P.load_brief(p.stem) for p in sorted(P.BRIEFS.glob("*.yaml"))) if b.get("source") == "scripted"]

    def test_there_is_a_set(self):
        self.assertGreaterEqual(len(self.briefs), 18)

    def test_every_piece_passes_its_checks(self):
        for b in self.briefs:
            with self.subTest(b["asset_id"]):
                self.assertEqual(P.scripted_errors(b, P.load_manifest(b["asset_id"])), [])

    def test_pieces_that_join_share_one_edge(self):
        self.assertEqual(check.join_errors(self.briefs), [])


if __name__ == "__main__":
    unittest.main()
