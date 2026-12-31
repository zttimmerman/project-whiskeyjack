"""The plain symbols the menus show for an empty gear slot, or an item without a picture, as shapes to fill.

Drawn by make_ui_textures.py. Each symbol is a list of steps on a 64-unit square, y down: ("add" | "cut", outline).
For a new slot, add a symbol under the slot's name here and rerun it.
"""
import math

UNITS = 64


def box(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def oval(cx, cy, rx, ry=None, steps=48):
    ry = rx if ry is None else ry
    turn = 2 * math.pi / steps
    return [(cx + rx * math.cos(i * turn), cy + ry * math.sin(i * turn)) for i in range(steps)]


def turned(steps, degrees):
    """The steps turned about the middle of the square."""
    c, s, m = math.cos(math.radians(degrees)), math.sin(math.radians(degrees)), UNITS / 2
    return [(op, [(m + (x - m) * c - (y - m) * s, m + (x - m) * s + (y - m) * c) for x, y in outline])
            for op, outline in steps]


SYMBOLS = {
    "weapon": turned([
        ("add", [(32, -4), (36.5, 4), (36.5, 43), (27.5, 43), (27.5, 4)]),
        ("cut", box(31.3, 6, 32.7, 38)),
        ("add", box(19, 43, 45, 48)),
        ("add", box(29.5, 48, 34.5, 60)),
        ("add", oval(32, 63, 4.5)),
    ], 45),
    "helmet": [
        ("add", oval(32, 28, 20, 23)),
        ("add", [(12, 28), (52, 28), (51, 50), (39, 59), (25, 59), (13, 50)]),
        ("cut", box(18, 30, 46, 35.5)),
        ("cut", box(30, 35, 34, 53)),
    ],
    "chest": [
        ("add", [(22, 7), (26, 13), (32, 15), (38, 13), (42, 7), (54, 13), (60, 31), (49, 35), (46, 28), (47, 58),
                 (17, 58), (18, 28), (15, 35), (4, 31), (10, 13)]),
        ("cut", box(17, 43, 47, 45.5)),
        ("cut", box(31, 15, 33, 43)),
    ],
    "legs": [
        ("add", [(17, 5), (47, 5), (51, 59), (37, 59), (32, 25), (27, 59), (13, 59)]),
        ("cut", box(15, 12, 49, 14.5)),
    ],
    "boots": [
        ("add", [(18, 5), (38, 5), (37, 34), (51, 42), (57, 49), (57, 58), (16, 58), (19, 34)]),
        ("cut", box(15, 13, 40, 15.5)),
        ("cut", box(15, 51, 58, 53)),
    ],
    "belt": [
        ("add", box(3, 25, 61, 39)),
        ("cut", box(20, 16, 46, 48)),
        ("add", box(22, 18, 44, 46)),
        ("cut", box(27, 23, 39, 41)),
        ("add", box(24, 30.5, 48, 33.5)),
    ],
    "gloves": [
        ("add", [(20, 43), (45, 43), (50, 60), (15, 60)]),
        ("add", box(20, 20, 45, 40)),
        ("add", box(20, 9, 25.4, 24)),
        ("add", box(26.6, 5, 32, 24)),
        ("add", box(33.2, 6, 38.6, 24)),
        ("add", box(39.8, 11, 45, 24)),
        ("add", [(45, 27), (54, 18), (59, 23), (45, 39)]),
    ],
    "cloak": [
        ("add", [(25, 5), (39, 5), (45, 14), (57, 55), (46, 60), (39, 56), (32, 60), (25, 56), (18, 60), (7, 55),
                 (19, 14)]),
        ("cut", [(31, 18), (33, 18), (38, 57), (32, 61), (26, 57)]),
        ("cut", box(18, 13, 46, 15)),
    ],
    "necklace": [
        ("add", oval(32, 23, 23, 20)),
        ("cut", oval(32, 21, 19.5, 17.5)),
        ("add", [(32, 38), (41, 49), (32, 62), (23, 49)]),
    ],
    "ring": [
        ("add", oval(32, 41, 20)),
        ("cut", oval(32, 41, 14)),
        ("add", [(24, 3), (40, 3), (46, 11), (32, 25), (18, 11)]),
        ("cut", box(18, 10.3, 46, 11.7)),
    ],
    "off_hand": [
        ("add", [(10, 9), (32, 4), (54, 9), (53, 33), (45, 49), (32, 61), (19, 49), (11, 33)]),
        ("cut", box(30.8, 10, 33.2, 54)),
        ("cut", box(15, 26.8, 49, 29.2)),
    ],
    "supplies": [
        ("add", box(26, 3, 38, 9)),
        ("add", box(28, 10.5, 36, 26)),
        ("add", oval(32, 42, 19)),
        ("cut", box(16, 35, 48, 37.5)),
    ],
    "keys": turned([
        ("add", oval(32, 13, 14)),
        ("cut", oval(32, 13, 7.5)),
        ("add", box(29.3, 26, 34.7, 64)),
        ("add", box(34, 49, 44, 53.5)),
        ("add", box(34, 58, 42, 62.5)),
    ], 45),
    # A slot with no symbol yet
    "other": [
        ("add", [(32, 8), (56, 32), (32, 56), (8, 32)]),
        ("cut", [(32, 17), (47, 32), (32, 47), (17, 32)]),
    ],
}


def coverage(steps, size, sub=4):
    """Rows of 0 to 1: how much of each pixel the symbol covers. `sub` scanlines a pixel, exact along each."""
    rows = [[0.0] * size for _ in range(size)]
    k = size / UNITS
    for op, outline in steps:
        points = [(x * k, y * k) for x, y in outline]
        for y in range(size):
            row = [0.0] * size
            for s in range(sub):
                at = y + (s + 0.5) / sub
                cuts = sorted(x0 + (at - y0) * (x1 - x0) / (y1 - y0)
                              for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]) if (y0 <= at) != (y1 <= at))
                for a, b in zip(cuts[::2], cuts[1::2]):
                    a, b = max(a, 0.0), min(b, float(size))
                    for x in range(int(a), min(math.ceil(b), size)):
                        row[x] += max(0.0, min(b, x + 1) - max(a, x)) / sub
            old = rows[y]
            rows[y] = [max(o, n) if op == "add" else min(o, 1.0 - n) for o, n in zip(old, row)]
    return rows
