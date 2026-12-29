#!/usr/bin/env python3
"""Tests for the shape settings of shared-body characters (scripts/shared_body/faces.py, aging.py): what they may move,
how far, and that both heads are read through their landmarks. Needs numpy (apt python3-numpy, or Blender's Python):
python3 tests/tools/test_shared_body_faces.py"""
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "shared_body"))
import aging  # noqa: E402
import catalog  # noqa: E402
import faces  # noqa: E402

FURTHEST = 0.016  # metres: past this a face stops looking like one
EYES = np.array([[0.0345, -0.075, 1.656], [-0.0345, -0.075, 1.656]])


def head(body):
    """Points all round one head, 5 mm apart: more than the real one has, so no landmark falls between them."""
    grid = np.meshgrid(np.arange(-0.09, 0.091, 0.005), np.arange(-0.115, 0.12, 0.005), np.arange(1.50, 1.77, 0.005), indexing="ij")
    v = np.stack([g.ravel() for g in grid], axis=1)
    return v + [0, 0, faces.LANDMARKS[body]["chin"][1] - faces.LANDMARKS["female"]["chin"][1]]


class Faces(unittest.TestCase):
    def test_no_settings_move_nothing(self):
        for body in catalog.SKELETONS:
            self.assertEqual(np.abs(faces.move(head(body), {}, body)).max(), 0)

    def test_every_setting_moves_the_face_and_stays_in_bounds(self):
        for body in catalog.SKELETONS:
            for name in catalog.FACE_SHAPES:
                for value in (-1, 1):
                    with self.subTest(body=body, setting=name, value=value):
                        far = np.linalg.norm(faces.move(head(body), {name: value}, body), axis=1).max()
                        self.assertGreater(far, 0.002)
                        self.assertLess(far, FURTHEST)

    def test_both_sides_move_alike(self):
        v = head("male")
        for name in catalog.FACE_SHAPES:
            here, there = faces.move(v, {name: 1}, "male"), faces.move(v * [-1, 1, 1], {name: 1}, "male")
            np.testing.assert_allclose(here * [-1, 1, 1], there, atol=1e-9)

    def test_the_male_landmarks_land_on_the_female_ones(self):
        for name, (y, z) in faces.LANDMARKS["male"].items():
            got = faces.to_reference(np.array([[0.02, y, z]]), "male")[0]
            np.testing.assert_allclose(got, [0.02, *faces.LANDMARKS["female"][name]], atol=1e-9)

    def test_her_own_head_is_the_reference(self):
        v = head("female")
        self.assertIs(faces.to_reference(v, "female"), v)

    def test_age_runs_from_nothing_to_old(self):
        v = head("female")
        np.testing.assert_array_equal(aging.reshape(v, 0.0), v)
        old, half = aging.reshape(v) - v, aging.reshape(v, 0.5) - v
        self.assertGreater(np.linalg.norm(old, axis=1).max(), 0.004)
        np.testing.assert_allclose(half, old / 2, atol=2e-3)

    def test_age_leaves_the_eyes(self):
        self.assertLess(np.abs(aging.reshape(EYES) - EYES).max(), 0.001)

    def test_a_build_leaves_the_head_and_hands(self):
        for body in catalog.SKELETONS:
            still = np.concatenate([head(body), [[0.7, 0.05, 1.45], [-0.7, 0.05, 1.45]]])
            waist = np.array([[0.0, -0.11, 1.08]])
            for value in (-1, 1):
                self.assertEqual(np.abs(faces.build(still, value, body)).max(), 0)
            self.assertLess(faces.build(waist, 1, body)[0, 1], -0.03)
            self.assertGreater(faces.build(waist, -1, body)[0, 1], 0.005)


if __name__ == "__main__":
    unittest.main()
