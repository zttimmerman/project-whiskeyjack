#!/usr/bin/env python3
"""The UI's drawn pictures, from the art bible's palette: the themes' 9-slice panels, and the slot symbols.

    python3 scripts/tools/make_ui_textures.py            # write assets/textures/ui/**/*.png
    python3 scripts/tools/make_ui_textures.py --check    # the committed ones match this script (CI, validate job)

Seeded and stdlib only: the same script gives the same pixels. Each texture is a corner margin, a tile and a margin.
The theme draws corners at their own size and repeats the edges and the middle (AXIS_STRETCH_MODE_TILE_FIT), so all
noise repeats over TILE pixels and nothing stretches however wide the panel is.
"""
import argparse
import random
import struct
import sys
import zlib
from pathlib import Path

import ui_symbols

OUT = Path(__file__).resolve().parents[2] / "assets" / "textures" / "ui"
TILE = 128
SEED = 7
OLD_BONE, BARROW_OAK, SADDLE = (0xCC, 0xB4, 0x84), (0x8C, 0x59, 0x33), (0x4A, 0x2A, 0x10)
PEAT, IRON, GOLD, SLATE = (0x2E, 0x29, 0x26), (0x24, 0x24, 0x24), (0x9C, 0x7A, 0x2E), (0x73, 0x6B, 0x66)
BLACK = (0, 0, 0)


def mix(a, b, t):
    t = min(max(t, 0.0), 1.0)
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def shade(c, k):
    return tuple(min(max(x * k, 0.0), 255.0) for x in c)


class Noise:
    """Smooth value noise, -1 to 1, that repeats every TILE pixels both ways."""

    def __init__(self, seed, cells):
        rng = random.Random("%d/%d/%d" % (SEED, seed, cells))
        self.n = cells
        self.v = [[rng.uniform(-1, 1) for _ in range(cells)] for _ in range(cells)]

    def __call__(self, x, y):
        fx, fy = (x % TILE) * self.n / TILE, (y % TILE) * self.n / TILE
        i, j = int(fx), int(fy)
        u, v = fx - i, fy - j
        u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        a, b = self.v[j % self.n], self.v[(j + 1) % self.n]
        i0, i1 = i % self.n, (i + 1) % self.n
        return (a[i0] * (1 - u) + a[i1] * u) * (1 - v) + (b[i0] * (1 - u) + b[i1] * u) * v


def fbm(seed, cells, octaves):
    layers = [(Noise(seed + k, cells * 2 ** k), 0.5 ** k) for k in range(octaves)]
    total = sum(w for _, w in layers)
    return lambda x, y: sum(n(x, y) * w for n, w in layers) / total


def panel(margin, pixel):
    """Rows of RGBA; pixel(x, y, ex, ey) gets the distances to the nearest side and to the nearest top or bottom."""
    size = 2 * margin + TILE
    rows = []
    for y in range(size):
        row = []
        for x in range(size):
            r, g, b, a = pixel(x, y, min(x, size - 1 - x), min(y, size - 1 - y))
            row.append(tuple(int(round(min(max(c, 0), 255))) for c in (r, g, b, a * 255)))
        rows.append(row)
    return rows


def iron():
    """A worn iron band, a stitched leather strip inside it, a quiet dark field; a riveted plate on each corner."""
    margin, size = 32, 64 + TILE
    grain, wear, blotch = fbm(1, 32, 2), fbm(2, 8, 3), fbm(3, 4, 2)
    field = mix(PEAT, IRON, 0.6)

    def metal(x, y, d, width, lit):
        c = mix(IRON, SLATE, 0.32 + 0.16 * wear(x, y) + 0.08 * grain(x, y))
        c = mix(c, SADDLE, max(0.0, blotch(x, y) - 0.25) * 0.9)  # rust
        if d == 0:
            return shade(c, 0.35)
        if d == 1:
            return shade(mix(c, SLATE, 0.45 + 0.3 * wear(x, y)), 1.25 if lit else 0.8)
        if d >= width - 1:
            return shade(c, 0.45)
        return c

    def pixel(x, y, ex, ey):
        d = min(ex, ey)
        lit = (y if ey <= ex else x) < size / 2  # light from the top left
        # Corner plate: a square with its inner corner cut, and one rivet
        plate = max(ex, ey) <= 23 and ex + ey <= 38
        if plate:
            rx, ry = ex - 10.5, ey - 10.5
            r = (rx * rx + ry * ry) ** 0.5
            if r < 4.2:
                up = -(ry if y < size / 2 else -ry) - (rx if x < size / 2 else -rx)
                return (*shade(mix(GOLD, IRON, 0.25), 0.95 + 0.09 * up), 1.0)
            edge = min(23 - max(ex, ey), 38 - ex - ey)
            c = shade(metal(x, y, d, 99, lit), 1.12 if r > 5.2 else 0.5)
            if edge == 0:
                c = shade(c, 0.4)
            elif edge == 1:
                c = shade(c, 1.2)
            return (*c, 1.0)
        if d < 8:
            return (*metal(x, y, d, 8, lit), 1.0)
        if d < 17:
            along = x if ey <= ex else y
            c = shade(mix(SADDLE, PEAT, 0.35 + 0.25 * wear(x, y)), 0.95 + 0.12 * grain(x, y))
            if d in (12, 13) and (along - margin) % 8 < 5:  # stitches, 16 to a tile
                c = mix(c, OLD_BONE, 0.36 if d == 12 else 0.16)
            if d == 8 or d == 16:
                c = shade(c, 0.5)
            return (*c, 1.0)
        # The field: flat but for a shadow under the strip, and a little of the game showing through
        shadow = max(0.0, 1.0 - (d - 17) / 9.0)
        return (*shade(field, 1.0 - 0.45 * shadow + 0.03 * wear(x, y)), 0.93 + 0.07 * shadow)

    return panel(margin, pixel)


