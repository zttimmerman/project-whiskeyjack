#!/usr/bin/env python3
"""Tests for the cloth steps generated garments are made of (scripts/shared_body/cloth.py): the parts that are plain
arithmetic. Blender's modules are stand-ins here; the build itself measures the finished garment.
Needs numpy: python3 tests/tools/test_shared_body_cloth.py"""
import json
import sys
import types
import unittest
import unittest.mock
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "shared_body"))
for name in ("bpy", "bmesh", "mathutils", "mathutils.bvhtree"):
    sys.modules.setdefault(name, types.ModuleType(name))
sys.modules["mathutils"].Vector = tuple
sys.modules["mathutils.bvhtree"].BVHTree = object
import apron  # noqa: E402
import belt_goods  # noqa: E402
import catalog  # noqa: E402
import cloak  # noqa: E402
import cloth  # noqa: E402
import clothes  # noqa: E402
import robe  # noqa: E402

ROWS, COLS = 19, 72
ANGLES = np.arange(COLS) * cloth.TURN / COLS


def tube(radius):
    """A straight tube of cloth, `radius` per point."""
    r = np.broadcast_to(radius, (ROWS, COLS))
    z = np.linspace(1.0, 0.3, ROWS)[:, None]
    return np.stack([r * np.sin(ANGLES), -r * np.cos(ANGLES), np.broadcast_to(z, r.shape)], axis=-1)


class Cloth(unittest.TestCase):
    def test_shares_cover_every_split_and_add_up(self):
        ways = cloth.shares(5, 8)
        self.assertEqual(len(ways), 495)
        self.assertEqual(len({tuple(w) for w in ways}), 495)
        np.testing.assert_allclose(ways.sum(axis=1), 1)

    def test_a_patch_takes_the_folds_out_only_round_itself(self):
        folded = tube(0.25 + 0.03 * np.sin(11 * ANGLES))
        flat = cloth.iron(folded, 10, 30, 2, 4)
        depth = np.abs(cloth.stands_out(flat))
        self.assertLess(depth[10, 28:33].max(), 0.35 * np.abs(cloth.stands_out(folded))[10].max())
        np.testing.assert_array_equal(flat[:, 45:], folded[:, 45:])

    def test_cloth_pushed_out_at_the_knee_hangs_plumb_below_it(self):
        r = np.full((ROWS, COLS), 0.2)
        r[9, 10] = 0.3
        hung = cloth.tent(cloth.spread_height(r - 0.2) + 0.2)
        self.assertTrue((np.diff(hung, axis=0) > -1e-9).all())
        self.assertGreater(hung[-1, 10], 0.28)

    def test_hems_fray_the_same_way_every_time(self):
        a, b = (cloth.ragged(np.random.default_rng(7), COLS) for _ in range(2))
        np.testing.assert_array_equal(a, b)
        self.assertEqual((a > 0.02).sum(), 6)

    def test_four_bones_a_point(self):
        w = cloth.strongest(np.random.default_rng(1).random((ROWS, COLS, 9)))
        self.assertEqual((w > 0).sum(axis=-1).max(), 4)
        np.testing.assert_allclose(w.sum(axis=-1), 1)

    def test_leg_weights_give_each_side_its_own_leg(self):
        names = ["pelvis", "thigh_l", "thigh_r", "calf_l", "calf_r"]
        depth = np.broadcast_to(np.linspace(0, 1, ROWS)[:, None], (ROWS, COLS))
        w = cloth.leg_weights(names, np.broadcast_to(ANGLES, depth.shape), depth)
        np.testing.assert_allclose(w.sum(axis=-1), 1)
        np.testing.assert_allclose(w[0, :, 0], 1)  # the belt is the hips' alone
        left = COLS // 4
        self.assertGreater(w[-1, left, 1], 0.5)
        self.assertLess(w[-1, left, 2], 1e-9)

    def test_the_lesser_shin_is_handed_to_the_thighs(self):
        names = ["pelvis", "thigh_l", "thigh_r", "calf_l", "calf_r"]
        w = np.array([[[0.2, 0.1, 0.4, 0.1, 0.2]] * 2])
        cloth.lesser_shin(names, w, np.array([1.0, 0.0]))
        np.testing.assert_allclose(w[0, 0], [0.2, 0.2, 0.5, 0.0, 0.1])
        np.testing.assert_allclose(w[0, 1], [0.2, 0.1, 0.4, 0.1, 0.2])

    def test_a_pose_undoes(self):
        turn = np.array([[0, -1, 0, 0.1], [1, 0, 0, 0.2], [0, 0, 1, 0.3]], float)
        mats, p = np.stack([np.eye(3, 4), turn]), tube(0.2)
        w = np.broadcast_to([0.7, 0.3], (ROWS, COLS, 2))
        np.testing.assert_allclose(cloth.posed(cloth.unposed(p, w, mats), w, mats), p, atol=1e-9)
        np.testing.assert_allclose(cloth.after(cloth.inverse(turn), turn), np.eye(3, 4), atol=1e-12)


