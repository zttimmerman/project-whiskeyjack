"""A stave barrel, 1 m tall: bulging staves of uneven width, four forged hoops and a boarded head. Variant open has lost its
head and part of a stave, and shows the dark inside."""
import math

import numpy as np

PROFILE = [(0.0, 0.385), (0.24, 0.455), (0.50, 0.478), (0.76, 0.455), (1.0, 0.385)]
THICK = 0.035


def radius(z):
    return float(np.interp(z, [p[0] for p in PROFILE], [p[1] for p in PROFILE]))


def build(b, variant):
    rng = b.rng
    n = 13
    widths = rng.uniform(0.75, 1.3, n)
    cuts = np.r_[0, np.cumsum(widths)] / widths.sum() * 2 * math.pi
    short = int(rng.integers(n)) if variant == "open" else -1
    for i in range(n):
        a0, a1 = cuts[i] + 0.012, cuts[i + 1] - 0.012
        proud, top = rng.uniform(-0.006, 0.006), 1.0 + rng.uniform(-0.012, 0.014)
        rings = []
        for k, (z, r) in enumerate(PROFILE):
            z = z * top if k else 0.0
            if i == short:
                z *= 0.62
                r = radius(z)
            jag = rng.uniform(-0.07, 0.07) if i == short and k == 4 else 0.0
            pts = [((r + proud) * math.cos(a), (r + proud) * math.sin(a), z + (jag if a == a0 else -jag)) for a in (a0, a1)]
            pts += [((r + proud - THICK) * math.cos(a), (r + proud - THICK) * math.sin(a), z) for a in (a1, a0)]
            rings.append(pts)
        name = b.pick("stave", 4)
        flip = rng.random() < 0.5
        face = (name, 0.97, 0.03) if flip else (name, 0.03, 0.97)
        b.loft(rings, [face, (name, 0.8, 1.0), (name, 0.2, 0.8) if variant == "open" else ("dark", 0, 1), (name, 0.2, 0.0)], ("end0", "end1"),
               (0.0, 1.0) if rng.random() < 0.5 else (1.0, 0.0))
    # Heads: boards set just inside the rim. The core touches the staves, so nothing floats
    b.lathe([(0.375, 0.03), (0.43, 0.24), (0.45, 0.5), (0.43, 0.70), (0.42, 0.74)] if variant == "open" else
            [(0.36, 0.03), (0.43, 0.24), (0.45, 0.5), (0.43, 0.76), (0.365, 0.93)], 13, "dark", caps=("end0", "dark"))
    if variant != "open":
        edges = np.linspace(-0.365, 0.365, 5) + np.r_[0, rng.uniform(-0.02, 0.02, 3), 0]
        turn = rng.uniform(0, math.pi)
        c, s = math.cos(turn), math.sin(turn)
        for i in range(4):
            x0, x1 = edges[i] + 0.004, edges[i + 1] - 0.004
            z = 0.945 + rng.uniform(-0.006, 0.006)
            shape = []
            for x, e in ((x0, 1), ((x0 + x1) / 2, 1), (x1, 1), (x1, -1), ((x0 + x1) / 2, -1), (x0, -1)):
                shape.append((x, e * math.sqrt(max(0.366 ** 2 - x * x, 0.05 ** 2))))
            rings = [[(x * c - y * s, x * s + y * c, h) for x, y in shape] for h in (z - 0.04, z)]
            m = len(shape)
            top = [b.uv("head", 0.5 + y / 0.74, (i + 0.02 + 0.96 * (x - x0) / (x1 - x0)) / 4) for x, y in shape]
            faces = [list(range(m)), [m + k for k in range(m)]] + [[k, (k + 1) % m, m + (k + 1) % m, m + k] for k in range(m)]
            b._part([p for r in rings for p in r], faces, [top, top] + [[b.uv("dark", 0, 0), b.uv("dark", 1, 0), b.uv("dark", 1, 1), b.uv("dark", 0, 1)]] * m)
    for z, h in ((0.085, 0.036), (0.29, 0.030), (0.71, 0.030), (0.905, 0.036)):
        slip, tilt = rng.uniform(-0.012, 0.012), rng.uniform(-0.012, 0.012, 2)
        rings = []
        for k in range(13):
            a = 2 * math.pi * k / 13 + cuts[0]
            zc = z + slip + tilt[0] * math.cos(a) + tilt[1] * math.sin(a)
            grow = 1 / math.cos(math.pi / 13)
            pts = [((radius(zc + dz) + t) * grow * math.cos(a), (radius(zc + dz) + t) * grow * math.sin(a), zc + dz)
                   for dz, t in ((-h, 0.016), (h, 0.016), (h, -0.012), (-h, -0.012))]
            rings.append(pts)
        b.loft(rings, [("strap", 1, 0), ("strap", 0, 0.2), ("strap", 0, 1), ("strap", 0.8, 1)], closed=True, step=1 / 4)