def parchment():
    """An aged sheet: an uneven, browned edge, faint mottling, and a soft shadow round it."""
    margin = 36
    ragged, fine, mottle, fibre = fbm(11, 8, 3), fbm(12, 32, 2), fbm(13, 3, 3), fbm(14, 64, 1)
    sheet = shade(OLD_BONE, 0.93)

    def pixel(x, y, ex, ey):
        # The sheet's edge is 7 px in, give or take; its corners are worn round
        cx, cy = max(0.0, 15 - ex), max(0.0, 15 - ey)
        d = min(ex, ey) if not (cx and cy) else 15 - (cx * cx + cy * cy) ** 0.5
        inside = d - 7 - 2.6 * ragged(x, y) - 0.8 * fine(x, y)
        cover = min(max(inside + 0.5, 0.0), 1.0)
        shadow = 0.5 * min(max(d / 7.0, 0.0), 1.0) ** 2
        c = shade(sheet, 1.0 + 0.045 * mottle(x, y) + 0.02 * fibre(x, y) + 0.015 * fine(x, y))
        c = mix(c, BARROW_OAK, 0.55 * max(0.0, 1.0 - inside / 16.0) ** 1.6 + 0.05 * max(0.0, mottle(x + 40, y)))
        c = mix(c, SADDLE, 0.75 * max(0.0, 1.0 - inside / 3.2))  # the browned rim
        alpha = cover + shadow * (1 - cover)
        return (*mix(BLACK, c, cover / alpha if alpha else 0), alpha)

    return panel(margin, pixel)


def leather():
    """A raised plate of saddle leather, stitched round, lit from the top left, with its shadow on what's under it."""
    margin, size = 30, 60 + TILE
    grain, wear, blotch = fbm(21, 32, 2), fbm(22, 8, 3), fbm(23, 4, 2)
    hide = mix(mix(SADDLE, BARROW_OAK, 0.18), PEAT, 0.25)

    def pixel(x, y, ex, ey):
        d = min(ex, ey)
        lit = (y if ey <= ex else x) < size / 2
        # Its corners are cut, and the shadow fills the last 5 px round it
        inside = min(d - 5, (ex + ey - 18) * 0.7)
        if inside < 0:
            return (*BLACK, 0.55 * max(0.0, 1.0 + inside / 6.0) ** 1.5)
        c = shade(hide, 1.0 + 0.1 * wear(x, y) + 0.06 * grain(x, y) + 0.07 * blotch(x, y))
        if inside < 1:
            c = shade(c, 0.4)
        elif inside < 3:
            c = shade(mix(c, OLD_BONE, 0.16 if lit else 0.0), 1.2 if lit else 0.6)
        elif 7 <= inside < 9:
            along = x if ey <= ex else y
            c = mix(c, OLD_BONE, 0.42) if (along - margin) % 8 < 5 else shade(c, 0.8)
        elif 9 <= inside < 10:
            c = shade(c, 0.75)
        return (*c, 1.0)

    return panel(margin, pixel)


SYMBOL_SIZE = 128


def symbol(name):
    """One symbol in old bone; the menu dims it for an empty slot."""
    rows = ui_symbols.coverage(ui_symbols.SYMBOLS[name], SYMBOL_SIZE)
    return [[(*OLD_BONE, int(round(a * 255))) for a in row] for row in rows]


TEXTURES = {"panel_iron.png": iron, "panel_parchment.png": parchment, "panel_leather.png": leather}
TEXTURES.update({"symbols/%s.png" % name: (lambda name=name: symbol(name)) for name in ui_symbols.SYMBOLS})


def write_png(path, rows):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
    raw = b"".join(b"\0" + b"".join(bytes(p) for p in row) for row in rows)
    head = struct.pack(">IIBBBBB", len(rows[0]), len(rows), 8, 6, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def raw_pixels(path):
    """The unpacked IDAT of a PNG this script wrote (its rows are unfiltered)."""
    data, at, packed = path.read_bytes(), 8, b""
    while at < len(data):
        n = struct.unpack(">I", data[at:at + 4])[0]
        if data[at + 4:at + 8] == b"IDAT":
            packed += data[at + 8:at + 8 + n]
        at += 12 + n
    return zlib.decompress(packed)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true")
    check = ap.parse_args().check
    stale = []
    for name, make in TEXTURES.items():
        rows, path = make(), OUT / name
        if check:
            want = b"".join(b"\0" + b"".join(bytes(p) for p in row) for row in rows)
            if not path.exists() or raw_pixels(path) != want:
                stale.append(name)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            write_png(path, rows)
            print("wrote", path)
    for name in stale:
        print("::error::%s is stale: run scripts/tools/make_ui_textures.py" % name)
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