class Kit(unittest.TestCase):
    """What a garment's settings change (scripts/shared_body/clothes.py). At 0 every number must be exactly the approved
    robe's, not nearly: the cloth simulation jumps with the smallest change."""

    HERS = {"patches": ["back_left", "right"], "wear": 1}

    def test_the_approved_robe_is_every_setting_at_zero(self):
        cut = robe.Cut(self.HERS, "female", 0)
        self.assertEqual((cut.waist, cut.hem, cut.rows, cut.folds, cut.fold_deep), (1.005, 0.27, 17, 11, 0.036))
        self.assertEqual(cut.cloth, robe.SKIRT_CUT)
        self.assertEqual(cut.form, robe.FORM)
        self.assertEqual([(p.at, p.half) for p in cut.patches], [((0.62, 0.66), (0.062, 0.075)), ((1.17, 0.47), (0.050, 0.055))])

    def test_length_and_width_do_what_they_say(self):
        short, long = (robe.Cut({"length": x}, "female", 0) for x in (-1, 1))
        self.assertTrue(0.45 < short.hem < 0.60, short.hem)  # the knee is at 0.53
        self.assertTrue(0.10 < long.hem < 0.15, long.hem)  # over the boots, and off the floor
        self.assertLess(short.rows, 17)
        self.assertGreater(long.rows, 17)
        narrow, wide = (robe.Cut({"width": x}, "female", 0).cloth for x in (-1, 1))
        self.assertLess(narrow[-1][1], robe.SKIRT_CUT[-1][1])
        self.assertGreater(wide[-1][1], robe.SKIRT_CUT[-1][1])
        self.assertEqual(narrow[0], wide[0])  # the waist is the wearer's

    def test_patches_stay_on_a_short_robe(self):
        for name in robe.PATCHES:
            for length in (-1, 0, 1):
                cut = robe.Cut({"length": length, "patches": [name]}, "male", 0)
                p = cut.patches[0]
                self.assertGreater(p.at[1] - p.half[1], cut.hem + 0.02, (name, length))
                self.assertLess(p.at[1] + p.half[1], cut.waist - 0.05, (name, length))

    def test_the_cut_grows_with_the_wearer(self):
        lean, heavy = (clothes.grown(robe.FORM, x, "female") for x in (-1, 1))
        self.assertIs(clothes.grown(robe.FORM, 0, "female"), robe.FORM)
        self.assertLess(lean[0][1], robe.FORM[0][1] - 0.02)
        self.assertGreater(heavy[0][1], robe.FORM[0][1] + 0.02)
        front = [y - deep for _, _, deep, y in (robe.FORM[0], heavy[0])]
        self.assertLess(front[1], front[0] - 0.05)  # a belly
        self.assertGreater(robe.Cut({}, "male", 0).waist, 1.02)

    def test_the_neck_opening_follows_the_hood(self):
        stooped, upright = clothes.opening(1.468, 1.388), clothes.opening(1.460, 1.452)
        self.assertEqual(stooped, (1.54, 0.13))  # Idrenna's, exactly
        for (top, dip), front in ((stooped, 1.388), (upright, 1.452)):
            self.assertGreaterEqual(top - dip, front + 0.018)  # in front too it starts above the hood's edge

    def test_the_layer_stands_round_the_neck_of_who_stands_upright(self):
        self.assertEqual(clothes.neck_axis((-0.0024, 0.0136), (-0.0063, -0.0716)), (-0.005, -0.015))
        self.assertGreater(clothes.neck_axis((-0.002, 0.055), (-0.006, 0.029))[1], 0.03)

    def test_a_collar_goes_round_a_neck_it_has_inside_it(self):
        limit, inside, beside = np.full((2, 8), 0.02), np.full((2, 8), 0.05), np.full((2, 8), 0.05)
        beside[:, 0] = 0.0  # the axis is outside the neck there: she stoops, and it's left as it was
        np.testing.assert_allclose(clothes.round_neck(limit, inside), 0.05 + clothes.COLLAR_OFF)
        np.testing.assert_array_equal(clothes.round_neck(limit, beside), limit)


