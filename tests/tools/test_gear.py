#!/usr/bin/env python3
"""Tests for the hero's gear (scripts/gear/): the rules for what may be worn together, the briefs of the pieces, and the
committed measurements of every outfit (stretch, clipping, triangles). Pure Python: python3 tests/tools/test_gear.py"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "gear")]
import gear_catalog as G  # noqa: E402
import pipeline  # noqa: E402

PIECES = {
    "gear_coat": {"slot": "chest", "hides": ["torso", "upper_arms"]},
    "gear_shirt": {"slot": "chest", "hides": ["torso"]},
    "gear_breeches": {"slot": "legs", "hides": ["legs"]},
    "gear_shoes": {"slot": "boots", "hides": ["feet"]},
    "gear_strap": {"slot": "belt", "hides": []},
}


class GearRules(unittest.TestCase):
    def test_the_slots_are_the_ones_decided(self):
        self.assertEqual(["weapon", "helmet", "chest", "legs", "boots", "belt", "off_hand"], G.SLOTS)

    def test_one_piece_to_a_slot(self):
        self.assertIn("chest", " ".join(G.errors(["gear_coat", "gear_shirt"], PIECES)))

    def test_a_belt_needs_a_chest_piece(self):
        self.assertIn("chest", " ".join(G.errors(["gear_breeches", "gear_strap"], PIECES)))
        self.assertEqual([], G.errors(["gear_shirt", "gear_strap"], PIECES))

    def test_only_the_skin_under_a_piece_is_hidden(self):
        self.assertEqual(set(G.REGIONS), G.bare([], PIECES))
        self.assertEqual(set(G.REGIONS) - {"torso", "feet"}, G.bare(["gear_shirt", "gear_shoes"], PIECES))

    def test_a_standing_collar_swaps_his_neck_for_the_slim_one(self):
        pieces = {**PIECES, "gear_collared": {"slot": "chest", "hides": ["neck", "torso"], "shows": ["collar_neck"]}}
        self.assertNotIn("collar_neck", G.bare([], pieces))
        self.assertNotIn("collar_neck", G.bare(["gear_coat"], pieces))
        shown = G.bare(["gear_collared"], pieces)
        self.assertIn("collar_neck", shown)
        self.assertNotIn("neck", shown)

    def test_every_allowed_set_is_found_once(self):
        found = G.allowed(PIECES)
        self.assertEqual(len(found), len({frozenset(w) for w in found}))
        # none, coat or shirt, then a belt or none: 1 + 2 x 2; with or without breeches, and shoes
        self.assertEqual(5 * 2 * 2, len(found))

    def test_the_outfits_to_check_fill_every_slot_that_has_a_piece(self):
        self.assertEqual({frozenset(["gear_coat", "gear_breeches", "gear_shoes", "gear_strap"]),
                          frozenset(["gear_shirt", "gear_breeches", "gear_shoes", "gear_strap"])},
                         {frozenset(w) for w in G.full_outfits(PIECES)})


class GearBriefs(unittest.TestCase):
    def brief(self, **changes):
        b = {"slot": "belt", "hides": [], "parts": [{"part": "belt", "keep": 0.5, "leather": "leather"}], "type": "character",
             "skeleton": "assets/shared_body/male_skeleton.glb", "bone_map": "x", "socket_map": "x", "library": "x", "animations": ["idle"]}
        return {**b, **changes}

    def test_a_good_brief_passes(self):
        self.assertEqual([], G.brief_errors(self.brief()))

    def test_a_wrong_slot_region_or_part_is_named(self):
        self.assertIn("tail", " ".join(G.brief_errors(self.brief(slot="tail"))))
        self.assertIn("tail", " ".join(G.brief_errors(self.brief(hides=["tail"]))))
        self.assertIn("tail", " ".join(G.brief_errors(self.brief(parts=[{"part": "tail"}]))))

    def test_a_stand_in_needs_the_region_it_stands_in_for_hidden(self):
        self.assertEqual([], G.brief_errors(self.brief(hides=["neck"], shows=["collar_neck"])))
        self.assertIn("neck", " ".join(G.brief_errors(self.brief(shows=["collar_neck"]))))
        self.assertIn("tail", " ".join(G.brief_errors(self.brief(shows=["tail"]))))

    def test_the_weapon_slot_isnt_for_clothes(self):
        self.assertIn("weapon", " ".join(G.brief_errors(self.brief(slot="weapon"))))

    def test_the_committed_list_of_pieces_matches_the_briefs(self):
        self.assertEqual([], pipeline.gear_list_errors())


class CommittedOutfits(unittest.TestCase):
    """Every outfit he can be fully dressed in, as last measured (scripts/gear/gear.py check)."""

    def test_the_measurements_are_of_the_committed_pieces_and_inside_the_limits(self):
        self.assertEqual([], pipeline.gear_outfit_errors())

    def test_a_measurement_over_a_limit_fails(self):
        report = json.loads(G.OUTFITS.read_text())
        name = next(iter(report["outfits"]))
        report["outfits"][name]["dodge_roll"]["cloth"] = 9.0
        self.assertIn("dodge_roll", " ".join(G.outfit_errors(report, G.load_pieces(), 1.15, 20000)))
        report = json.loads(G.OUTFITS.read_text())
        report["outfits"][name]["dodge_roll"]["stretch"] = 1.4
        self.assertIn("stretch", " ".join(G.outfit_errors(report, G.load_pieces(), 1.15, 20000)))
        self.assertIn("triangles", " ".join(G.outfit_errors(json.loads(G.OUTFITS.read_text()), G.load_pieces(), 1.15, 9000)))

    def test_a_known_miss_may_not_get_worse_or_outlive_its_fix(self):
        report = json.loads(G.OUTFITS.read_text())
        name = next(iter(report["outfits"]))
        for measured, said in ((9.0, ""), (9.5, "worse than the known miss"), (0.0, "drop it")):
            report["outfits"][name]["dodge_roll"]["cloth"] = measured
            errors = G.outfit_errors(report, {n: p for n, p in G.load_pieces().items()}, 1.15, 20000, {name: {"dodge_roll": {"cloth": 9.0}}})
            found = [e for e in errors if e.startswith(f"{name}: cloth in dodge_roll")]
            self.assertEqual(bool(said), bool(found))
            self.assertIn(said, " ".join(found))

    def test_an_outfit_nobody_measured_fails(self):
        report = json.loads(G.OUTFITS.read_text())
        report["outfits"].pop(next(iter(report["outfits"])))
        self.assertIn("never measured", " ".join(G.outfit_errors(report, G.load_pieces(), 1.15, 20000)))


if __name__ == "__main__":
    unittest.main()
