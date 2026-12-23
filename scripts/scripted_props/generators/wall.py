"""Crypt walls on the 4 m grid, finished on both faces: battered through-stones over a mortar core, a heavy plinth and
coping. Variants: plain, breach (stones fallen out of the face), half (2 m), doorway, and the burial niches: sealed
(the Keepers' marked slab, bone charms), levy (the slab, and the dead soldier's blade stood before it) and broken (the
slab snapped from inside)."""
import numpy as np

from atlas import SLAB_OUTLINE
from generators.masonry import BEDS, TEETH, TOP, core, course, stone

PLINTH, COPING = BEDS[1], BEDS[6]
SLABS = {"sealed": (0, 1), "levy": (2, 0), "broken": (1, 2)}  # the slab painting on each face
DOOR_HALF = 1.25  # 2.5 m clear at the floor


def build(b, variant):
    half = 1.0 if variant == "half" else 2.0
    if variant == "doorway":
        return doorway(b)
    if variant in ("sealed", "levy", "broken"):
        return niche(b, variant)
    rng = b.rng
    holes = rng.permutation([1, 2, 3, 4])[:rng.integers(1, 3)] if variant == "breach" else ()
    for i in range(7):
        whole = [(-half + TEETH[i], half + TEETH[i], 0, 0)]
        if i == 0:
            course(b, BEDS[0], BEDS[1], whole, 0.44, 0.045, 1.05)
        elif i == 6:
            course(b, BEDS[6], TOP, whole, 0.43, 0.05, 1.0, chip=0.9)
        else:
            gone = (int(rng.integers(1, 4)),) if i in holes else ()
            course(b, BEDS[i], BEDS[i + 1], whole, 0.30, 0.04, 0.80, stagger=0.20 * (-1) ** i, missing=gone)
    core(b, [(-half, 0.02), (half, 0.02), (half, 3.9), (-half, 3.9)], 0.20)
    if variant == "breach":
        for _ in range(4):  # what fell out lies along the plinth
            x, s = rng.uniform(-1.6, 1.6), rng.uniform(0.18, 0.30)
            b.lump((x, rng.choice([-1, 1]) * 0.36, PLINTH + s * 0.25), (s * 1.3, s * 0.8, s * 0.8), b.pick("stone", 8))


def doorway(b):
    """Two stacked jambs that lean in under one long lintel, cut with the three lines."""
    lean = [DOOR_HALF - 0.022 * z for z in BEDS]
    for i in range(5):
        depth, bulge = (0.44, 0.045) if i == 0 else (0.34, 0.04)
        spans = [(-2 + TEETH[i], -lean[i], 0, lean[i] - lean[i + 1]), (lean[i], 2 + TEETH[i], lean[i + 1] - lean[i], 0)]
        course(b, BEDS[i], BEDS[i + 1], spans, depth, bulge, 0.85, chip=0.35)
    ends = (-2 + TEETH[5], 2 + TEETH[5])
    reach = 1.62
    stone(b, (ends[0], ends[0]), (-reach - 0.008, -reach - 0.03), BEDS[5] + 0.008, BEDS[6] - 0.008, 0.30, 0.04, 0, ends)
    stone(b, (reach + 0.008, reach + 0.03), (ends[1], ends[1]), BEDS[5] + 0.008, BEDS[6] - 0.008, 0.30, 0.04, 0, ends)
    stone(b, (-reach, -reach), (reach, reach), BEDS[5], BEDS[6] - 0.008, 0.40, 0.055, 0, region="lintel")
    course(b, BEDS[6], TOP, [(-2 + TEETH[6], 2 + TEETH[6], 0, 0)], 0.43, 0.05, 1.0, chip=0.9)
    for s in (-1, 1):
        core(b, [(s * x, z) for x, z in ((2.0, 0.02), (1.40, 0.02), (1.40, 2.96), (1.98, 2.96))], 0.20)
    core(b, [(-2, 2.94), (2, 2.94), (2, 3.9), (-2, 3.9)], 0.19)


