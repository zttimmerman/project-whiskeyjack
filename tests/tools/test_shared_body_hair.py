#!/usr/bin/env python3
"""Tests for people's hair: the paint on the packs' shapes (scripts/shared_body/hair.py), and the extra styles grown on our
own heads (own_hair.py). Only what's plain arithmetic, on a ball the size of a skull; the build makes the finished hair.
Needs numpy: python3 tests/tools/test_shared_body_hair.py"""
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts" / "shared_body"), str(ROOT / "scripts" / "tools" / "trials" / "hair")]
import catalog  # noqa: E402
import hair  # noqa: E402
import own_hair as own  # noqa: E402
import speckle  # noqa: E402

FOREHEAD, CROWN, CHEEK, BACK = (0, -0.092, 1.700), (0, 0.010, 1.767), (0.062, -0.030, 1.620), (0, 0.100, 1.700)


class Ball(own.Skull):
    """A skull that's a ball, so no mesh is needed. Hair grows above its middle."""

    def __init__(self):
        self.centre = np.array([0, 0, 1.7])
        self.reach = np.full((own.EL, own.AZ), 0.09)
        self.depth = np.repeat(np.radians(np.linspace(own.LOWEST, 90, own.EL))[:, None] * 0.09, own.AZ, axis=1)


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


def back_of_a_head(turn):
    """A patch of ball behind the head, its texture turned by `turn` radians from the way hair hangs: (points, triangles, uv)."""
    az, el = np.meshgrid(np.radians(np.linspace(130, 230, 30)), np.radians(np.linspace(-30, 30, 20)))
    middle = np.array(hair.CENTRE["male"])
    v = middle + 0.09 * np.stack([np.sin(az) * np.cos(el), -np.cos(az) * np.cos(el), np.sin(el)], axis=-1).reshape(-1, 3)
    at = np.arange(600).reshape(20, 30)
    a, b, c, d = (x.ravel() for x in (at[:-1, :-1], at[:-1, 1:], at[1:, 1:], at[1:, :-1]))
    tris = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    flat = np.stack([az.ravel(), el.ravel()], 1) @ [[np.cos(turn), -np.sin(turn)], [np.sin(turn), np.cos(turn)]]
    return v, tris, flat[tris]


