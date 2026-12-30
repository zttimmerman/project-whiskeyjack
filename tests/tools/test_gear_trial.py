#!/usr/bin/env python3
"""Tests for the swappable-gear trial's rules (scripts/tools/trials/gear/pieces.py): what may be worn together, and which
skin each outfit leaves bare. Pure Python: python3 tests/tools/test_gear_trial.py"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "tools" / "trials" / "gear"))
import pieces as P  # noqa: E402


class GearRules(unittest.TestCase):
    def test_the_four_trial_outfits_are_allowed(self):
        self.assertEqual(4, len(P.OUTFITS))
        for name, worn in P.OUTFITS.items():
            self.assertEqual([], P.errors(worn), name)

    def test_one_piece_to_a_slot(self):
        self.assertIn("boots", " ".join(P.errors(["gambeson", "trousers", "greaves", "low_boots"])))

    def test_two_pieces_cant_fill_the_same_space(self):
        self.assertIn("forearm", " ".join(P.errors(["tunic", "trousers", "bracers"])))

    def test_a_belt_needs_a_chest_piece(self):
        self.assertIn("chest", " ".join(P.errors(["trousers", "belt"])))

    def test_only_the_skin_under_a_piece_is_hidden(self):
        self.assertEqual(set(P.REGIONS), P.bare([]))
        self.assertIn("forearms", P.bare(P.OUTFITS["tunic_low_boots"]))
        self.assertNotIn("forearms", P.bare(P.OUTFITS["gambeson_greaves"]))
        for worn in P.OUTFITS.values():
            self.assertTrue({"head", "fingers"} <= P.bare(worn))
            self.assertFalse({"torso", "legs", "feet"} & P.bare(worn))

    def test_every_allowed_set_is_found_once(self):
        found = P.allowed()
        self.assertEqual(len(found), len({frozenset(w) for w in found}))
        self.assertTrue(all(not P.errors(w) for w in found))
        self.assertIn(frozenset(P.OUTFITS["tunic_greaves"]), {frozenset(w) for w in found})


if __name__ == "__main__":
    unittest.main()
