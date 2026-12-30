#!/usr/bin/env python3
"""Tests for the hair grown on our own heads (scripts/shared_body/hair.py): the parts that are plain arithmetic, on a ball
the size of a skull. The build itself makes the finished hair.
Needs numpy: python3 tests/tools/test_shared_body_hair.py"""
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts" / "shared_body"), str(ROOT / "scripts" / "tools" / "trials" / "hair")]
import catalog  # noqa: E402
import hair  # noqa: E402
import speckle  # noqa: E402

FOREHEAD, CROWN, CHEEK, BACK = (0, -0.092, 1.700), (0, 0.010, 1.767), (0.062, -0.030, 1.620), (0, 0.100, 1.700)


class Ball(hair.Skull):
    """A skull that's a ball, so no mesh is needed. Hair grows above its middle."""

    def __init__(self):
        self.centre = np.array([0, 0, 1.7])
        self.reach = np.full((hair.EL, hair.AZ), 0.09)
        self.depth = np.repeat(np.radians(np.linspace(hair.LOWEST, 90, hair.EL))[:, None] * 0.09, hair.AZ, axis=1)


class Hairline(unittest.TestCase):
    def test_face_and_forehead_are_bare_and_the_skull_is_covered(self):
        for body in hair.HAIRLINES:
            depth = hair.behind_hairline(np.array([FOREHEAD, CROWN, CHEEK, BACK]), body)
            self.assertEqual((depth > 0).tolist(), [False, True, False, True], body)

    def test_it_is_the_same_on_both_sides(self):
        p = np.random.default_rng(1).uniform((-0.08, -0.09, 1.60), (0.08, 0.10, 1.76), (300, 3))
        for body in hair.HAIRLINES:
            np.testing.assert_allclose(hair.behind_hairline(p, body), hair.behind_hairline(p * [-1, 1, 1], body), atol=1e-9)

    def test_the_painted_edge_is_strands_and_not_a_line(self):
        """Across the hairline the paint fades over millimetres, and along it the edge moves in and out."""
        up = np.linspace(1.70, 1.765, 200)
        x = np.linspace(-0.03, 0.03, 90)
        xx, zz = np.meshgrid(x, up)
        p = np.stack([xx, -0.085 + 0.9 * np.maximum(zz - 1.70, 0), zz], axis=-1)
        cover = hair.scalp_cover(p.reshape(-1, 3), np.full((p.size // 3, 3), 0.5), "male").reshape(xx.shape)
        self.assertLess(cover[0].max(), 0.01)
        self.assertGreater(cover[-1].min(), 0.8)
        edge = up[(cover > 0.5).argmax(axis=0)]
        self.assertGreater(edge.max() - edge.min(), 0.003)
        self.assertGreater(((cover > 0.1) & (cover < 0.7)).mean(axis=0).mean() * (up[-1] - up[0]), 0.002)


class Locks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.made = {(style, way): hair.mesh(Ball(), hair.STYLES[style], way) for style, way in
                    [(s, "locks") for s in ("swept", "pinned")] + [("swept", "strips"), ("swept", "mix")]}

    def test_hair_grows_the_same_every_time(self):
        for (style, way), before in self.made.items():
            if way == "mix":
                again = hair.mesh(Ball(), hair.STYLES[style], way)
                for key in ("v", "n", "t", "coords"):
                    np.testing.assert_array_equal(before[key], again[key])

    def test_no_lock_goes_into_the_skull(self):
        for (style, way), made in self.made.items():
            middles = made["v"].reshape(-1, 3, 3)[:, 1]
            self.assertGreater(Ball().off(middles)[0].min(), 0, (style, way))

    def test_only_the_ways_that_say_so_are_cut_out(self):
        cut = {way: np.array(self.made["swept", way]["coords"])[:, 0, 2] >= hair.VARIANTS for way in ("locks", "strips", "mix")}
        self.assertFalse(cut["locks"].any())
        self.assertTrue(cut["strips"].all())
        self.assertTrue(0 < cut["mix"].mean() < 1)

    def test_a_strip_is_solid_at_its_middle_and_frays_to_nothing(self):
        u = np.linspace(0, 1, 60)
        for pattern in range(hair.VARIANTS, 2 * hair.VARIANTS):
            at = {v: hair.cut_out(u, np.full(60, v), np.full(60, float(pattern))) > 0.5 for v in (0.3, 0.85, 1.0)}
            self.assertGreater(at[0.3].mean(), 0.7)
            self.assertLess(at[0.85].mean(), at[0.3].mean())
            self.assertFalse(at[1.0].all())


class Broad(unittest.TestCase):
    """Locks a player can see at talking distance: thinner than a few game pixels, they break up into dots."""

    @classmethod
    def setUpClass(cls):
        cls.styles = [s for s in hair.STYLES if "lift" in hair.STYLES[s]]
        cls.made = {s: hair.mesh(Ball(), hair.STYLES[s], "broad") for s in cls.styles}

    def test_no_lock_is_thinner_than_three_game_pixels_before_its_tip(self):
        self.assertGreaterEqual(hair.THINNEST, 3 * hair.TALK_PIXEL)
        for style, made in self.made.items():
            self.assertGreater(len(made["locks"]), 40)
            for start, rows, cols, along in made["locks"]:
                p = made["v"][start:start + rows * cols].reshape(rows, cols, 3)
                wide = np.linalg.norm(np.diff(p, axis=1), axis=2).sum(axis=1)
                self.assertGreaterEqual(wide[along <= hair.TIP].min(), hair.THINNEST - 1e-6, style)

    def test_nothing_under_or_between_the_locks_is_near_black(self):
        u, v = (g.ravel() for g in np.meshgrid(np.linspace(0, 1, 40), np.linspace(0, 1, 40)))
        light = [hair.soft_strands(u, v, np.full(u.size, float(k))) for k in range(hair.SOFT, hair.BASE + 1)]
        middle = np.mean(light[:-1])
        self.assertGreater(min(x.min() for x in light), 0.65 * middle)
        self.assertTrue(0.75 * middle < light[-1].mean() < middle)

    def test_the_layer_under_the_locks_reaches_the_hairline_all_round(self):
        skull = Ball()
        for style in self.styles:
            v, _, t, _ = hair.shell(hair.Raised(skull, hair.STYLES[style]))
            edge = skull.behind(skull.off(v[:hair.ROUND])[1])
            self.assertLess(np.abs(edge).max(), 0.006)
            self.assertGreater(skull.off(v)[0].min(), 0)

    def test_it_needs_no_alpha(self):
        for made in self.made.values():
            self.assertFalse(hair.is_cut(np.array(made["coords"])[:, 0, 2]).any())


class Speckle(unittest.TestCase):
    def test_it_counts_dots_in_the_hair_and_nothing_at_its_outline(self):
        hair_ = np.zeros((20, 20), bool)
        hair_[5:15, 5:15] = True
        plain = np.where(hair_[..., None], 0.4, 0.9) * np.ones(3)
        self.assertAlmostEqual(speckle.speckle(plain, hair_)[0], 0)
        dots = plain.copy()
        dots[::2, ::2] = np.where(hair_[::2, ::2, None], 0.1, 0.9)
        self.assertGreater(speckle.speckle(dots, hair_)[0], 0.3)
        self.assertAlmostEqual(speckle.speckle(dots, hair_)[1], 0.25)


class Brief(unittest.TestCase):
    def test_a_grown_part_names_a_style_and_a_way_we_have(self):
        man = catalog.SKELETONS["male"]
        good = [{"part": "head"}, {"part": "hair", "style": "swept", "way": "locks", "dye": "fair_hair"}]
        self.assertEqual(catalog.part_errors(good, man), [])
        for key in ("style", "way"):
            self.assertTrue(catalog.part_errors([good[0], {**good[1], key: "wig"}], man), key)
        self.assertTrue(catalog.part_errors([{"part": "head", "style": "swept"}], man))
        self.assertEqual(set(hair.STYLES), set(catalog.HAIR_STYLES))
        self.assertEqual(set(hair.WAYS), set(catalog.HAIR_WAYS))


if __name__ == "__main__":
    unittest.main()