class Hips(unittest.TestCase):
    """How far a skirt stands off the hips at rest (docs/backlog/skirts-on-slim-people.md)."""

    HEIGHTS = np.linspace(1.08, 0.56, 15)
    # The miller's apron on a man at build -1 as it was approved: how far out in front his body and the cloth are, in metres
    BODY = np.array([1, 1, 4, 6, 6, 4, 3, 2, 3, 3, 4, 5, 5, 7, 8]) / 100 + 0.12
    TODAY = np.array([2, 5, 6, 7, 8, 10, 12, 12, 13, 15, 16, 17, 18, 19, 20]) / 100 + 0.12

    def grid(self, r):
        r = np.broadcast_to(np.array(r)[:, None], (15, COLS))
        return tube_at(r, self.HEIGHTS)

    def body(self):
        return cloth.never_narrower(np.broadcast_to(self.BODY[:, None], (15, COLS)))

    def test_skirt_stands_off_slim_hips(self):
        self.assertGreater(clothes.stand_off(self.grid(self.TODAY), self.body(), (0, 0))["hips"], clothes.OFF_HIPS_MOST)

    def test_a_skirt_that_falls_from_the_hips_passes(self):
        falls = self.body()[:, 0] + np.linspace(0.006, 0.05, 15)
        self.assertLess(clothes.stand_off(self.grid(falls), self.body(), (0, 0))["hips"], clothes.OFF_HIPS_MOST)

    def test_folds_do_not_count(self):
        falls, folds = self.body() + 0.02, 0.02 * np.sin(12 * ANGLES)
        smooth_, folded = (clothes.stand_off(tube_at(falls + k, self.HEIGHTS), self.body(), (0, 0))["hips"] for k in (0, folds))
        self.assertAlmostEqual(smooth_, folded, delta=0.006)

    def test_the_build_refuses_a_skirt_that_stands_off(self):
        puffed, close = ({"apron": {"stands_off_cm": {"hips": cm, "hem": 9.0}}} for cm in (6.0, 2.0))
        self.assertEqual(clothes.fit_errors(close, []), [])
        self.assertIn("apron", clothes.fit_errors(puffed, [{"part": "apron"}])[0])
        self.assertEqual(clothes.fit_errors(puffed, [{"part": "apron", "loose": True}]), [])  # asked for in the brief
        self.assertEqual(clothes.fit_errors({"wool_sleeves": {"widest_cm": 10.4}}, []), [])

    def test_cloth_goes_straight_across_a_hollow(self):
        square = np.array([[1, 1], [1, -1], [-1, 1], [-1, -1], [0.2, 0.1]]) * 0.1
        r = cloth.hull_reach(square, (0, 0), np.radians([0, 45, 90]))
        np.testing.assert_allclose(r, [0.1, 0.1 * 2**0.5, 0.1], atol=1e-3)

    def test_drawn_in_keeps_the_folds_and_what_already_fits(self):
        folds, body = 0.015 * np.sin(11 * ANGLES), self.body()
        puffed = tube_at(self.TODAY[:, None] + folds, self.HEIGHTS)
        near = clothes.drawn_in(puffed, body, (0, 0), 0.04)
        self.assertLess(clothes.stand_off(near, body, (0, 0))["hips"], clothes.OFF_HIPS_MOST)
        self.assertGreater(np.linalg.norm(near[9, :, :2], axis=-1).std(), 0.005)
        close = tube_at(body + 0.003 + folds * 0.1, self.HEIGHTS)
        np.testing.assert_allclose(clothes.drawn_in(close, body, (0, 0), 0.04), close, atol=0.002)


