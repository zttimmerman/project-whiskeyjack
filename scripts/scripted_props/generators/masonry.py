"""Coursed stone shared by the wall, doorway, ledge, floor and stair generators.

Every 4 m piece uses the same bed heights, and each course steps in or out at both tile edges by the same TEETH, so
neighbours interlock like one wall and no straight joint runs up a bay. A piece turned round joins others turned round."""
import numpy as np

TOP = 4.0
BEDS = [0.0, 0.52, 1.10, 1.74, 2.31, 2.92, 3.54, TOP]  # plinth, five courses, coping
TEETH = [0.10, -0.20, 0.16, -0.12, 0.21, -0.16, 0.12]
DENSITY = 80  # texels per metre on the hidden and through faces


def stone(b, left, right, z0, z1, depth, bulge, chip=0.5, fixed=(), region=None, back=None, most=0.5):
    """One through-stone. left and right are its (bottom, top) x. The painted face runs over the worn arris. Points at an
    x listed in `fixed` stay put (tile edges). back: the far face's depth, when it differs. most: the deepest a face may stand."""
    rng = b.rng
    j = 0.012
    ring = [np.array(p) for p in ((left[0], z0), (right[0], z0), (right[1], z1), (left[1], z1))]

    def held(p):
        return any(abs(p[0] - x) < 1e-6 for x in fixed)
    if rng.random() < chip:  # one corner knocked off
        k = rng.integers(4)
        p, a, c = ring[k], ring[k - 1], ring[(k + 1) % 4]
        if not held(p) and not (z0 < 0.05 and p[1] < 0.05):
            cut = rng.uniform(0.06, 0.16)
            ring[k:k + 1] = [p + (a - p) / np.linalg.norm(a - p) * cut, p + (c - p) / np.linalg.norm(c - p) * cut * rng.uniform(0.5, 1.2)]
    ring = [p + (0, rng.uniform(-j, j)) if held(p) else p + rng.uniform(-j, j, 2) for p in ring]
    ring = [np.array([p[0], 0.0 if z0 < 0.05 and p[1] < 0.05 else min(p[1], TOP)]) for p in ring]
    centre = sum(ring) / len(ring)
    regions = [region or b.pick("stone", 8), region or b.pick("stone", 8)]
    lo, hi = np.min(ring, 0), np.max(ring, 0)
    mirror = [False, True] if region else rng.random(2) < 0.5
    rows, flat = [], []
    for side, sign in ((0, -1), (1, 1)):
        d = (depth if side == 0 or back is None else back) + rng.uniform(-0.02, 0.02)
        inset = [p + np.clip(centre - p, -1, 1) / np.maximum(np.abs(centre - p), 0.12) * rng.uniform(0.022, 0.060, 2) for p in ring]
        tilt = rng.uniform(-0.018, 0.018, 2)
        proud = [min(d + bulge + tilt @ np.sign(p - centre) + rng.uniform(-0.008, 0.008), most) for p in inset]
        outer = [(p[0], sign * d * 0.985, p[1]) for p in ring]
        inner = [(p[0], sign * q, p[1]) for p, q in zip(inset, proud)]
        rows += [inner, outer] if side == 0 else [outer, inner]
        flat += [inset, ring] if side == 0 else [ring, inset]
    n = len(ring)

    def face_uv(p, side):
        a, v = (p - lo) / (hi - lo)
        return b.uv(regions[side], 1 - a if mirror[side] else a, 1 - v)
    faces, coords = [], []
    for i in range(3):
        for k in range(n):
            q = (k + 1) % n
            faces.append([i * n + k, i * n + q, (i + 1) * n + q, (i + 1) * n + k])
            if i == 1:  # through the wall's thickness: seen in a doorway's jambs and a niche's cheeks
                along = np.linalg.norm(ring[q] - ring[k])
                across = abs(rows[1][k][1]) + abs(rows[2][k][1])
                r = regions[0] if regions[0].startswith("stone") else "stone0"
                s, t = min(0.9, across * DENSITY / 64), min(0.9, along * DENSITY / 40)
                coords.append([b.uv(r, 0.05, 0.05), b.uv(r, 0.05, 0.05 + t), b.uv(r, 0.05 + s, 0.05 + t), b.uv(r, 0.05 + s, 0.05)])
            else:
                s = 0 if i == 0 else 1
                coords.append([face_uv(flat[r][c], s) for r, c in ((i, k), (i, q), (i + 1, q), (i + 1, k))])
    faces += [list(range(n)), [3 * n + k for k in range(n)]]
    coords += [[face_uv(p, 0) for p in flat[0]], [face_uv(p, 1) for p in flat[3]]]
    b._part([v for r in rows for v in r], faces, coords)


