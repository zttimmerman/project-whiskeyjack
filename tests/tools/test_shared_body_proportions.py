#!/usr/bin/env python3
"""Tests that a head stays a human one (scripts/shared_body/proportions.py). The eight people of people-variety's first
photos were judged by the user on 2026-12-29: the miller's cheeks "too rhombus like", the ploughman's head "too narrow", the
smith, carter and weaver "well proportioned". Needs numpy (apt python3-numpy, or Blender's Python):
python3 tests/tools/test_shared_body_proportions.py"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts" / "shared_body"), str(ROOT / "scripts")]
import catalog  # noqa: E402
import pipeline as P  # noqa: E402
import proportions  # noqa: E402

PEOPLE = ROOT / "tests" / "fixtures" / "people"
WELL_PROPORTIONED = ("test_smith", "test_carter", "test_weaver")
FROM_THE_NOSE = ("nose_length", "nose_width", "nose_depth", "face_length", "chin_height", "ear_height")  # its root is the face's top


def brief(path):
    return P.parse_brief_yaml(path.read_text(), path)


class Judged(unittest.TestCase):
    """As they were built then (the heads have been softened since)."""

    def outside(self, name):
        head = json.loads((PEOPLE / "first_eight_measured.json").read_text())[name]
        return {what for what, *_ in proportions.outside(head["measured"], head["body"])}

    def test_the_miller_fails_on_his_cheeks(self):
        self.assertLessEqual({"jowls", "cheek"}, self.outside("village_miller"))

    def test_the_ploughman_fails_on_his_narrow_head(self):
        self.assertIn("face_length", self.outside("test_ploughman"))

    def test_the_well_proportioned_pass(self):
        for name in WELL_PROPORTIONED:
            self.assertEqual(self.outside(name) - {"nose_depth"}, set(), name)

    def test_the_carter_fails_on_his_nose(self):
        """The user, later the same day: "carter nose is too long, probably need to shorten"."""
        self.assertEqual(self.outside("test_carter"), {"nose_depth"})
        self.assertLess(proportions.LIMITS["nose_depth"][0][1], 0.26)


class Heads(unittest.TestCase):
    def test_the_packs_own_heads_pass(self):
        for body in catalog.SKELETONS:
            self.assertEqual(proportions.errors({}, body), [])

    def test_every_kind_of_head_passes_alone(self):
        for body in catalog.SKELETONS:
            for kind in catalog.KINDS:
                self.assertEqual(proportions.errors({"head": kind}, body), [], (body, kind))

    def test_settings_that_add_up_too_far_fail_and_are_named(self):
        errors = proportions.errors({"head": "long", "length": 1, "ears": 1}, "male")
        self.assertIn("the face's height over its width", errors[0])
        self.assertIn("head long, length 1", errors[0])

    def test_the_well_proportioned_keep_their_faces(self):
        """The user's reference: their heads, and so the kinds they're made of, stay as approved. The carter's nose, and only
        his, got shorter since."""
        then = json.loads((PEOPLE / "first_eight_measured.json").read_text())
        for name in WELL_PROPORTIONED:
            person = brief(PEOPLE / "new" / f"{name}.yaml")
            now = proportions.measure(person["face"], then[name]["body"])
            for what, value in then[name]["measured"].items():
                if name == "test_carter" and what in FROM_THE_NOSE:
                    continue
                self.assertAlmostEqual(now[what], value, delta=0.002, msg=f"{name} {what}")

    def test_everyone_in_the_cast_is_believable(self):
        for path in sorted((PEOPLE / "new").glob("*.yaml")):
            person = brief(path)
            self.assertEqual(proportions.errors(person["face"], catalog.body_of(person["skeleton"])), [], path.stem)


if __name__ == "__main__":
    unittest.main()
