"""A 4 m crypt wall that tiles in x and is finished on both faces: battered through-stones over a mortar core, a heavy
plinth and coping. The seed picks what breaks it up: a corbelled burial niche with a tomb relief and votive candles, or
a breach where stones have fallen out of the face."""
import numpy as np

from clutter import uv

HALF = 2.0
TOP = 4.0


def stone(b, left, right, z0, z1, depth, bulge, chip=0.5):
    """One through-stone. left and right are its (bottom, top) x. The painted face runs over the worn arris."""
    rng = b.rng
    j = 0.012
    ring = [np.array(p) for p in ((left[0], z0), (right[0], z0), (right[1], z1), (left[1], z1))]
    if rng.random() < chip:  # one corner knocked off
        k = rng.integers(4)
        p, a, c = ring[k], ring[k - 1], ring[(k + 1) % 4]
        cut = rng.uniform(0.06, 0.16)
        ring[k:k + 1] = [p + (a - p) / np.linalg.norm(a - p) * cut, p + (c - p) / np.linalg.norm(c - p) * cut * rng.uniform(0.5, 1.2)]
    ring = [p if abs(abs(p[0]) - HALF) < 1e-6 else p + rng.uniform(-j, j, 2) for p in ring]
    ring = [np.array([p[0], 0.0 if z0 < 0.05 and p[1] < 0.05 else min(p[1], TOP)]) for p in ring]
    centre = sum(ring) / len(ring)
    region = [b.pick("stone", 8), b.pick("stone", 8)]
    lo, hi = np.min(ring, 0), np.max(ring, 0)
    mirror = rng.random(2) < 0.5
    rows, uvs = [], []

    def face_uv(p, side):
        a, v = (p - lo) / (hi - lo)
        return region[side], (1 - a if mirror[side] else a), 1 - v
    for side, sign in ((0, -1), (1, 1)):
        d = depth + rng.uniform(-0.02, 0.02)
        inset = [p + (centre - p) / np.linalg.norm(centre - p) * rng.uniform(0.035, 0.085) for p in ring]
        tilt = rng.uniform(-0.018, 0.018, 2)
        proud = [min(d + bulge + tilt @ np.sign(p - centre) + rng.uniform(-0.008, 0.008), 0.5) for p in inset]
        outer = [(p[0], sign * d * 0.985, p[1]) for p in ring]
        inner = [(p[0], sign * q, p[1]) for p, q in zip(inset, proud)]
        rows += [inner, outer] if side == 0 else [outer, inner]
        uvs += [inset, ring] if side == 0 else [ring, inset]
    n = len(ring)
    verts = [v for r in rows for v in r]
    faces, coords = [], []
    for i in range(3):
        for k in range(n):
            q = (k + 1) % n
            faces.append([i * n + k, i * n + q, (i + 1) * n + q, (i + 1) * n + k])
            if i == 1:
                coords.append([uv("stone_side", 0, k / n), uv("stone_side", 0, (k + 1) / n), uv("stone_side", 1, (k + 1) / n), uv("stone_side", 1, k / n)])
            else:
                s = 0 if i == 0 else 1
                coords.append([uv(*face_uv(uvs[r][c], s)) for r, c in ((i, k), (i, q), (i + 1, q), (i + 1, k))])
    faces += [list(range(n)), [3 * n + k for k in range(n)]]
    coords += [[uv(*face_uv(p, 0)) for p in uvs[0]], [uv(*face_uv(p, 1)) for p in uvs[3]]]
    b._part(verts, faces, coords)


def course(b, z0, z1, spans, depth, bulge, width, skip=(), chip=0.5, stagger=0.0):
    """Lays stones along each (x0, x1, slope0, slope1) span; slopes shift the end's top edge (the niche's corbels).
    stagger moves the joints off the course below's, as a fraction of a stone."""
    rng, g = b.rng, 0.008
    laid = 0
    for x0, x1, s0, s1 in spans:
        n = max(1, round((x1 - x0) / width + rng.uniform(-0.3, 0.3)))
        cuts = np.linspace(x0, x1, n + 1)
        cuts[1:-1] += (rng.uniform(-0.12, 0.12, n - 1) + stagger) * (x1 - x0) / n
        lean = rng.uniform(-0.03, 0.03, n + 1)
        for i in range(n):
            left = (cuts[i] + (g if i else 0), cuts[i] + (g + lean[i] if i else s0))
            right = (cuts[i + 1] - (g if i < n - 1 else 0), cuts[i + 1] + (lean[i + 1] - g if i < n - 1 else s1))
            if laid in skip:  # packed rubble shows where a stone has gone
                core(b, [(left[0], z0), (right[0], z0), (right[1], z1), (left[1], z1)], 0.215 + rng.uniform(0, 0.02))
                for side in (-1, 1):
                    s = rng.uniform(0.20, 0.32)
                    b.lump((rng.uniform(left[0] + 0.24, right[0] - 0.24), side * 0.20, z0 + s * 0.4), (s * 1.4, s, s), b.pick("stone", 8))
            else:
                stone(b, left, right, z0 + g, z1 - g, depth + rng.uniform(-0.025, 0.03), bulge, chip)
            laid += 1


