#!/usr/bin/env python3
"""Tests for the cloth steps generated garments are made of (scripts/shared_body/cloth.py): the parts that are plain
arithmetic. Blender's modules are stand-ins here; the build itself measures the finished garment.
Needs numpy: python3 tests/tools/test_shared_body_cloth.py"""
import sys
import types
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "shared_body"))
for name in ("bpy", "bmesh", "mathutils", "mathutils.bvhtree"):
    sys.modules.setdefault(name, types.ModuleType(name))
sys.modules["mathutils"].Vector = tuple
sys.modules["mathutils.bvhtree"].BVHTree = object
import cloth  # noqa: E402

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

    def test_a_pose_undoes(self):
        turn = np.array([[0, -1, 0, 0.1], [1, 0, 0, 0.2], [0, 0, 1, 0.3]], float)
        mats, p = np.stack([np.eye(3, 4), turn]), tube(0.2)
        w = np.broadcast_to([0.7, 0.3], (ROWS, COLS, 2))
        np.testing.assert_allclose(cloth.posed(cloth.unposed(p, w, mats), w, mats), p, atol=1e-9)
        np.testing.assert_allclose(cloth.after(cloth.inverse(turn), turn), np.eye(3, 4), atol=1e-12)


if __name__ == "__main__":
    unittest.main()