class Growth(unittest.TestCase):
    """Strands follow the way hair grows, whatever way the pack's texture lies."""

    def test_the_back_and_sides_hang_down_with_no_seam_where_the_texture_turns(self):
        for style in ("parted", "buzzed"):
            for turn in (0.0, 0.8, np.pi / 2):
                v, tris, uv = back_of_a_head(turn)
                uv[: len(uv) // 2] = uv[: len(uv) // 2] @ [[0, 1], [-1, 0]]  # half of it laid the other way
                way = hair.flow(v, tris, uv, style, "male")
                low = v[:, 2] < hair.CENTRE["male"][2] + 0.01
                self.assertGreater((-way[low, 2]).min(), 0.85, (style, turn))
                level = way.reshape(20, 30, 3)
                self.assertGreater((level[:, 1:] * level[:, :-1]).sum(axis=2).min(), 0.95, (style, turn))

    def test_it_runs_out_from_the_crown_and_into_the_knot(self):
        middle = np.array(hair.CENTRE["female"])
        crown = hair.direction(*hair.GROWTH["buzzed"]["crown"])
        round_it = middle + 0.09 * hair.unit(crown + 0.3 * np.array([[1, 0, 0], [-1, 0, 0], [0, 0.5, -1], [0, -1, 0.5]]))
        away = round_it - (middle + 0.09 * crown)
        self.assertTrue(((hair.growth(round_it, "buzzed", "female") * away).sum(axis=1) > 0).all())
        tie = np.array(hair.GROWTH["up"]["ties"])
        p = middle + np.array([[0.05, 0.09, 0.06], [0.09, 0.03, 0.02], [-0.05, 0.09, 0.06]])
        to = middle + np.where(p[:, :1] < 0, [[-1, 1, 1]], [[1, 1, 1]]) * tie
        self.assertTrue(((hair.growth(p, "up", "female") * (to - p)).sum(axis=1) > 0).all())

    def test_every_pack_style_says_how_it_grows(self):
        packs = {n for n, p in catalog.PARTS.items() if "hair_" in n or n == "beard"}
        self.assertEqual(packs, {n for n, p in catalog.PARTS.items() if "grows" in p})
        self.assertEqual({catalog.PARTS[n]["grows"] for n in packs}, set(hair.GROWTH))


class Strands(unittest.TestCase):
    """The first strands read as wood grain: too regular, too strong, too wide (the user's choice came with that fault)."""

    @classmethod
    def setUpClass(cls):
        cls.step = 0.0002
        x, z = np.meshgrid(np.arange(0, 0.096, cls.step), np.arange(0, 0.048, cls.step))
        p = np.stack([x.ravel(), np.full(x.size, 0.10), z.ravel() + 1.65], axis=1)
        cls.field = hair.strands(p, np.broadcast_to([0.0, 0.0, -1.0], p.shape), 0.026).reshape(x.shape)

    def test_they_run_along_the_hair(self):
        across, along = (np.abs(np.diff(self.field, axis=a)).mean() for a in (1, 0))
        self.assertGreater(across, 3 * along)

    def test_they_are_faint_and_gone_at_the_talk_camera(self):
        self.assertLess(hair.STRENGTH, 0.13)
        n = round(hair.TALK_PIXEL / self.step)
        seen = self.field[: 240 // n * n, : 480 // n * n].reshape(240 // n, n, 480 // n, n).mean(axis=(1, 3))
        self.assertLess(hair.STRENGTH * seen.std(), 0.06)

    def test_their_width_and_strength_vary_so_they_are_not_grain(self):
        parts = self.field.reshape(3, 80, 6, 80)
        strong = parts.std(axis=(1, 3))
        self.assertGreater(strong.max() / strong.min(), 1.25)
        crossings = (np.diff(np.sign(self.field), axis=1) != 0).nonzero()[1]
        gaps = np.diff(crossings)
        gaps = gaps[gaps > 0]
        self.assertGreater(gaps.std() / gaps.mean(), 0.6)  # a regular grain is near 0

    def test_nothing_in_the_hair_is_near_black_and_its_edge_is_skin(self):
        rng = np.random.default_rng(2)
        n = 3000
        p = rng.uniform((-0.08, 0.05, 1.65), (0.08, 0.1, 1.78), (n, 3))
        way, noise = np.broadcast_to([0.0, 0.0, -1.0], p.shape), np.full((n, 3), 0.5)
        dye, bare = np.array([0.3, 0.3, 0.3]), np.array([0.6, 0.45, 0.35])

        def look(far, painted, openness, style="parted"):
            return hair.paint(p, way, np.full(n, far), np.where(np.arange(n) % 2, 0.5, painted), np.full(n, openness), noise, dye, style, bare)

        self.assertGreater(look(0.05, 0.0, 0.0).mean(axis=1).min(), 0.3 * look(0.05, 0.5, 1.0).mean())
        for style in hair.GROWTH:
            if style != "beard":
                self.assertGreater(look(0.0, 0.5, 1.0, style)[:, 0].mean(), 0.42, style)
        self.assertLess(look(0.02, 0.5, 1.0)[:, 0].max(), 0.6)


class Beard(unittest.TestCase):
    def test_skin_beside_it_is_filled_and_the_lips_are_bare(self):
        chin = np.stack([np.linspace(0.012, 0.020, 40), np.full(40, -0.10), np.full(40, 1.560)], axis=1)
        edge = chin + [0, 0, -0.006]
        noise = np.full((40, 3), 0.5)
        self.assertGreater(hair.past_pack(chin, edge, noise, hair.GROWTH["beard"]["past"], 0.55).min(), 0.4)
        self.assertGreater(hair.lips(np.array([[0.0, -0.1, 1.584], [0.02, -0.1, 1.586]])).min(), 0.95)
        self.assertLess(hair.lips(np.array([[0.0, -0.1, 1.562], [0.038, -0.1, 1.580]])).max(), 0.05)


class Brows(unittest.TestCase):
    def test_they_are_hairs_over_the_eyes_and_the_same_on_both_sides(self):
        for body, line in hair.BROW.items():
            x, z, half = np.array(line).T
            p = np.stack([x, np.full(len(x), -0.09), z], axis=1)
            cover = hair.brow_cover(p, body)
            self.assertGreater(cover[1:3].min(), 0.4)
            np.testing.assert_allclose(cover, hair.brow_cover(p * [-1, 1, 1], body))
            self.assertLess(hair.brow_cover(p + [0, 0, 0.012], body).max(), 0.02)


class Locks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.made = {style: own.mesh(Ball(), own.STYLES[style], "locks") for style in ("swept", "pinned")}

    def test_hair_grows_the_same_every_time(self):
        for style, before in self.made.items():
            again = own.mesh(Ball(), own.STYLES[style], "locks")
            for key in ("v", "n", "t", "coords"):
                np.testing.assert_array_equal(before[key], again[key])

    def test_no_lock_goes_into_the_skull(self):
        for style, made in self.made.items():
            middles = made["v"].reshape(-1, 3, 3)[:, 1]
            self.assertGreater(Ball().off(middles)[0].min(), 0, style)


class Masses(unittest.TestCase):
    """broad2: big shapes with light and shade in them, and strands that are only paint."""

    @classmethod
    def setUpClass(cls):
        cls.styles = [s for s in own.STYLES if "masses" in own.STYLES[s]]
        cls.made = {s: own.mesh(Ball(), own.STYLES[s], "broad2") for s in cls.styles}

    def test_there_is_a_style_for_each_of_them_and_it_grows_the_same_every_time(self):
        self.assertEqual(len(self.styles), 2)
        for style, before in self.made.items():
            again = own.mesh(Ball(), own.STYLES[style], "broad2")
            for key in ("v", "n", "t", "coords", "src"):
                np.testing.assert_array_equal(before[key], again[key])

    def test_strands_show_close_up_and_average_out_at_the_talk_camera(self):
        """As strong as `locks` paints them, but nothing is left of them in one game pixel."""
        x = np.arange(0, 0.6, 0.0001)
        wide = round(hair.TALK_PIXEL / 0.0001)
        fine = own.fine_strands(x, np.full(x.size, 0.5), 3)
        seen = np.convolve(fine, np.ones(wide) / wide, "valid")
        u = np.linspace(0.2, 0.8, 4000)
        old = np.concatenate([own.strands(u, np.full(u.size, 0.5), k) for k in range(own.VARIANTS)])
        within = np.mean([part.std() / part.mean() for part in old.reshape(own.VARIANTS, -1)])
        self.assertGreater(fine.std() / fine.mean(), 0.75 * within)
        self.assertLess(seen.std() / seen.mean(), 0.045)

    def test_ridges_are_light_and_valleys_dark_and_warm_but_never_near_black(self):
        n = 4000
        x, half = np.linspace(0, 0.4, n), np.full(n, 0.5)
        dye = np.array([0.3, 0.3, 0.3])

        def look(relief, openness):
            return own.colour(dye, x, half, np.full(n, relief), 3, np.full(n, openness)).mean(axis=0)

        ridge, valley = look(1.0, 1.0), look(0.0, 0.45)
        self.assertGreater(ridge.mean(), 1.5 * valley.mean())
        self.assertGreater(valley[0] / valley[2], ridge[0] / ridge[2])
        worst = own.colour(dye, x, np.zeros(n), np.zeros(n), 3, np.zeros(n)).mean()
        self.assertGreater(worst, 0.4 * (ridge.mean() + valley.mean()) / 2)

    def test_nothing_shaped_is_thinner_than_three_game_pixels(self):
        for style, made in self.made.items():
            for start, rows, cols, along in made["locks"]:
                p = made["v"][start:start + rows * cols].reshape(rows, cols, 3)
                wide = np.linalg.norm(np.diff(p, axis=1), axis=2).sum(axis=1)
                self.assertGreaterEqual(wide[along <= own.TIP].min(), own.THINNEST - 1e-6, style)

    def test_every_piece_has_its_own_paint(self):
        """The baked light and shade is each piece's own, so no two may share a place in the texture."""
        for style, made in self.made.items():
            src, piece = np.array(made["src"]), np.array(made["piece"])
            boxes = [(src[piece == k].reshape(-1, 2).min(axis=0), src[piece == k].reshape(-1, 2).max(axis=0)) for k in np.unique(piece)]
            for i, (low, high) in enumerate(boxes):
                for a, b in boxes[:i]:
                    self.assertTrue((low >= b).any() or (high <= a).any(), style)

    def test_hanging_locks_are_round_and_not_blades(self):
        made = self.made[next(s for s in self.styles if "frame" in own.STYLES[s])]
        self.assertGreaterEqual(len(made["hanging"]), 2)
        for start, rows, sides in made["hanging"]:
            p = made["v"][start:start + rows * sides].reshape(rows, sides, 3)[rows // 2]
            size = np.linalg.svd(p - p.mean(axis=0))[1]
            self.assertGreater(size[1], 0.35 * size[0])

    def test_it_lies_on_the_skull(self):
        for style, made in self.made.items():
            self.assertGreater(Ball().off(made["v"])[0].min(), -0.008, style)  # a hanging lock's root is buried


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
        self.assertTrue(catalog.part_errors([{"part": "head"}, {"part": "hair_parted", "way": "locks"}], man))
        self.assertEqual(set(own.STYLES), set(catalog.HAIR_STYLES))

    def test_side_buns_never_go_under_a_hood(self):
        """They stick out through it like horns."""
        head, buns, hood = ({"part": p} for p in ("f_head", "f_hair_buns", "f_hood"))
        woman = catalog.SKELETONS["female"]
        self.assertEqual(catalog.part_errors([head, buns], woman), [])
        self.assertTrue(catalog.part_errors([head, buns, hood], woman))


if __name__ == "__main__":
    unittest.main()
