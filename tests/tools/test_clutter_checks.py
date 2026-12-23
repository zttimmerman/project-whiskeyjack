#!/usr/bin/env python3
"""Tests for scripts/trials/scripted_clutter/check.py (spike-scripted-clutter): each check passes on a sound
closed box and fails on the one defect it exists to catch. Pure Python: python3 tests/tools/test_clutter_checks.py"""
import struct
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "trials" / "scripted_clutter"))
import check  # noqa: E402

SPEC = {"triangle_budget": 40, "size_m": [1, 1, 1], "size_tolerance_m": 0.01, "pivot": "base_center"}
REGIONS = {"wood": [0, 0, 32, 32], "iron": [32, 0, 32, 32]}


def png(size=64, rgb=(77, 71, 64)):
    raw = b"".join(b"\0" + bytes(rgb) * size for _ in range(size))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def box(lo=(-0.5, 0, -0.5), hi=(0.5, 1, 0.5), uv_px=(2, 2, 30, 30)):
    """(positions, uvs, indices), 4 vertices per face, wound outward (glTF: counter-clockwise)."""
    pos, uvs, idx = [], [], []
    x0, y0, x1, y1 = (c / 64 for c in uv_px)
    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        for side in (0, 1):
            corners = [(0, 0), (1, 0), (1, 1), (0, 1)]
            if side == 0:
                corners.reverse()
            base = len(pos)
            for a, b in corners:
                p = [0, 0, 0]
                p[axis] = (lo, hi)[side][axis]
                p[u] = (lo, hi)[a][u]
                p[v] = (lo, hi)[b][v]
                pos.append(tuple(p))
                uvs.append((x1 if a else x0, y1 if b else y0))
            idx += [base, base + 1, base + 2, base, base + 2, base + 3]
    return pos, uvs, idx


def join(*parts):
    pos, uvs, idx = [], [], []
    for p, u, i in parts:
        idx += [k + len(pos) for k in i]
        pos += p
        uvs += u
    return pos, uvs, idx


class ClutterChecks(unittest.TestCase):
    def results(self, mesh, spec=None, **glb):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "t.glb"
            check.write_glb(path, *mesh, image=glb.pop("image", png()), **glb)
            return {r["check"]: r for r in check.check_asset(path, spec or SPEC, REGIONS, 64)}

    def assert_only_fails(self, results, *names):
        self.assertEqual({k for k, r in results.items() if not r["ok"]}, set(names),
                         {k: r["detail"] for k, r in results.items()})

    def test_sound_box_passes_everything(self):
        self.assert_only_fails(self.results(box()))

    def test_over_budget(self):
        self.assert_only_fails(self.results(box(), {**SPEC, "triangle_budget": 11}), "triangles")

    def test_wrong_size(self):
        self.assert_only_fails(self.results(box(hi=(0.5, 1.2, 0.5))), "size")

    def test_floating_pivot(self):
        self.assert_only_fails(self.results(box(lo=(-0.5, 0.2, -0.5), hi=(0.5, 1.2, 0.5))), "pivot")

    def test_missing_face_is_a_hole(self):
        p, u, i = box()
        self.assertFalse(self.results((p[:20], u[:20], i[:30]))["holes"]["ok"])

    def test_inside_out_part(self):
        p, u, i = box()
        self.assert_only_fails(self.results((p, u, i[::-1])), "winding")

    def test_unused_vertex_is_loose(self):
        p, u, i = box()
        self.assert_only_fails(self.results((p + [(0, 0.5, 0)], u + [(0.1, 0.1)], i)), "loose")

    def test_part_touching_nothing_floats(self):
        a = box(hi=(0.5, 0.4, 0.5))
        b = box(lo=(-0.5, 0.6, -0.5))
        self.assert_only_fails(self.results(join(a, b)), "floating_parts")

    def test_crossing_parts_are_attached(self):
        # a beam through a slab: no vertex of either is near the other's surface
        slab = box(hi=(0.5, 0.4, 0.5))
        beam = box(lo=(-0.1, 0.2, -0.1), hi=(0.1, 1.0, 0.1))
        self.assert_only_fails(self.results(join(slab, beam)))

    def test_uv_across_two_regions_bleeds(self):
        self.assert_only_fails(self.results(box(uv_px=(20, 2, 44, 30))), "uv_regions")

    def test_uv_collapsed(self):
        self.assertFalse(self.results(box(uv_px=(5, 5, 5, 5)))["uv_area"]["ok"])

    def test_uneven_texel_density(self):
        p, u, i = box()
        tiny = [(10 / 64 + a / 40, 10 / 64 + b / 40) for a, b in u]
        self.assert_only_fails(self.results((p, u[:12] + tiny[12:], i)), "texel_density")

    def test_flat_region_has_no_texel_density(self):
        # A single-colour region has no texels to stretch
        p, u, i = box()
        tiny = [(34 / 64 + a / 40, 4 / 64 + b / 40) for a, b in u]
        regions = {"wood": REGIONS["wood"], "dark": REGIONS["iron"]}
        with tempfile.TemporaryDirectory() as d:
            check.write_glb(Path(d) / "t.glb", p, u[:12] + tiny[12:], i, image=png())
            r = {x["check"]: x for x in check.check_asset(Path(d) / "t.glb", SPEC, regions, 64)}
        self.assertTrue(r["texel_density"]["ok"], r["texel_density"]["detail"])

    def test_upright_region_painted_upside_down(self):
        # A picture with a top (the tomb relief) must keep it at the top: the relief once shipped head-down
        p, u, i = box()
        spec = {**SPEC, "upright": ["wood"]}
        up = [(4 / 64 + (x + z + 1) * 12 / 64, (28 - y * 24) / 64) for x, y, z in p]
        down = [(a, 32 / 64 - b) for a, b in up]
        self.assertTrue(self.results((p, up, i), spec)["upright"]["ok"])
        self.assertFalse(self.results((p, down, i), spec)["upright"]["ok"])

    def test_oversized_texture(self):
        self.assert_only_fails(self.results(box(), image=png(128)), "texture")

    def test_extra_map(self):
        self.assert_only_fails(self.results(box(), extra_map="normalTexture"), "albedo_only")

    def test_off_palette_region(self):
        self.assertFalse(check.palette_check(png(rgb=(40, 200, 60)), REGIONS)["ok"])
        self.assertTrue(check.palette_check(png(), REGIONS)["ok"])

    def test_tip_must_be_the_thin_end_at_the_top(self):
        spec = {**SPEC, "tip_end": "top"}
        self.assert_only_fails(self.results(box(), spec), "tip_end")
        p, u, i = box()
        spike = [(x * (0.1 if y > 0.5 else 1), y, z * (0.1 if y > 0.5 else 1)) for x, y, z in p]
        r = self.results((spike, u, i), spec)
        self.assertTrue(r["tip_end"]["ok"])

    def test_wall_must_reach_both_tile_edges(self):
        spec = {**SPEC, "tile_x_m": 1.0, "size_tolerance_m": 0.05}
        self.assert_only_fails(self.results(box(), spec))
        self.assert_only_fails(self.results(box(lo=(-0.48, 0, -0.5), hi=(0.48, 1, 0.5)), spec), "tile_edges")


if __name__ == "__main__":
    unittest.main()
