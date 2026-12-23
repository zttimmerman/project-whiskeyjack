"""A 1 m iron-bound crate: boards on corner posts over a dark core, a skewed lid, one board broken or gone."""
import numpy as np


def build(b, variant):
    rng = b.rng
    half = 0.44
    b.beam((0, 0, 0.07), (0, 0, 0.90), 0.80, 0.80, (0, -1, 0), "dark", wobble=0, wear=0.02, ends=("dark", "dark"), jag=0)
    for sx in (-1, 1):  # skids it stands on
        b.beam((sx * 0.31, -0.47, 0.035), (sx * 0.31, 0.47, 0.035), 0.13, 0.07, (0, 0, -1), b.pick("plank", 7))
    for sx in (-1, 1):  # corner posts, proud of the boards
        for sy in (-1, 1):
            x, y = sx * (half - 0.015), sy * (half - 0.015)
            top = 0.90 + rng.uniform(-0.02, 0.03)
            b.beam((x, y, 0.05), (x + rng.uniform(-0.01, 0.01), y, top), 0.125, 0.125, (sx, sy * 0.02, 0), b.pick("post", 3), segs=2, square=True)
    broken = rng.choice([0, 1, 3]), rng.integers(1, 3)  # (side, row) of the smashed board
    braced = rng.permutation([k for k in range(4) if k != broken[0]])[:rng.integers(1, 4)]
    for side in range(4):
        turn = np.array([[0, 1], [-1, 0]]) if side % 2 else np.eye(2)
        turn = turn * (1 if side < 2 else -1)

        def at(u, out, z):
            x, y = turn @ np.array([u, -out])
            return x, y, z
        face = at(0, 1, 0)
        cuts = np.linspace(0.07, 0.88, 5)
        cuts[1:-1] += rng.uniform(-0.035, 0.035, 3)
        for row in range(4):
            z0, z1 = cuts[row] + rng.uniform(0.003, 0.010), cuts[row + 1] - rng.uniform(0.003, 0.012)
            z, w, tilt = (z0 + z1) / 2, z1 - z0, rng.uniform(-0.012, 0.012)
            out = half - 0.03 + rng.uniform(-0.008, 0.012)
            region = b.pick("plank", 7)
            if (side, row) == broken:  # two splintered stubs with the dark showing between
                gap = rng.uniform(-0.12, 0.05)
                b.beam(at(-0.42, out, z), at(gap, out - 0.02, z + 0.02), w, 0.045, face, region, ends=("end0", "end1"), jag=0.09, taper=0.75)
                b.beam(at(0.42, out, z), at(gap + 0.24, out - 0.035, z - 0.03), w, 0.045, face, region, jag=0.09, taper=0.55)
            else:
                b.beam(at(-0.42, out, z - tilt), at(0.42, out, z + tilt), w, 0.045, face, region, wobble=0.006)
        if side in braced:
            s = rng.choice([-1, 1])
            b.beam(at(-0.36 * s, half + 0.012, 0.13), at(0.36 * s, half + 0.012, 0.80), 0.12, 0.04, face, b.pick("plank", 5))
    # Lid boards run front to back; one has slipped askew and one is snapped short
    slipped, snapped = rng.permutation(5)[:2]
    edges = np.linspace(-0.485, 0.485, 6)
    edges[1:-1] += rng.uniform(-0.025, 0.025, 4)
    for i in range(5):
        x, w = (edges[i] + edges[i + 1]) / 2, edges[i + 1] - edges[i] - rng.uniform(0.006, 0.014)
        z = 0.915 + rng.uniform(-0.006, 0.006)
        y0, y1, skew = -0.485 + rng.uniform(-0.015, 0.02), 0.485 + rng.uniform(-0.02, 0.015), rng.uniform(-0.008, 0.008)
        if i == slipped:
            skew, z = rng.uniform(0.04, 0.10) * rng.choice([-1, 1]), z + 0.022
            x = min(max(x, -0.33), 0.33)
        jag = 0.02
        if i == snapped:
            y0, jag = rng.uniform(-0.18, 0.0), 0.10
        b.beam((x - skew, y0, z), (x + skew, y1, z), w, 0.05, (0, 0, 1), b.pick("plank", 7), jag=jag, wobble=0.006)
    y = rng.uniform(0.20, 0.27)
    b.beam((-0.47, y, 0.965), (0.47, y + rng.uniform(-0.04, 0.04), 0.965), 0.12, 0.045, (0, 0, 1), b.pick("plank", 5))
    # Two forged straps round the body, dented in between the corners
    for z in (0.20 + rng.uniform(-0.02, 0.02), 0.73 + rng.uniform(-0.02, 0.02)):
        hoop = []
        for sx, sy, mx, my in ((-1, -1, 0, -1), (1, -1, 1, 0), (1, 1, 0, 1), (-1, 1, -1, 0)):
            hoop.append((sx * 0.500, sy * 0.500, z + rng.uniform(-0.006, 0.006)))
            dent = 0.497 - rng.uniform(0, 0.018)
            hoop.append((mx * dent, my * dent, z + rng.uniform(-0.010, 0.010)))
        rings = []
        for x, y, h in hoop:
            corner = abs(x) > 0.1 and abs(y) > 0.1
            d = np.array([x, y, 0]) / (abs(x) if corner else np.hypot(x, y))
            p = np.array([x, y, h])
            rings.append([p + (0, 0, -0.036), p + (0, 0, 0.036), p - d * 0.05 + (0, 0, 0.036), p - d * 0.05 + (0, 0, -0.036)])
        b.loft(rings, [("strap", 1, 0), ("strap", 0, 0.2), ("strap", 0, 1), ("strap", 0.8, 1)], closed=True, step=0.5)
    lean = rng.uniform(0.012, 0.032, 2) * rng.choice([-1, 1], 2)
    sag = rng.uniform(0.006, 0.014)
    b.deform(lambda p: p + (lean[0] * p[2], lean[1] * p[2], 0) + np.array([p[0], p[1], 0]) * sag * np.sin(np.pi * min(max(p[2], 0), 1)))
    b.ground()