class Clipping(unittest.TestCase):
    """Cloth that cuts into itself, and what comes through it (docs/backlog/apron-clipping.md, skirt-leg-room-checks.md)."""

    # The skirts of the first two slim aprons as they stood in the first idle frame, millimetres
    TODAY = {k: np.array(v) / 1000 for k, v in json.loads((ROOT / "tests/fixtures/cloth/aprons_that_cut_themselves.json").read_text()).items()}

    def test_folds_that_only_stand_out_do_not_cut(self):
        self.assertEqual(cloth.cuts_itself(tube(0.25 + 0.03 * np.sin(11 * ANGLES))[:, :40]), 0)
        self.assertEqual(cloth.cuts_itself(tube(0.25 + 0.03 * np.sin(11 * ANGLES)), close=True), 0)

    def test_a_loop_in_the_cloth_is_measured_down_its_length(self):
        p = tube(0.25)[:, :40]
        p[5:10, 20:22] = p[5:10, [21, 20]] + [0, 0.03, 0]  # two columns swapped: the cloth crosses there and back
        self.assertAlmostEqual(cloth.cuts_itself(p), 5 * 0.7 / 18, delta=2 * 0.7 / 18)

    def test_both_slim_aprons_cut_themselves(self):
        for name, p in self.TODAY.items():
            with self.subTest(name):
                self.assertGreater(cloth.cuts_itself(p), 0.10)

    def test_cloth_laid_open_no_longer_cuts_and_hardly_moves(self):
        for name, p in self.TODAY.items():
            with self.subTest(name):
                near = cloth.laid_open(p, (0, 0.03))
                self.assertEqual(cloth.cuts_itself(near), 0)
                np.testing.assert_allclose(np.linalg.norm(near[..., :2] - [0, 0.03], axis=-1), np.linalg.norm(p[..., :2] - [0, 0.03], axis=-1))
                self.assertLess(np.median(np.linalg.norm(near - p, axis=-1)), 0.004)

    def test_a_shelf_under_the_tie_is_let_down(self):
        p = tube(0.25)
        step = 0.7 / 18
        p[2, 10:20, 2] += 0.9 * step
        let = cloth.no_shelf(p)
        self.assertGreater((-np.diff(let[..., 2], axis=0)).min(), 0.59 * step)
        np.testing.assert_array_equal(let[[0, 1]], p[[0, 1]])
        np.testing.assert_array_equal(cloth.no_shelf(tube(0.25)), tube(0.25))

    def test_cloth_that_lies_open_is_left_alone(self):
        p = tube(0.25 + 0.02 * np.sin(8 * ANGLES))[:, :40]
        np.testing.assert_allclose(cloth.laid_open(p, (0, 0)), p, atol=1e-9)

    def test_the_build_refuses_what_comes_through(self):
        fine = {"leg_through_cm": {"idle": 0.0, "walk": 0.0}, "tunic_through_cm": {"idle": 0.0, "walk": 0.0}, "cuts_itself_cm": {"idle": 0.0, "walk": 0.0}}
        self.assertEqual(clothes.fit_errors({"apron": fine}, [{"part": "apron"}]), [])
        for what, said in (("leg_through_cm", "leg"), ("tunic_through_cm", "tunic"), ("cuts_itself_cm", "itself")):
            with self.subTest(what):
                found = clothes.fit_errors({"apron": fine | {what: {"idle": 0.0, "walk": 0.7}}}, [{"part": "apron", "loose": True}])
                self.assertEqual(len(found), 1)  # whether it's loose or not
                self.assertIn(said, found[0])
                self.assertIn("walk", found[0])

    def test_room_stops_growing_when_a_round_gains_nothing(self):
        """Near the tie only part of a push is made, so something is always left; pushing on only widened the skirt."""
        p, amount = tube(0.25), np.ones((ROWS, COLS))
        amount[3, 20] = 0.5
        radial = np.stack([np.sin(ANGLES), -np.cos(ANGLES), 0 * ANGLES], axis=-1) * np.ones((ROWS, 1, 1))
        body = types.SimpleNamespace(frames=[np.eye(3, 4)[None]], fit=np.eye(3, 4)[None], bvh=lambda pieces, mats: None)
        calls = []

        def through(bvh, q, way, amount, clear):
            calls.append(1)
            need = np.zeros((ROWS, COLS))
            need[3, 20] = max(0, 0.29 - np.linalg.norm(q[3, 20, :2]))
            return need

        real, cloth.through = cloth.through, through
        try:
            cloth.make_room(body, p, np.ones((ROWS, COLS, 1)), [], radial, np.full((ROWS, COLS), 0.25), amount, settle=True)
        finally:
            cloth.through = real
        self.assertLess(len(calls), 6)