def course(b, z0, z1, spans, depth, bulge, width, missing=(), chip=0.5, stagger=0.0, back=None, most=0.5):
    """Lays stones along each (x0, x1, slope0, slope1) span; slopes shift that end's top edge (a leaning jamb). Joints
    wander, and `stagger` moves them off the course below's, as a fraction of a stone. `missing` stones have fallen out."""
    rng, g = b.rng, 0.008
    laid = 0
    ends = [x for s in spans for x in s[:2]]
    outer = (min(ends), max(ends))
    for x0, x1, s0, s1 in spans:
        n = max(1, round((x1 - x0) / width + rng.uniform(-0.3, 0.3)))
        cuts = np.linspace(x0, x1, n + 1)
        cuts[1:-1] += (rng.uniform(-0.20, 0.20, n - 1) + stagger) * (x1 - x0) / n
        lean = rng.uniform(-0.03, 0.03, n + 1)
        for i in range(n):
            left = (cuts[i] + (g if i else 0), cuts[i] + (g + lean[i] if i else s0))
            right = (cuts[i + 1] - (g if i < n - 1 else 0), cuts[i + 1] + (lean[i + 1] - g if i < n - 1 else s1))
            if laid in missing and 0 < i < n - 1:
                hole(b, [(left[0], z0), (right[0], z0), (right[1], z1), (left[1], z1)], 0.215 + rng.uniform(0, 0.02))
                for side in (-1, 1):
                    s = rng.uniform(0.20, 0.32)
                    b.lump((rng.uniform(left[0] + 0.24, right[0] - 0.24), side * 0.20, z0 + s * 0.4), (s * 1.4, s, s), b.pick("stone", 8))
            else:
                stone(b, left, right, z0 + g, z1 - g, depth + rng.uniform(-0.025, 0.03), bulge, chip, outer, back=back, most=most)
            laid += 1


def hole(b, corners, depth):
    """Packed rubble where a stone has gone. Each face shows its own patch of the picture, so no two holes match."""
    rng = b.rng
    verts = [(x, y, z) for y in (-depth, depth) for x, z in corners]
    faces, uvs = [[0, 1, 2, 3], [4, 5, 6, 7]], []
    for _ in range(2):
        s, t = rng.uniform(0, 0.32), rng.uniform(0, 0.40)
        box = [(s, t), (s + 0.68, t), (s + 0.68, t + 0.60), (s, t + 0.60)]
        turn = int(rng.integers(4)) if rng.random() < 0.5 else 0
        uvs.append([b.uv("rubble", *box[(k + turn) % 4]) for k in range(4)])
    faces += [[k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k] for k in range(4)]
    uvs += [[b.uv("dark", 0, 0), b.uv("dark", 1, 0), b.uv("dark", 1, 1), b.uv("dark", 0, 1)]] * 4
    b._part(verts, faces, uvs)


def core(b, outline, depth, region="rubble", back=None):
    """The mortar and rubble behind the stones: a closed slab over an (x, z) outline."""
    b.loft([[(x, -depth, z) for x, z in outline], [(x, depth if back is None else back, z) for x, z in outline]], region, (region, region))