def niche(b, variant):
    rng = b.rng
    wide = [0.70 - 0.030 * z for z in BEDS]  # the opening's half width: jambs lean in under the lintel
    course(b, 0.0, PLINTH, [(-2 + TEETH[0], 2 + TEETH[0], 0, 0)], 0.44, 0.045, 1.3)
    for i in range(1, 5):
        spans = [(-2 + TEETH[i], -wide[i], 0, wide[i] - wide[i + 1]), (wide[i], 2 + TEETH[i], wide[i + 1] - wide[i], 0)]
        course(b, BEDS[i], BEDS[i + 1], spans, 0.30, 0.04, 0.92, stagger=0.18 * (-1) ** i, chip=0.3)
    ends, reach = (-2 + TEETH[5], 2 + TEETH[5]), 1.02
    for x0, x1 in ((ends[0], -reach), (reach, ends[1])):
        stone(b, (x0, x0), (x1, x1), BEDS[5] + 0.008, BEDS[6] - 0.008, 0.30, 0.04, 0, ends)
    stone(b, (-reach + 0.01, -reach + 0.03), (reach - 0.01, reach - 0.03), BEDS[5], BEDS[6] - 0.01, 0.38, 0.05, 1.0)
    course(b, COPING, TOP, [(-2 + TEETH[6], 2 + TEETH[6], 0, 0)], 0.43, 0.05, 1.0, chip=0.9)
    for s in (-1, 1):
        core(b, [(s * x, z) for x, z in ((2.0, 0.02), (0.72, 0.02), (0.72, 2.96), (1.98, 2.96))], 0.22)
    core(b, [(-2, 2.94), (2, 2.94), (2, 3.9), (-2, 3.9)], 0.21)
    core(b, [(-0.72, 0.02), (0.72, 0.02), (0.72, PLINTH - 0.03), (-0.72, PLINTH - 0.03)], 0.30, "stone_side")
    core(b, [(-0.74, PLINTH - 0.05), (0.74, PLINTH - 0.05), (0.74, 2.97), (-0.74, 2.97)], 0.03, "dark")
    for side in (-1, 1):
        slab(b, side, variant)
        candles(b, side)
    if variant == "sealed":
        charms(b, -1)
        charms(b, 1)
    elif variant == "levy":
        blade(b, -1, rng.uniform(0.36, 0.42))
        blade(b, 1, rng.uniform(0.36, 0.42))


def slab(b, side, variant):
    """The dead stand behind this: an upright slab, head and shoulders, set back in the opening and leaning on it."""
    rng = b.rng
    low, high, half = PLINTH - 0.04, 2.84, 0.565
    region = f"slab{SLABS[variant][side > 0]}"
    points = [(x * half * s, 1 - f) for s, order in ((1, SLAB_OUTLINE), (-1, SLAB_OUTLINE[::-1])) for f, x in order]
    points = [(x + rng.uniform(-0.012, 0.012), v + (rng.uniform(-0.008, 0.008) if v > 0 else 0)) for x, v in points]
    if variant == "broken":  # snapped through the marks: the lower part still stands, the rest lies on the ledge
        cut = [(half * 0.93, 0.47), (half * 0.42, 0.535), (half * 0.12, 0.49), (-half * 0.28, 0.63), (-half * 0.66, 0.60), (-half * 0.93, 0.70)]
        points = [points[len(SLAB_OUTLINE) - 1], *cut, points[len(SLAB_OUTLINE)]]
    n = len(points)
    lean = rng.uniform(0.015, 0.035)

    def at(x, v, out):
        return x, side * (out + lean * (1 - v)), low + v * (high - low)
    rows = []
    for out, shrink in ((0.02, 1.0), (0.135, 1.0), (0.165, 0.975 if variant == "broken" else 0.94)):
        mid = (0, 0.25) if variant == "broken" else np.mean(points, 0)
        rows.append([(mid[0] + (x - mid[0]) * shrink, (mid[1] + (v - mid[1]) * shrink) if 0 < v else v, out) for x, v in points])

    def pic(p):
        return b.uv(region, 0.5 - side * p[0] / (2 * half), 1 - p[1])
    faces = [[n * i + k, n * i + (k + 1) % n, n * (i + 1) + (k + 1) % n, n * (i + 1) + k] for i in range(2) for k in range(n)]
    coords = []
    for i in range(2):
        for k in range(n):
            q = (k + 1) % n
            coords.append([b.uv("dark", 0, 0), b.uv("dark", 1, 0), b.uv("dark", 1, 1), b.uv("dark", 0, 1)] if i == 0
                          else [pic(rows[i][k]), pic(rows[i][q]), pic(rows[i + 1][q]), pic(rows[i + 1][k])])
    faces += [list(range(n)), [2 * n + k for k in range(n)]]
    coords += [[b.uv("dark", 0.5 + p[0] / 2, p[1]) for p in rows[0]], [pic(p) for p in rows[2]]]
    b._part([at(*p) for r in rows for p in r], faces, coords)
    if variant == "broken":
        for x, s in ((-0.24, 0.40), (0.10, 0.27), (0.32, 0.36)):
            x += rng.uniform(-0.05, 0.05)
            b.lump((x, side * rng.uniform(0.26, 0.33), PLINTH + s * 0.24), (s * 1.3, s * 0.6, s * 0.65), b.pick("stone", 8))