def tube_at(r, heights):
    r = np.broadcast_to(r, (len(heights), COLS))
    return np.stack([r * np.sin(ANGLES), -r * np.cos(ANGLES), np.broadcast_to(heights[:, None], r.shape)], axis=-1)


class Apron(unittest.TestCase):
    """The apron's settings (scripts/shared_body/apron.py). At 0 it's the one shaped live on the miller."""

    def test_every_setting_at_zero_is_the_live_shape(self):
        self.assertEqual(apron.Cut({}, "male", 1).fold_deep, 0.058)  # his; shallower on a slimmer wearer
        self.assertLess(apron.Cut({}, "male", -1).fold_deep, 0.045)
        cut = apron.Cut({}, "female", 0)
        self.assertEqual((cut.waist, cut.hem, cut.rows, cut.folds), (1.045, 0.555, 14, 8))
        self.assertEqual((cut.cloth, cut.form), (apron.SKIRT_CUT, apron.FORM))
        self.assertEqual(int(apron.panel({}).sum()), 39)

    def test_length_runs_from_mid_thigh_to_mid_shin(self):
        short, long = (apron.Cut({"length": x}, "male", 0) for x in (-1, 1))
        self.assertTrue(0.65 < short.hem < 0.78, short.hem)
        self.assertTrue(0.28 < long.hem < 0.42, long.hem)

    def test_it_is_open_behind_at_any_width(self):
        for width in (-1, 0, 1):
            on = apron.panel({"width": width})
            np.testing.assert_array_equal(on[1:], on[1:][::-1])  # the same on both sides
            self.assertFalse(on[np.abs(apron.ANGLES) > np.radians(125)].any(), width)
            self.assertTrue(on[np.abs(apron.ANGLES) < np.radians(65)].all(), width)
        self.assertGreater(apron.panel({"width": 1}).sum(), apron.panel({"width": -1}).sum() + 6)

    def test_cloth_stretched_over_a_hollow_spans_it(self):
        z = np.linspace(1.0, 1.4, 9)
        r = np.array([0.20, 0.18, 0.12, 0.11, 0.10, 0.11, 0.12, 0.13, 0.14])
        out = apron.spanned(z, r)
        self.assertTrue((out >= r - 1e-12).all())
        self.assertAlmostEqual(out[4], 0.17, places=6)

    def test_flour_whitens_the_chest_and_the_lap_and_not_the_hem(self):
        def light(flour, v, piece):
            n = 400
            noise = np.random.default_rng(3).uniform(0.3, 0.7, (n, 3))
            coords = np.stack([np.linspace(-0.08, 0.08, n), np.full(n, v), np.full(n, piece + 0.45)], axis=-1)
            return apron.paint({"cloth": "linen", "flour": flour, "wear": 0}, noise, coords, catalog.DYES, "male", 0).mean()

        for v, piece in ((1.24, apron.BIB), (0.90, apron.SKIRT)):
            self.assertGreater(light(1, v, piece), light(0, v, piece) * 1.15)
            self.assertGreater(light(1, v, piece), light(0.4, v, piece))
        self.assertLess(light(1, 0.58, apron.SKIRT), light(0, 0.58, apron.SKIRT) * 1.08)


