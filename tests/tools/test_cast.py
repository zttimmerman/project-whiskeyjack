#!/usr/bin/env python3
"""Tests for telling people apart (scripts/tools/cast.py): heights, and the check that no two shared-body characters read
as the same person. tests/fixtures/people/ holds the two pairs the user judged alike (2026-12-29), as they were,
the two women it called sisters later that day (_v2), and new/ their new briefs.
Pure Python: python3 tests/tools/test_cast.py"""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "tools")]
import cast  # noqa: E402
import pipeline as P  # noqa: E402
from pipeline import shared_body_catalog  # noqa: E402

JUDGED = ROOT / "tests" / "fixtures" / "people"
# As photographed: their heights weren't in the brief
HEIGHTS = {"test_smith": 1.81, "village_miller": 1.81, "test_shepherd": 1.64, "herb_seller": 1.68,
           "herb_seller_v2": 1.65, "test_alewife_v2": 1.73}

REDONE = {"test_smith", "village_miller", "test_shepherd", "herb_seller"}


def new_people():
    """The same four with new briefs, and four more: the second cast photographed for people-variety."""
    return [P.parse_brief_yaml(p.read_text(), p) for p in sorted((JUDGED / "new").glob("*.yaml"))]


def judged(name):
    path = JUDGED / f"{name}.yaml"
    return {**P.parse_brief_yaml(path.read_text(), path), "height": HEIGHTS[name]}


class Alike(unittest.TestCase):
    def test_the_pairs_the_user_judged_alike_fail(self):
        for one, other in (("test_smith", "village_miller"), ("test_shepherd", "herb_seller")):
            for new, old in ((one, other), (other, one)):
                errors = cast.errors(judged(new), [judged(old)])
                self.assertTrue(errors, f"{new} passed beside {old}")
                self.assertIn(old, errors[0])

    def test_the_same_people_with_new_briefs_pass(self):
        people = new_people() + cast.committed()
        self.assertEqual({b["asset_id"] for b in new_people()} & REDONE, REDONE)
        for person in new_people():
            self.assertEqual(cast.errors(person, people), [], person["asset_id"])

    def test_two_heads_with_the_same_features_are_sisters(self):
        """The user on people-variety's last photos: the alewife and the herb seller need "different noses or other
        differentiators", not only a wider and a narrower face."""
        sisters = [judged(name) for name in ("herb_seller_v2", "test_alewife_v2")]
        errors = cast.errors(sisters[0], [sisters[1]])
        self.assertIn("features", errors[0])
        self.assertIn("face nose", errors[0])

    def test_every_feature_is_a_face_setting(self):
        self.assertLessEqual(set(cast.FEATURES), set(cast.FACE))
        self.assertFalse({"length", "jaw", "cheeks", "chin", "forehead", "ears"} & set(cast.FEATURES))

    def test_the_failure_says_what_to_change(self):
        message = " ".join(cast.errors(judged("test_smith"), [judged("village_miller")]))
        self.assertIn("face length", message)
        self.assertIn("beard", message)

    def test_colours_alone_never_tell_two_people_apart(self):
        smith = judged("test_smith")
        other = copy.deepcopy(smith)
        other["asset_id"] = "other"
        other["face"].update(skin="dark", eye_color="green", scar="cheek_left")
        for p in other["parts"]:
            for key in ("cloth", "leather", "metal", "dye"):
                if key in p:
                    p[key] = "grey_hair" if key == "dye" else "olive"
        self.assertTrue(cast.errors(other, [smith]))

    def test_a_mirrored_parting_is_no_other_style(self):
        man = next(b for b in new_people() if any(p["part"] == "hair_parted" for p in b["parts"]))
        twin = copy.deepcopy(man)
        next(p for p in twin["parts"] if p["part"] == "hair_parted")["part"] = "hair_parted_mirrored"
        self.assertEqual(cast.person(twin)["hair"], cast.person(man)["hair"])
        self.assertTrue(cast.errors({**twin, "asset_id": "twin"}, [man]))

    def test_many_slight_differences_are_not_a_person(self):
        smith = judged("test_smith")
        other = copy.deepcopy(smith)
        other["asset_id"] = "other"
        other["face"] = {k: v - 0.25 if isinstance(v, float) else v for k, v in smith["face"].items()}
        self.assertTrue(cast.errors(other, [smith]))

    def test_every_face_setting_is_weighed(self):
        self.assertEqual(set(cast.FACE), set(shared_body_catalog.FACE_SHAPES))

    def test_another_head_and_figure_make_another_person(self):
        smith = judged("test_smith")
        other = copy.deepcopy(smith)
        other.update(asset_id="other", height=1.68, build=-0.3)
        other["face"] = {"age": 0.5, "head": "wedge", "chin": -0.6, "ears": 0.8}
        self.assertEqual(cast.errors(other, [smith]), [])

    def test_men_and_women_are_never_confused(self):
        self.assertEqual(cast.errors(judged("test_smith"), [judged("herb_seller")]), [])

    def test_a_robe_hides_the_tunic_under_it(self):
        brief = judged("test_shepherd")
        brief["parts"].append({"part": "f_robe", "cloth": "oak", "mantle": "peat"})
        self.assertEqual(cast.person(brief)["colours"]["top"], "oak")

    def test_a_variant_of_the_same_person_is_not_compared(self):
        smith = judged("test_smith")
        self.assertEqual(cast.errors({**smith, "asset_id": "smith_detail", "same_person_as": "test_smith"}, [smith]), [])
        self.assertEqual(cast.errors(smith, [{**smith, "asset_id": "smith_detail", "same_person_as": "test_smith"}]), [])

    def test_nobody_is_compared_with_themselves(self):
        self.assertEqual(cast.errors(judged("test_smith"), [judged("test_smith")]), [])

    def test_the_committed_cast_tell_apart(self):
        people = cast.committed()
        self.assertGreaterEqual(len(people), 2)
        for person in people:
            self.assertEqual(cast.errors(person, people), [], person["asset_id"])


class Heights(unittest.TestCase):
    def test_scale_is_the_height_over_the_bodys_own(self):
        self.assertAlmostEqual(cast.scale({"skeleton": "assets/shared_body/male_skeleton.glb", "height": 1.81}), 1.0, 3)
        self.assertAlmostEqual(cast.scale({"skeleton": "assets/shared_body/female_skeleton.glb", "height": 1.68}), 0.951, 3)

    def test_every_scene_shows_them_at_their_height(self):
        for person in cast.committed():
            self.assertEqual(cast.scene_errors(person), [])

    def test_a_scene_at_another_size_is_named(self):
        text = """[ext_resource type="PackedScene" path="res://assets/meshes/demo.glb" id="2_m"]

[node name="Model" parent="." instance=ExtResource("2_m")]
transform = Transform3D(-0.67, 0, 0.67, 0, 0.95, 0, -0.67, 0, -0.67, 0, -1, 0)

[node name="Plain" parent="." instance=ExtResource("2_m")]
"""
        self.assertEqual([round(s, 2) for s in cast.sizes_in_scene(text, "demo")], [0.95, 1.0])


if __name__ == "__main__":
    unittest.main()
