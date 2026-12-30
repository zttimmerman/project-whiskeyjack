#!/usr/bin/env python3
"""Tests for characters assembled from the shared body (brief `source: shared_body`): the brief's rules, and that every
committed one keeps the limits its build measured and was built from the committed scripts.
Pure Python: python3 tests/tools/test_shared_body_briefs.py"""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import pipeline as P  # noqa: E402
from pipeline import shared_body_catalog  # noqa: E402

GOOD = """asset_id: demo
type: character
source: shared_body
brief: "A soldier."
triangle_budget: 15000
texture_size: 1024
target_size_m: 1.8
skeleton: assets/shared_body/male_skeleton.glb
bone_map: data/rigs/quaternius_bone_map.tres
socket_map: data/rigs/player_sockets.tres
library: data/animations/player_library.tres
animations: [idle, run]
palette: [Garrison Teal]
height: 1.8
parts:
  - {part: head, keep: 0.9}
  - {part: ranger_vest, keep: 0.9, cloth: teal}
"""


class SharedBodyBriefs(unittest.TestCase):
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
        self.assertTrue(P.is_shared_body(self.load(GOOD)))

    def test_parts_come_from_the_catalog(self):
        self.assert_rejects(GOOD.replace("part: ranger_vest", "part: mystery_vest"), "mystery_vest")

    def test_dyes_are_known(self):
        self.assert_rejects(GOOD.replace("cloth: teal", "cloth: magenta"), "magenta")

    def test_a_part_appears_once(self):
        self.assert_rejects(GOOD + "  - {part: head}\n", "twice")

    def test_keep_is_a_share(self):
        self.assert_rejects(GOOD.replace("keep: 0.9, cloth", "keep: 3, cloth"), "keep")

    def test_characters_only(self):
        self.assert_rejects(GOOD.replace("type: character", "type: prop"), "characters")

    def test_generation_fields_are_rejected(self):
        self.assert_rejects(GOOD + "face_limit: 5000\n", "face_limit")

    def test_parts_fit_the_skeleton(self):
        self.assert_rejects(GOOD.replace("part: ranger_vest", "part: f_hood"), "f_hood")

    def test_the_skeleton_is_a_locked_one(self):
        self.assert_rejects(GOOD.replace("male_skeleton", "other_skeleton"), "other_skeleton")

    def test_a_female_character_loads(self):
        text = GOOD.replace("male_skeleton", "female_skeleton").replace("part: head", "part: f_head").replace("ranger_vest", "f_hood")
        self.assertTrue(P.is_shared_body(self.load(text)))

    ROBED = """  - {part: f_sleeves, cloth: peat}
  - {part: f_hood, cloth: peat}
  - {part: f_loose_tunic, cloth: oak}
  - {part: f_loose_trousers, cloth: peat}
  - {part: f_boots, cloth: peat}
  - {part: f_robe, cloth: oak, mantle: peat}
"""

    def test_a_generated_robe_loads_over_what_it_is_fitted_to(self):
        text = GOOD.replace("male_skeleton", "female_skeleton").split("parts:")[0] + "parts:\n" + self.ROBED
        brief = self.load(text)
        plain = [p for p in brief["parts"] if p["part"] != "f_robe"]
        self.assertEqual(shared_body_catalog.files_used(brief["parts"]), shared_body_catalog.files_used(plain))
        self.assert_rejects(text.replace("  - {part: f_boots, cloth: peat}\n", ""), "f_boots")

    def test_a_generated_robe_fits_one_body(self):
        self.assert_rejects(GOOD + "  - {part: f_robe}\n", "f_robe")

    MANS = """  - {part: ranger_sleeves, cloth: peat}
  - {part: peasant_tunic, cloth: oak}
  - {part: peasant_trousers, cloth: peat}
  - {part: peasant_boots, cloth: peat}
  - {part: wool_sleeves, cloth: peat}
"""

    def robed(self, settings=""):
        return GOOD.split("  - {part: ranger_vest")[0] + self.MANS + f"  - {{part: robe, cloth: oak{settings}}}\n"

    def test_an_apron_goes_over_a_mans_clothes_or_a_womans(self):
        plain = GOOD.split("  - {part: ranger_vest")[0] + self.MANS
        apron = self.load(plain + "  - {part: apron, cloth: linen, cord: oak, length: 0.5, folds: 1, flour: 0.7, bib: false}\n")["parts"][-1]
        self.assertEqual((apron["flour"], apron["bib"]), (0.7, False))
        self.assertEqual(shared_body_catalog.PARTS["f_apron"]["body"], "female")
        self.assert_rejects(plain + "  - {part: apron, flour: 2}\n", "flour")
        self.assert_rejects(plain + "  - {part: apron, bib: 1}\n", "true or false")
        self.assertTrue(self.load(plain + "  - {part: apron, loose: true}\n")["parts"][-1]["loose"])
        self.assert_rejects(plain + "  - {part: apron, mantle: peat, patches: [left]}\n", "patches")
        self.assert_rejects(self.robed(", flour: 0.5"), "flour")
        self.assert_rejects(GOOD + "  - {part: apron}\n", "peasant_tunic")

    def test_a_cloak_and_what_hangs_at_the_belt_go_over_a_mans_clothes_or_a_womans(self):
        plain = GOOD.split("  - {part: ranger_vest")[0] + self.MANS
        cloak = "  - {part: cloak, cloth: olive, metal: iron, length: 0.5, width: -1, folds: 1, wear: 0.8}\n"
        goods = "  - {part: belt_pouch, leather: leather, side: left}\n  - {part: herb_bundles, side: right}\n"
        self.assertEqual(self.load(plain + cloak + goods)["parts"][-2]["side"], "left")
        self.load(plain + goods)  # each on its own
        self.load(plain + cloak)
        self.load(plain + "  - {part: herb_bundles}\n")
        for name in ("f_cloak", "f_belt_pouch", "f_herb_bundles"):
            self.assertEqual(shared_body_catalog.PARTS[name]["body"], "female")
        self.assert_rejects(plain + "  - {part: cloak, length: 2}\n", "length")
        self.assert_rejects(plain + "  - {part: cloak, flour: 0.5}\n", "flour")
        self.assert_rejects(plain + "  - {part: cloak, side: left}\n", "side")
        self.assert_rejects(plain + "  - {part: belt_pouch, side: front}\n", "side")
        self.assert_rejects(plain + "  - {part: belt_pouch, side: left}\n  - {part: herb_bundles}\n", "same side")
        self.assert_rejects(GOOD + "  - {part: cloak}\n", "peasant_tunic")

    def test_a_cloak_never_goes_with_a_robe_or_a_hood(self):
        self.assert_rejects(self.robed() + "  - {part: cloak}\n", "robe")
        hooded = self.robed().split("  - {part: robe")[0] + "  - {part: ranger_hood}\n  - {part: cloak}\n"
        self.assert_rejects(hooded, "hood")

    def test_a_man_wears_the_robe_too_with_or_without_a_hood(self):
        self.load(self.robed())
        self.load(self.robed().replace("  - {part: wool", "  - {part: ranger_hood, cloth: peat}\n  - {part: wool"))
        self.assert_rejects(self.robed().replace("  - {part: peasant_boots, cloth: peat}\n", ""), "peasant_boots")

    def test_a_garment_takes_settings(self):
        text = ", mantle: olive, cord: leather, length: -0.5, width: 1, folds: -1, wear: 0, patches: [back_left, right], stitched: false"
        robe = self.load(self.robed(text))["parts"][-1]
        self.assertEqual(robe["patches"], ["back_left", "right"])
        self.load(self.robed(", patches: []"))

    def test_a_garments_settings_are_bounded_and_say_what_they_do(self):
        for name, value, why in (("length", "1.2", "ankle"), ("length", "long", "ankle"), ("width", "-2", "narrow"),
                                 ("folds", "true", "folds"), ("wear", "-0.1", "new"), ("wear", "1.5", "new"),
                                 ("stitched", "1", "true or false"), ("cord", "magenta", "magenta")):
            self.assert_rejects(self.robed(f", {name}: {value}"), why)

    def test_patches_are_known_spots_once_each(self):
        self.assert_rejects(self.robed(", patches: [elbow]"), "back_left")
        self.assert_rejects(self.robed(", patches: [right, right]"), "twice")
        self.assert_rejects(self.robed(", patches: 2"), "[")

    def test_only_a_garment_that_has_a_setting_takes_it(self):
        self.assert_rejects(GOOD.replace("cloth: teal", "cloth: teal, length: 0.5"), "length")
        self.assert_rejects(self.robed().replace("{part: wool_sleeves", "{part: wool_sleeves, folds: 1"), "wool_sleeves")

    def test_a_face_loads(self):
        text = GOOD + "face: {head: craggy, age: 0.5, jaw: 1, nose: -1, skin: fair, scar: cheek_left}\nbuild: -0.5\n"
        self.assertEqual(self.load(text)["face"]["age"], 0.5)

    def test_face_settings_are_known(self):
        self.assert_rejects(GOOD + "face: {teeth: 0.5}\n", "teeth")
        self.assert_rejects(GOOD + "face: {head: melon}\n", "melon")
        self.assert_rejects(GOOD + "face: {eyeshadow: heavy}\n", "eyeshadow")
        self.assert_rejects(GOOD + "face: {skin: green}\n", "green")
        self.assert_rejects(GOOD + "face: {scar: knee}\n", "knee")

    def test_face_settings_are_bounded(self):
        for name in shared_body_catalog.FACE_SHAPES:
            self.load(GOOD + f"face: {{{name}: -1}}\n")
            for value in ("1.01", "-1.01", "true", "wide"):
                self.assert_rejects(GOOD + f"face: {{{name}: {value}}}\n", name)
        for value in ("-0.1", "1.1", "old"):
            self.assert_rejects(GOOD + f"face: {{age: {value}}}\n", "age")

    def test_build_is_bounded(self):
        for value in ("1.5", "-1.5", "heavy"):
            self.assert_rejects(GOOD + f"build: {value}\n", "build")

    def test_grounded_is_a_switch(self):
        self.assertIs(self.load(GOOD + "grounded: false\n")["grounded"], False)
        self.assert_rejects(GOOD + "grounded: a bit\n", "grounded")

    def test_painted_hair_is_a_switch_nobody_has_off(self):
        self.assert_rejects(GOOD + "painted_hair: a bit\n", "painted_hair")
        self.assertIs(self.load(GOOD + "painted_hair: false\n")["painted_hair"], False)
        for person in ("line_soldier", "line_soldier_detail", "keeper_idrenna"):
            self.assertNotIn("painted_hair", P.load_brief(person))

    def test_everyone_is_grounded_and_the_player_is_in_his_twenties(self):
        for name in ("line_soldier", "line_soldier_detail"):
            person = P.load_brief(name)
            self.assertNotIn("grounded", person)
            self.assertAlmostEqual(20 + 60 * person["face"]["age"], 25, delta=2)
        self.assertNotIn("grounded", P.load_brief("keeper_idrenna"))

    def test_a_height_is_needed_and_bounded_by_body(self):
        self.assert_rejects(GOOD.replace("height: 1.8\n", ""), "height")
        for value in ("1.5", "2.1", "tall"):
            self.assert_rejects(GOOD.replace("height: 1.8", f"height: {value}"), "height")

    def test_linen_is_for_the_living(self):
        """Decided 2026-12-29: a pale shape under a hood, or on the old, reads as a skeleton from a distance."""
        tunic = GOOD.replace("part: ranger_vest, keep: 0.9, cloth: teal", "part: peasant_tunic, cloth: linen")
        self.load(tunic + "face: {age: 0.5}\n")
        self.assert_rejects(tunic + "face: {age: 0.7}\n", "skeleton")
        self.assert_rejects(tunic + "  - {part: ranger_hood, cloth: peat, leather: peat}\n", "skeleton")
        self.assert_rejects(GOOD + "  - {part: ranger_hood, cloth: linen, leather: peat}\n", "skeleton")

    def test_a_face_needs_a_head(self):
        self.assert_rejects(GOOD.replace("part: head", "part: hands") + "face: {jaw: 1}\n", "head")

    def test_a_face_is_a_mapping(self):
        self.assert_rejects(GOOD + "face: old\n", "face")

    def test_eye_colour_is_known(self):
        self.load(GOOD + "face: {eye_color: grey}\n")
        self.assert_rejects(GOOD + "face: {eye_color: violet}\n", "violet")

    def test_cloth_dyes_the_main_colour_of_every_garment(self):
        main = {"peasant_tunic": "metal", "peasant_cuffs": "leather", "peasant_trousers": "leather",
                "f_loose_tunic": "metal", "f_loose_trousers": "leather"}  # how the pack paints them, by area
        for name, part in shared_body_catalog.PARTS.items():
            if part["kind"] == "soft":
                self.assertEqual(shared_body_catalog.dye_order(name, main.get(name, "cloth"))[0], "cloth", name)

    def test_a_comment_after_an_inline_part_says_what_to_do(self):
        self.assert_rejects(GOOD.replace("keep: 0.9}\n", "keep: 0.9}  # his face\n", 1), "own line")

    def test_every_committed_character_is_current_and_within_its_limits(self):
        found = [b for b in (P.load_brief(p.stem) for p in sorted(P.BRIEFS.glob("*.yaml"))) if P.is_shared_body(b)]
        self.assertTrue(found, "no shared-body character committed")
        for brief in found:
            with self.subTest(brief["asset_id"]):
                self.assertEqual(P.shared_body_errors(brief, P.load_manifest(brief["asset_id"])), [])