class Cloak(unittest.TestCase):
    """The shoulder cloak's settings and limits (scripts/shared_body/cloak.py). At 0 it's the one shaped live on the herb seller."""

    SHOULDERS = 1.415  # hers, in the pose she stands in

    def test_every_setting_at_zero_is_the_live_shape(self):
        cut = cloak.Cut({}, "female")
        self.assertEqual((cut.hem, cut.drop, cut.folds, cut.fold_deep), (0.83, cloak.DROP, 15, 0.040))
        zeros = cloak.Cut({"length": 0, "width": 0, "folds": 0}, "female")
        np.testing.assert_array_equal(cut.edge(self.SHOULDERS), zeros.edge(self.SHOULDERS))

    def test_length_runs_from_the_waist_to_mid_thigh(self):
        short, long = (cloak.Cut({"length": x}, "female").edge(self.SHOULDERS).min() for x in (-1, 1))
        self.assertTrue(0.95 < short < 1.05, short)
        self.assertTrue(0.56 < long < 0.68, long)

    def test_it_is_open_in_front_over_both_arms_at_any_setting(self):
        for settings in ({}, {"length": 1, "width": 1}, {"length": -1, "width": -1}):
            with self.subTest(settings):
                edge = cloak.Cut(settings, "male").edge(self.SHOULDERS)
                front = cloak.ROUND < np.radians(80)
                self.assertGreater(edge[front].min(), self.SHOULDERS - 0.16)  # above the elbow and the chest's middle
                self.assertLess(edge[cloak.ROUND > np.radians(150)].max(), 1.10)

    def test_the_fronts_lie_over_each_other_at_the_pin(self):
        self.assertLess(cloak.ANGLES[0], 0)
        self.assertGreater(cloak.ANGLES[-1], cloth.TURN)
        self.assertTrue((np.diff(cloak.ANGLES) > 0).all())

    def test_points_between_the_grids_are_looked_at_too(self):
        g = np.arange(12.0).reshape(3, 4)
        fine = cloak.between(g)
        self.assertEqual(fine.shape, (5, 7))
        np.testing.assert_array_equal(fine[::2, ::2], g)
        self.assertEqual(fine[1, 1], (g[0, 0] + g[1, 0] + g[0, 1] + g[1, 1]) / 4)

    def test_the_build_refuses_what_comes_through(self):
        fine = {"arm_through_cloak_cm": {"idle": 0.0, "walk": 0.3}, "clothes_through_cloak_cm": {"idle": 0.0, "walk": 0.0}}
        self.assertEqual(cloak.through_errors({"f_cloak": fine, "apron": {"leg_through_cm": {"walk": 3.0}}}), [])
        for what, said in (("arm_through_cloak_cm", "arm"), ("clothes_through_cloak_cm", "clothes")):
            with self.subTest(what):
                found = cloak.through_errors({"f_cloak": fine | {what: {"idle": 0.0, "walk": 0.9}}})
                self.assertEqual(len(found), 1)
                self.assertIn(said, found[0])
                self.assertIn("walk", found[0])

    def test_the_build_refuses_a_back_like_a_shell_and_cloth_through_itself(self):
        good = {"hem_to_shoulders": 0.98, "cuts_itself_cm": {"idle": 0.0, "walk": 0.0}}
        self.assertEqual(cloak.through_errors({"cloak": good}), [])
        self.assertIn("shell", cloak.through_errors({"cloak": good | {"hem_to_shoulders": 0.62}})[0])
        cut = clothes.fit_errors({"cloak": good | {"cuts_itself_cm": {"idle": 0.0, "walk": 2.1}}}, [])
        self.assertIn("itself", cut[0])

    def test_a_back_is_as_wide_at_the_hem_as_at_the_shoulders(self):
        rows, cols = 15, cloak.COLS
        across = np.interp(np.arange(cols), [0, cols - 1], [0.26, -0.26])
        plumb = np.stack([np.broadcast_to(across, (rows, cols)), np.zeros((rows, cols)),
                          np.linspace(1.4, 0.8, rows)[:, None] * np.ones(cols)], axis=-1)
        shell = plumb.copy()
        shell[..., 0] *= np.interp(np.linspace(0, 1, rows), [0, 0.4, 1], [0.8, 1.1, 0.6])[:, None]
        self.assertAlmostEqual(cloak.hem_to_shoulders(plumb), 1.0, 2)
        self.assertLess(cloak.hem_to_shoulders(shell), 0.7)

    def test_wear_muddies_the_hem_and_not_the_shoulders(self):
        def light(wear, above):
            n = 400
            noise = np.random.default_rng(3).uniform(0.3, 0.7, (n, 3))
            coords = np.stack([np.linspace(0, 0.4, n), np.full(n, above), np.full(n, cloak.CLOTH + 0.45)], axis=-1)
            return cloak.paint({"cloth": "olive", "wear": wear}, noise, coords, catalog.DYES, "female", 0).mean()

        self.assertLess(light(1, 0.04), light(0, 0.04) * 0.95)
        self.assertGreater(light(1, 0.40), light(0, 0.40))


