#!/usr/bin/env python3
"""Tests for the shape settings of shared-body characters (scripts/shared_body/faces.py, aging.py): what they may move,
how far, and that both heads are read through their landmarks. Needs numpy (apt python3-numpy, or Blender's Python):
python3 tests/tools/test_shared_body_faces.py"""
import itertools
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "shared_body"))
import aging  # noqa: E402
import catalog  # noqa: E402
import faces  # noqa: E402
import heads  # noqa: E402
import make_heads  # noqa: E402

FURTHEST = 0.016  # metres: past this a face stops looking like one
KIND_FURTHEST = 0.030  # a whole other head may go further
KINDS_APART = 0.0018  # and any two differ by this much, averaged over the face. Her wedge is the nearest to plain, and reads in the photos
EYES = np.array([[0.0345, -0.075, 1.656], [-0.0345, -0.075, 1.656]])


def some(name, v):
    """Fewer points for the shapes read from heads.npz, which are slow and smooth."""
    return v[::29] if name in catalog.OWN_SHAPES or name in catalog.KINDS else v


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
                        far = np.linalg.norm(faces.move(some(name, head(body)), {name: value}, body), axis=1).max()
                        self.assertGreater(far, 0.002)
                        self.assertLess(far, FURTHEST)

    def test_both_sides_move_alike(self):
        for name in sorted(set(catalog.FACE_SHAPES) - {"broken_nose", "uneven"}):
            v = some(name, head("male"))
            here, there = faces.move(v, {name: 1}, "male"), faces.move(v * [-1, 1, 1], {name: 1}, "male")
            np.testing.assert_allclose(here * [-1, 1, 1], there, atol=1e-3 if name in catalog.OWN_SHAPES else 1e-9)

    def test_a_kind_of_head_is_another_head(self):
        for body in catalog.SKELETONS:
            v = head(body)
            front = v[(v[:, 1] < -0.02) & (v[:, 2] > faces.LANDMARKS[body]["chin"][1])][::7]
            moves = {kind: faces.move(front, {"head": kind}, body) for kind in catalog.KINDS}
            self.assertEqual(np.abs(moves["plain"]).max(), 0)
            for one, other in itertools.combinations(moves, 2):
                with self.subTest(body=body, one=one, other=other):
                    self.assertGreater(np.linalg.norm(moves[one] - moves[other], axis=1).mean(), KINDS_APART)
            for kind in moves:
                self.assertLess(np.linalg.norm(moves[kind], axis=1).max(), KIND_FURTHEST, kind)

    def test_the_neck_stays_under_every_head(self):
        for body in catalog.SKELETONS:
            drop = faces.LANDMARKS["female"]["chin"][1] - faces.LANDMARKS[body]["chin"][1]
            neck = np.array([[0.05, 0.0, faces.NECK[0] - drop], [0.0, 0.05, faces.NECK[0] - drop - 0.05]])
            for kind in catalog.KINDS:
                self.assertLess(np.abs(faces.move(neck, {"head": kind}, body)).max(), 1e-9)

    def test_the_heads_on_disk_are_the_ones_described(self):
        """Rerun scripts/shared_body/make_heads.py after changing what a head is made of."""
        with np.load(heads.FILE) as f:
            self.assertEqual(str(f["recipe"]), make_heads.recipe())
        self.assertEqual(set(catalog.KINDS), {"plain", *make_heads.KINDS})
        self.assertEqual(set(catalog.OWN_SHAPES), set(make_heads.SETTINGS))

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

    def test_a_build_leaves_the_face_and_hands(self):
        for body in catalog.SKELETONS:
            chin = faces.LANDMARKS[body]["chin"][1]
            v = head(body)
            hands = [[0.72, 0.05, 1.45], [-0.72, 0.05, 1.45]]
            still = np.concatenate([v[(v[:, 2] > chin + 0.02) & (v[:, 1] < 0)], hands])
            for value in (-1, 1):
                self.assertEqual(np.abs(faces.build(still, value, body)).max(), 0)

    def test_a_build_shows_all_over_the_body(self):
        for body in catalog.SKELETONS:
            shoulder, _, _ = faces.ARMS[body]
            hip, knee, _ = faces.LEGS[body]
            neck = faces.LANDMARKS[body]["chin"][1] - 0.05
            thigh = (hip + knee) / 2
            places = {  # a point on the surface, and the way out of the body there
                "waist": ([0, -0.11, 1.08], [0, -1, 0]), "side": ([0.15, 0.03, 1.10], [1, 0, 0]),
                "arm": ([shoulder[0] + 0.12, shoulder[1], shoulder[2] + 0.05], [0, 0, 1]),
                "thigh": ([thigh[0] + 0.08, thigh[1], thigh[2]], [1, 0, 0]),
                "neck": ([0.055, 0.03, neck], [1, 0, 0]),
            }
            for place, (point, out) in places.items():
                with self.subTest(body=body, place=place):
                    self.assertGreater(faces.build(np.array([point]), 1, body)[0] @ out, 0.007)
                    self.assertLess(faces.build(np.array([point]), -1, body)[0] @ out, -0.004)


if __name__ == "__main__":
    unittest.main()
