#!/usr/bin/env python3
"""Tests for the sound builder (scripts/audio/build_sounds.py). Needs numpy, so run it on Blender's Python:

    /Applications/Blender.app/Contents/Resources/5.0/python/bin/python3.11 tests/tools/test_build_sounds.py
"""

import json
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/audio"))
import build_sounds as B  # noqa: E402

T = np.arange(B.RATE) / B.RATE


def tone(hz):
    return np.sin(2 * np.pi * hz * T)[:, None]


def level(x):
    return 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-12)


class Lowpass(unittest.TestCase):
    def test_keeps_the_body_and_drops_the_ring(self):
        self.assertAlmostEqual(level(B.lowpass(tone(500), 2500)), level(tone(500)), delta=0.1)
        self.assertLess(level(B.lowpass(tone(5500), 2500)), level(tone(5500)) - 40)


class CutForward(unittest.TestCase):
    def test_a_sound_cut_to_its_peak_starts_from_silence(self):
        """Or it clicks."""
        x = B.peak_at(tone(300) * np.linspace(0.3, 1, B.RATE)[:, None], 0.06)
        self.assertEqual(x[0, 0], 0.0)
        self.assertAlmostEqual(int(B.levels(x).argmax()) * B.STEP / B.RATE, 0.06, delta=0.011)


class Flesh(unittest.TestCase):
    def test_every_take_mixes_both_recordings_without_the_metal(self):
        takes = json.loads(B.RECIPE.read_text())["sets"]["blade_flesh"]["takes"]
        self.assertGreaterEqual(len(takes), 3)
        for layers in takes:
            by_pack = {layer["pack"]: layer for layer in layers}
            self.assertIn("freesound_411122", by_pack)
            self.assertLess(by_pack["freesound_504615"]["lowpass"], 4500)  # its ring is at 4.7 to 6.4 kHz


if __name__ == "__main__":
    unittest.main()