def core(b, outline, depth, region="rubble"):
    b.loft([[(x, -depth, z) for x, z in outline], [(x, depth, z) for x, z in outline]], region, (region, region))


def build(b):
    rng = b.rng
    niche = rng.random() < 0.5
    plinth, coping = 0.52 + rng.uniform(-0.03, 0.03), 3.54 + rng.uniform(-0.03, 0.03)
    beds = np.linspace(plinth, coping, 6)
    beds[1:-1] += rng.uniform(-0.07, 0.07, 4)
    whole = (-HALF, HALF, 0, 0)
    course(b, 0.0, plinth, [whole], 0.44, 0.045, 1.05)

    def opening(z):  # half-width of the niche at a height: straight jambs, then a corbelled point
        return float(np.interp(z, [0, beds[2], beds[3], beds[4]], [0.62, 0.62, 0.45, 0.06]))
    if niche:
        for i in range(5):
            if i < 4:
                w0, w1 = opening(beds[i]), opening(beds[i + 1])
                spans = [(-HALF, -w0, 0, w0 - w1), (w0, HALF, w1 - w0, 0)]
            else:
                spans = [whole]
            course(b, beds[i], beds[i + 1], spans, 0.30, 0.04, 0.75, stagger=0.20 * (-1) ** i)
        for s in (-1, 1):
            w = [(s * 0.002 if x == 0 else s * x, z) for x, z in ((2.0, 0.02), (0, 0.02), (0, plinth - 0.05), (0.66, plinth - 0.05),
                 (0.66, beds[2]), (0.49, beds[3]), (0.10, beds[4]), (0, beds[4] + 0.02), (0, 3.9), (2.0, 3.9))]
            core(b, w, 0.22)
        relief = [(-0.68, plinth - 0.06), (0.68, plinth - 0.06), (0.68, beds[2]), (0.50, beds[3]), (0.12, beds[4] + 0.04), (-0.12, beds[4] + 0.04),
                  (-0.50, beds[3]), (-0.68, beds[2])]
        n, high = len(relief), beds[4] + 0.04
        coords = [[uv("slab", 0.5 + side * x / 1.36, (high - z) / (high - relief[0][1])) for x, z in relief] for side in (1, -1)]
        b._part([(x, y, z) for y in (-0.10, 0.10) for x, z in relief],
                [list(range(n)), [n + k for k in range(n)]] + [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n)],
                coords + [[uv("dark", 0, 0), uv("dark", 1, 0), uv("dark", 1, 1), uv("dark", 0, 1)] for _ in range(n)])
        for side in (-1, 1):  # votive candles burnt down on the ledge
            for x, h in ((-0.42, 0.20), (-0.31, 0.11), (0.38, 0.15)):
                x, r = x + rng.uniform(-0.03, 0.03), rng.uniform(0.032, 0.045)
                b.lathe([(r * 1.5, plinth - 0.03), (r, plinth + 0.05), (r * 0.8, plinth + h * rng.uniform(0.8, 1.2))], 5, "wax", 0.1,
                        (x, side * rng.uniform(0.28, 0.33)), caps=("wax", "wax"))
    else:
        for i in range(5):
            course(b, beds[i], beds[i + 1], [whole], 0.30, 0.04, 0.80, stagger=0.20 * (-1) ** i, skip=tuple(rng.permutation(5)[:1]) if i in (1, 2, 3) else ())
        core(b, [(-HALF, 0.02), (HALF, 0.02), (HALF, 3.9), (-HALF, 3.9)], 0.20)
        for i in range(4):  # what fell out lies along the foot
            x, s = rng.uniform(-1.6, 1.6), rng.uniform(0.18, 0.30)
            b.lump((x, rng.choice([-1, 1]) * 0.42, plinth + s * 0.25), (s * 1.3, s * 0.8, s * 0.8), b.pick("stone", 8))
    course(b, coping, TOP, [whole], 0.43, 0.05, 1.0, chip=0.9)
