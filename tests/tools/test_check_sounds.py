#!/usr/bin/env python3
"""Tests for the sound rules (ci/check_sounds.py): every file recorded, CC0, unchanged, and inside its kind's limits.

    python3 tests/tools/test_check_sounds.py
"""

import copy
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ci"))
import check_sounds  # noqa: E402

DATA = b"OggS pretend"
PACK = {"title": "Grunts", "author": "Someone", "license": "CC0-1.0", "source_url": "https://example.org/grunts.zip",
        "homepage": "https://example.org/grunts", "read": "2026-12-31",
        "archive": {"file": ".downloads/grunts/grunts.zip", "sha256": "0" * 64}}
SOUND = {"kind": "voice", "from": [{"pack": "grunts", "file": "a.wav"}], "sha256": hashlib.sha256(DATA).hexdigest(),
         "loudness": check_sounds.KINDS["voice"]["loudness"], "peak": -3.0, "seconds": 0.5}


class SoundRules(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        (self.dir / "grunt_1.ogg").write_bytes(DATA)
        self.sources = {"packs": {"grunts": copy.deepcopy(PACK)}, "sounds": {"grunt_1.ogg": copy.deepcopy(SOUND)}}

    def tearDown(self):
        self.tmp.cleanup()

    def errors(self):
        return check_sounds.errors(self.sources, self.dir)

    def assertFails(self, text):
        errs = self.errors()
        self.assertTrue(any(text in e for e in errs), errs)

    def test_a_recorded_sound_passes(self):
        self.assertEqual(self.errors(), [])

    def test_an_unrecorded_file_fails(self):
        (self.dir / "found_somewhere.wav").write_bytes(DATA)
        self.assertFails("found_somewhere.wav")

    def test_a_missing_file_fails(self):
        (self.dir / "grunt_1.ogg").unlink()
        self.assertFails("grunt_1.ogg")

    def test_a_file_changed_by_hand_fails(self):
        (self.dir / "grunt_1.ogg").write_bytes(DATA + b"!")
        self.assertFails("rebuild")

    def test_only_cc0(self):
        self.sources["packs"]["grunts"]["license"] = "CC-BY-SA-4.0"
        self.assertFails("CC-BY-SA-4.0")

    def test_a_pack_needs_its_provenance(self):
        for key in ("author", "homepage", "source_url", "read", "archive"):
            with self.subTest(key):
                self.sources["packs"]["grunts"] = {k: v for k, v in PACK.items() if k != key}
                self.assertFails(key)

    def test_an_unknown_pack_fails(self):
        self.sources["sounds"]["grunt_1.ogg"]["from"][0]["pack"] = "elsewhere"
        self.assertFails("elsewhere")

    def test_too_loud_or_clipping_fails(self):
        self.sources["sounds"]["grunt_1.ogg"]["loudness"] += check_sounds.LOUDER + 1
        self.assertFails("loud")
        self.sources["sounds"]["grunt_1.ogg"] = dict(SOUND, peak=0.2)
        self.assertFails("peak")

    def test_too_quiet_passes_only_at_the_peak_limit(self):
        """A short sharp sound reaches the peak limit before the loudness target."""
        quiet = SOUND["loudness"] - check_sounds.QUIETER - 1
        self.sources["sounds"]["grunt_1.ogg"] = dict(SOUND, loudness=quiet)
        self.assertFails("quiet")
        self.sources["sounds"]["grunt_1.ogg"] = dict(SOUND, loudness=quiet, peak=-1.5)
        self.assertEqual(self.errors(), [])

    def test_the_repository_passes(self):
        self.assertEqual(check_sounds.main([]), 0)


if __name__ == "__main__":
    unittest.main()
