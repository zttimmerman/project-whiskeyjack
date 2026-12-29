#!/usr/bin/env python3
"""Tests for scripts/review/photo_page.py, the page the user compares photos on."""

import pathlib
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "scripts" / "review"))
import photo_page as pp  # noqa: E402


def png(w, h, salt):
    return b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", w, h) + salt


class PhotoPage(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = pathlib.Path(tmp.name)
        for name in ("script_back", "live_back", "script_front", "live_front"):
            (self.dir / f"{name}.png").write_bytes(png(8, 6, name.encode()))
        self.spec = {
            "title": "Helmets", "question": "Which <one>?", "blind": True,
            "options": [{"id": "script", "label": "Made by script"}, {"id": "live", "label": "Made in Blender"}],
            "views": [{"id": v, "label": v.title(), "images": {o: f"{o}_{v}.png" for o in ("script", "live")}}
                      for v in ("back", "front")],
            "known_flaws": {"script": ["thin crest"], "live": []},
        }

    def build(self, name="out"):
        pp.build(self.spec, self.dir, self.dir / name)
        return self.dir / name

    def test_blind_page_never_names_a_method(self):
        out = self.build()
        text = (out / "index.html").read_text()
        for secret in ("Made by", "Made in", "script_", "live_"):
            self.assertNotIn(secret, text)
        self.assertEqual(sorted(p.name for p in out.iterdir()),
                         ["back-1.png", "back-2.png", "front-1.png", "front-2.png", "index.html"])
        self.assertTrue((self.dir / "out.key.json").is_file())

    def test_the_key_matches_the_photos(self):
        import json
        out = self.build()
        key = json.loads((self.dir / "out.key.json").read_text())
        for i, shown in enumerate(("Option A", "Option B")):
            source = self.dir / f"{key[shown]['id']}_back.png"
            self.assertEqual((out / f"back-{i + 1}.png").read_bytes(), source.read_bytes())

    def test_same_spec_same_page(self):
        self.assertEqual((self.build("one") / "index.html").read_bytes(), (self.build("two") / "index.html").read_bytes())

    def test_labels_show_when_not_blind_and_text_is_escaped(self):
        self.spec["blind"] = False
        text = (self.build() / "index.html").read_text()
        self.assertIn("Made by script", text)
        self.assertIn("Which &lt;one&gt;?", text)
        self.assertFalse((self.dir / "out.key.json").exists())

    def refused(self, words):
        with self.assertRaisesRegex(pp.SpecError, words):
            self.build()
        self.assertFalse((self.dir / "out").exists())

    def test_refuses_a_missing_view(self):
        del self.spec["views"][0]["images"]["live"]
        self.refused("one photo of every option")

    def test_refuses_photos_of_different_sizes(self):
        (self.dir / "live_back.png").write_bytes(png(9, 6, b"x"))
        self.refused("different sizes")

    def test_refuses_facts_on_a_blind_page(self):
        self.spec["facts"] = [{"label": "Rounds", "values": {"script": 3, "live": 9}}]
        self.refused("blind")

    def test_refuses_missing_flaws(self):
        del self.spec["known_flaws"]["live"]
        self.refused("known_flaws")

    def test_refuses_an_existing_folder(self):
        self.build()
        with self.assertRaisesRegex(pp.SpecError, "already exists"):
            self.build()


if __name__ == "__main__":
    unittest.main()
