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
import skin  # noqa: E402

FURTHEST = 0.016  # metres: past this a face stops looking like one
KIND_FURTHEST = 0.030  # a whole other head may go further
KINDS_APART = 0.0010  # and any two differ by this much, averaged over the face. More of her wedge broke the proportions check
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

    def test_a_grounded_persons_eyes_are_smaller_and_the_rest_stays(self):
        for body in catalog.SKELETONS:
            marks = faces.LANDMARKS[body]
            z = marks["eye"][1]
            corners = np.array([[0.020, -0.068, z], [0.049, -0.066, z], [0.034, -0.078, z + 0.006], [0.034, -0.078, z - 0.006]])
            moved = corners + faces.move(corners, {"grounded": True}, body)
            for a, b in ((0, 1), (2, 3)):
                share = np.linalg.norm(moved[a] - moved[b]) / np.linalg.norm(corners[a] - corners[b])
                self.assertLess(share, 0.95)
                self.assertGreater(share, 0.80)
            others = np.array([[0, *marks[k]] for k in ("nose", "mouth", "chin", "crown")])
            self.assertLess(np.linalg.norm(faces.move(others, {"grounded": True}, body), axis=1).max(), 0.001)

    def test_thinner_brows_keep_their_line(self):
        x = np.linspace(0.01, 0.06, 40)
        brow = np.concatenate([np.stack([side * x, 0 * x - 0.08, 1.70 - 3 * (x - 0.035) ** 2 + up], axis=1) for side in (1, -1) for up in (-0.005, 0.005)])
        thin = faces.thin_brows(brow, "female")
        self.assertAlmostEqual(np.ptp(thin[[0, 40], 2]), 0.010 * faces.BROWS_THINNER, places=4)
        self.assertAlmostEqual(thin[:, 2].mean(), brow[:, 2].mean(), places=6)

    def ridge(self, body="female"):
        """A nose in outline: a rounded ridge down the middle of a flat face, and the normals a smooth-shaded mesh has."""
        z0 = faces.LANDMARKS[body]["mouth"][1]
        x, z = (g.ravel() for g in np.meshgrid(np.linspace(-0.06, 0.06, 61), np.linspace(z0 - 0.02, z0 + 0.10, 25)))
        rise = 0.012 * np.exp(-((x / 0.008) ** 2) / 2)
        n = np.stack([-rise * x / 0.008 ** 2 * -1, -np.ones(len(x)), 0 * x], axis=1)
        return np.stack([x, -0.08 - rise, z], axis=1), n / np.linalg.norm(n, axis=1, keepdims=True)

    def test_firmer_planes_turn_the_light_faster_at_a_ridge(self):
        for body in catalog.SKELETONS:
            v, n = self.ridge(body)
            firm = faces.firmer(v, n, body, 0.5)
            np.testing.assert_allclose(np.linalg.norm(firm, axis=1), 1, atol=1e-6)
            side = np.isclose(v[:, 0], 0.008)
            self.assertGreater(np.abs(firm[side, 0]).mean(), np.abs(n[side, 0]).mean() * 1.05)
            self.assertGreater((firm * n).sum(axis=1).min(), np.cos(np.radians(faces.FIRMER_MOST + 1)))

    def test_firmer_planes_leave_flat_skin_and_the_neck(self):
        v, n = self.ridge()
        flat = np.tile([0.0, -1.0, 0.0], (len(v), 1))
        np.testing.assert_allclose(faces.firmer(v, flat, "female", 1), flat, atol=1e-6)
        np.testing.assert_allclose(faces.firmer(v - [0, 0, 0.15], n, "female", 1), n, atol=1e-6)

    def test_heavy_lashes_are_only_for_the_made_up(self):
        self.assertFalse(aging.lashes({"grounded": True}))
        self.assertTrue(aging.lashes({"grounded": True, "eyeshadow": True}))
        self.assertTrue(aging.lashes({}))
        self.assertFalse(aging.lashes({"age": 1}))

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