class KeeperRobe(unittest.TestCase):
    """docs/backlog/keeper-robe.md, measured by the build in every frame of her clips and kept in her manifest."""

    def setUp(self):
        manifest = P.load_manifest("keeper_idrenna")["stages"]["clean"]
        self.report = manifest["report"]
        self.robe = self.report["garments"]["f_robe"]

    def test_no_leg_comes_through_the_skirt(self):
        for clip, cm in self.robe["leg_through_cm"].items():
            self.assertLessEqual(cm, 1.0, clip)

    def test_the_back_hem_does_not_kick_up_in_the_walk(self):
        # The two trial robes rose 16 and 17 cm, stiffly; a lifting heel pushes even loose cloth up some of that
        self.assertLessEqual(self.robe["back_hem_rises_cm"]["walk"], 12.0)

    def test_no_skin_shows_between_hood_and_shoulder_layer(self):
        for clip, cm in self.robe["bare_neck_cm"].items():
            self.assertLessEqual(cm, 1.0, clip)

    def test_her_robes_own_look_is_in_her_brief(self):
        robe = next(p for p in P.load_brief("keeper_idrenna")["parts"] if p["part"] == "f_robe")
        self.assertEqual((robe["patches"], robe["wear"], robe["loose"]), (["back_left", "right"], 1, True))

    def test_the_folds_stand_out(self):
        self.assertGreaterEqual(self.robe["fold_depth_cm"], 2.0)

    def test_her_sleeves_are_cloth_and_slimmer_than_the_packs(self):
        self.assertLess(self.report["garments"]["f_wool_sleeves"]["widest_cm"], 12.5)  # the pack's shoulder is 14


if __name__ == "__main__":
    unittest.main()