def candles(b, side):
    """Votive candles burnt down on the ledge, clear of the slab's middle."""
    rng = b.rng
    for x, h in ((-0.50, 0.20), (0.55, 0.13)):
        x, r = side * x + rng.uniform(-0.02, 0.02), rng.uniform(0.032, 0.045)
        b.lathe([(r * 1.5, PLINTH - 0.03), (r, PLINTH + 0.05), (r * 0.8, PLINTH + h * rng.uniform(0.8, 1.2))], 5, "wax", 0.1,
                (x, side * rng.uniform(0.33, 0.37)), caps=("wax", "wax"))


def charms(b, side):
    """Bone charms on a sagging cord between the jambs, under the lintel and over the slab's head."""
    rng = b.rng
    ends = [np.array([s * 0.66, side * 0.27, 2.80 + rng.uniform(-0.05, 0.05)]) for s in (-1, 1)]
    sag = rng.uniform(0.16, 0.24)

    def on(t):
        return ends[0] * (1 - t) + ends[1] * t - np.array([0, 0, sag * 4 * t * (1 - t)])
    b.tube([on(t) for t in np.linspace(0, 1, 5)], 0.010, 3, "wrap", ("dark", "dark"))
    for t in np.linspace(0.14, 0.86, 5) + rng.uniform(-0.04, 0.04, 5):
        top, long = on(t), rng.uniform(0.15, 0.30)
        foot = top - np.array([rng.uniform(-0.03, 0.03), 0, long])
        r = rng.uniform(0.017, 0.024)
        b.tube([top + (0, 0, 0.012), top * 0.72 + foot * 0.28, foot], [r * 1.25, r * 0.7, r * 1.5], 4, "bone", ("bone", "bone"), up=(0, 1, 0), rough=0.15)


def blade(b, side, x):
    """A Levy Blade stood point down on the ledge, leaning on the jamb: broad, jagged, no crossguard."""
    rng = b.rng
    foot = np.array([side * (x - 0.05), side * 0.36, PLINTH - 0.02])
    head = np.array([side * (x + 0.10), side * 0.25, PLINTH + 0.86])
    d = (head - foot) / np.linalg.norm(head - foot)
    across = np.cross(d, (0, side, 0))
    across /= np.linalg.norm(across)
    out = np.cross(across, d)
    rings = []
    for u, w in ((0.0, 0.012), (0.10, 0.052), (0.22, 0.086), (0.34, 0.090), (0.46, 0.079), (0.58, 0.070), (0.66, 0.040)):
        p = foot + d * u * 0.90
        l, r = w * rng.uniform(0.72, 1.12), w * rng.uniform(0.72, 1.12)  # a ragged, notched edge
        rings.append([p - across * l, p + out * 0.014, p + across * r, p - out * 0.014])
    b.loft(rings, [("levy_blade", 0, 0.5), ("levy_blade", 0.5, 1), ("levy_blade", 1, 0.5), ("levy_blade", 0.5, 0)], ("levy_blade", "levy_blade"), (1, 0))
    b.tube([foot + d * u for u in (0.58, 0.68, 0.79)], [0.026, 0.030, 0.026], 5, "wrap", ("wrap", "wrap"), rough=0.1)
    b.lump(foot + d * 0.81, (0.075, 0.075, 0.07), "bone", 5)