class Skin(unittest.TestCase):
    """Painted form: it must read without a light behind it."""

    def painted(self, face, body="female", mirror=False):
        x, z = (g.ravel() for g in np.meshgrid(np.linspace(-0.07, 0.07, 141), np.linspace(1.54, 1.72, 181)))
        where = np.stack([-x if mirror else x, np.full(len(x), -0.08), z], axis=1)
        flat = np.full((len(x), 3), 0.5) * [1.0, 0.8, 0.7]
        return flat, skin.ground(flat, np.full((len(x), 3), 0.5), where, np.ones(len(x)), body, face, True)

    def test_form_is_the_same_on_both_sides(self):
        _, here = self.painted({})
        _, there = self.painted({}, mirror=True)
        np.testing.assert_allclose(here, there)

    def test_form_has_contrast_and_keeps_the_tone(self):
        for body in catalog.SKELETONS:
            flat, out = self.painted({"head": "craggy", "age": 0.5}, body)
            self.assertGreater(np.std(out[:, 1] / flat[:, 1]), 0.06)
            self.assertLess(abs(np.median(out) / np.median(flat) - 1), 0.12)

    def shade(self, face, x, z, body="female"):
        """How much darker than the bare skin a spot is painted."""
        flat, out = self.painted(face, body)
        at = 141 * round((z - 1.54) / 0.001) + round((x + 0.07) / 0.001)
        return 1 - out[at].mean() / flat[at].mean()

    def test_what_makes_skin_real_is_at_full_strength_at_twenty(self):
        for body in catalog.SKELETONS:
            for spot, (x, z) in {"nostril": (0.0205, 1.615), "between the lips": (0.014, 1.5845), "under the lip": (0.0, 1.571)}.items():
                with self.subTest(body=body, spot=spot):
                    self.assertGreater(self.shade({}, x, z, body), 0.8 * self.shade({"age": 0.8}, x, z, body))
                    self.assertGreater(self.shade({}, x, z, body), 0.10)

    def test_what_makes_skin_old_is_not_there_at_twenty(self):
        for body in catalog.SKELETONS:
            for spot, (x, z) in {"nose to mouth": (0.029, 1.598), "bag": (0.030, 1.640), "temple": (0.067, 1.690), "cheek": (0.056, 1.609)}.items():
                with self.subTest(body=body, spot=spot):
                    self.assertLess(self.shade({"head": "long"}, x, z, body), 0.05)
                    self.assertGreater(self.shade({"head": "long", "age": 0.6}, x, z, body), self.shade({"head": "long"}, x, z, body) + 0.05)

    def test_age_cues_come_with_the_years(self):
        shares = [skin.aged({"age": skin.age_at(years)}) for years in (20, 25, 40, 60)]
        self.assertEqual(shares[0], 0)
        self.assertLess(shares[1], 0.1)
        self.assertGreater(shares[2], 0.5)
        self.assertEqual(shares[3], 1)

    def test_a_young_forehead_is_calm_but_not_flat(self):
        """The user on the player's: "almost too much going on on his forehead ... almost what look like sunspots"."""
        x, z = (g.ravel() for g in np.meshgrid(np.linspace(-0.05, 0.05, 101), np.linspace(1.60, 1.715, 116)))
        where = np.stack([x, np.full(len(x), -0.08), z], axis=1)
        flat = np.full((len(x), 3), 0.5) * [1.0, 0.8, 0.7]
        noise = np.random.default_rng(4).normal(0.5, 0.08, (len(x), 3))
        forehead, cheek = (z > 1.698) & (z < 1.712), (z > 1.62) & (z < 1.634) & (abs(x) > 0.03)

        def rough(age, at):
            px = skin.ground(flat, noise, where, np.ones(len(x)), "male", {"grounded": True, "age": age}, True)[at] @ [0.299, 0.587, 0.114]
            return px.std() / px.mean()

        self.assertLess(rough(0, forehead), 0.6 * rough(0, cheek))
        self.assertGreater(rough(0, forehead), 0.005)
        self.assertGreater(rough(0.8, forehead), 1.5 * rough(0, forehead))

    def test_a_hood_leaves_the_eyes_alive(self):
        """Black sockets under a hood read as the skeleton enemies."""
        where = np.array([[0.033, -0.07, 1.650], [0.05, -0.05, 1.605]])
        flat, noise = np.full((2, 3), 0.5), np.full((2, 3), 0.5)
        open_, hooded = (skin.ground(flat, noise, where, np.array([0.3, 0.3]), "female", {"grounded": True, "age": 1}, True, hood) for hood in (False, True))
        self.assertGreater(hooded[0].mean(), 1.1 * open_[0].mean())
        np.testing.assert_allclose(hooded[1], open_[1], rtol=0.02)

    def test_young_skin_is_not_greyer_than_the_packs(self):
        flat, out = self.painted({})
        self.assertGreater(np.median(np.ptp(out, axis=1) / out.max(axis=1)), 0.98 * np.ptp(flat[0]) / flat[0].max())

    def test_freckles_are_for_the_fair_and_young(self):
        self.assertGreater(skin.freckled({"skin": "pale"}), skin.freckled({"skin": "fair"}))
        self.assertGreater(skin.freckled({"skin": "fair"}), 0)
        self.assertEqual(skin.freckled({}), 0)
        self.assertEqual(skin.freckled({"skin": "pale", "age": 0.6}), 0)

    def test_a_young_mans_beard_is_lighter(self):
        self.assertLess(skin.beard_shadow({"grounded": True}, False), 0.6 * skin.beard_shadow({"grounded": True, "age": 0.6}, False))
        self.assertLess(skin.beard_shadow({"grounded": True}, True), 0.9)
        self.assertGreater(skin.beard_shadow({"grounded": True}, True), 2 * skin.beard_shadow({"grounded": True}, False))
        self.assertEqual(skin.beard_shadow({}, True), 1)
        self.assertEqual(skin.beard_shadow({}, False), 0)

    def test_a_full_face_has_no_hollow_under_the_cheekbone(self):
        flat, full = self.painted({"head": "round", "age": 0.6}, "male")
        _, lean = self.painted({"head": "craggy", "age": 0.6}, "male")
        spot = 141 * 69 + 126  # beside the mouth's corner, under the cheekbone
        self.assertGreater(full[spot].mean(), lean[spot].mean() * 1.1)


if __name__ == "__main__":
    unittest.main()