class BeltGoods(unittest.TestCase):
    """A pouch and bundles of herbs (scripts/shared_body/belt_goods.py)."""

    def test_the_build_refuses_what_a_thigh_or_a_hand_covers(self):
        fine = {"buried_cm": {"idle": 0.0, "walk": 0.3}, "in_the_hand_cm": {"idle": 0.0, "walk": 0.0}, "moved_degrees": [3]}
        self.assertEqual(belt_goods.buried_errors({"f_belt_pouch": fine, "f_cloak": {}}), [])
        self.assertIn("hand", belt_goods.buried_errors({"f_belt_pouch": fine | {"in_the_hand_cm": {"idle": 2.0, "walk": 0.0}}})[0])
        self.assertIn("walk", belt_goods.buried_errors({"f_belt_pouch": fine | {"buried_cm": {"idle": 0.0, "walk": 4.5}}})[0])

    def test_a_thing_takes_the_nearest_place_that_is_clear_and_else_the_best(self):
        def things(covered):
            seen = []

            def make(_thing, move, share):
                seen.append((move, share))
                return types.SimpleNamespace(covered=lambda: {"buried_cm": {"walk": covered(move, share)}})
            return make, seen

        make, seen = things(lambda move, share: 0.0 if move == -3 else 2.0)
        with unittest.mock.patch.object(belt_goods, "Thing", lambda hips: None):
            self.assertEqual(belt_goods.placed(None, make)[-1], -3)
            make, seen = things(lambda move, share: 0.0)
            self.assertEqual(belt_goods.placed(None, make)[-1], 0)
            self.assertEqual(seen, [(0, 1)])
            make, seen = things(lambda move, share: 5.0 - abs(move) / 5)
            self.assertEqual(abs(belt_goods.placed(None, make)[-1]), max(belt_goods.MOVES))
        self.assertEqual(len(seen), len(belt_goods.MOVES) * len(belt_goods.SHORTER))

    def test_each_of_them_hangs_on_one_bone(self):
        for name in ("belt_pouch", "f_belt_pouch", "herb_bundles", "f_herb_bundles"):
            self.assertTrue(catalog.PARTS[name]["rigid"], name)
            self.assertEqual(catalog.PARTS[name]["kind"], "hard")


if __name__ == "__main__":
    unittest.main()
