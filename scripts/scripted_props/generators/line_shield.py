"""The Frontier Line's shield: five upright boards in a shallow curve round his arm, an iron rim, the Notch painted on the
front, two battens and two straps behind. The arm lies behind it (+Y), pointing down, the hand lowest. The back of its
middle board lies at y -CENTRE; make_held_props.gd seats it by HALF_HIGH, CENTRE and shield.ARM."""
import math

import numpy as np

from generators.shield import ARM, strap

HALF_WIDE = 0.20
HALF_HIGH = 0.30
BEND = 0.50  # m, the curve's radius: the sides fall back towards him
THICK = 0.016
CORNER = 0.035
CENTRE = 0.060  # m from the back of the boards to the middle of the whole depth, straps and all
BATTEN = 0.240


def back(x, z=0.0):
    """How far the boards fall back towards him here, as a depth behind the middle: strap() takes it negative."""
    return x * x / (2 * BEND)


def top(x):
    """Half the height at x: the corners are rounded."""
    over = max(0.0, abs(x) - (HALF_WIDE - CORNER))
    return HALF_HIGH - CORNER + math.sqrt(max(CORNER ** 2 - over ** 2, 0))


def board(b, x0, x1, region):
    """One board, upright. The front wears its own strip of the painted face, so the Notch runs across the joints."""
    slip = b.rng.uniform(-0.0025, 0.0025)
    xs, rows = np.linspace(x0, x1, 3), np.linspace(-1, 1, 4)
    n, m = len(xs), len(rows)
    k = n * m
    verts = []
    for front in (True, False):
        for t in rows:
            for x in xs:
                worn = 0.005 if front and x != xs[1] else 0  # the long edges are worn down: each joint is a groove
                verts.append((x, back(x) - (THICK - worn + slip if front else 0), t * top(x)))

    def face(i):
        x, _, z = verts[i]
        return b.uv("line_face", 0.5 + x / (2 * HALF_WIDE), 0.5 - z / (2 * HALF_HIGH))

    def behind(i, across=None):
        x, _, z = verts[i]
        return b.uv(region, 0.04 + 0.92 * (x - x0) / (x1 - x0) if across is None else across, 0.5 - z / (2 * HALF_HIGH))
    faces, uvs = [], []
    for r in range(m - 1):
        for c in range(n - 1):
            i = r * n + c
            for ids, uv in (((i, i + 1, i + n + 1, i + n), face), ((k + i, k + i + 1, k + i + n + 1, k + i + n), behind)):
                faces.append(list(ids))
                uvs.append([uv(j) for j in ids])
    ring = list(range(n)) + [r * n + n - 1 for r in range(1, m)] + [(m - 1) * n + c for c in range(n - 2, -1, -1)] + [
        r * n for r in range(m - 2, 0, -1)]
    for p, q in zip(ring, ring[1:] + ring[:1]):
        faces.append([p, q, k + q, k + p])
        if p % n == q % n:  # a long edge: a strip a few pixels in
            uvs.append([behind(p, 0.0), behind(q, 0.0), behind(q, 0.12), behind(p, 0.12)])
        else:
            a, c = ((verts[j][0] - x0) / (x1 - x0) for j in (p, q))
            uvs.append([b.uv(region, a, 0.0), b.uv(region, c, 0.0), b.uv(region, c, 0.03), b.uv(region, a, 0.03)])
    b._part(verts, faces, uvs)


def build(b, variant):
    rng = b.rng
    # The joints stand where atlas.py paints them, a fifth of the width each
    cuts = np.linspace(-1, 1, 6) * (HALF_WIDE - 0.003)
    for i in range(5):
        board(b, cuts[i] + 0.0008, cuts[i + 1] - 0.0008, f"upright{rng.integers(3)}")
    # The rim: along the top and bottom in three steps, so it follows the curve, and round each corner in two
    path = []
    for cx, cz, start in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for turn in (0, 45, 90):
            q = math.radians(start + turn)
            path.append((cx * (HALF_WIDE - CORNER) + CORNER * math.cos(q), cz * (HALF_HIGH - CORNER) + CORNER * math.sin(q)))
        if cx * cz > 0:
            path += [(cx * x, cz * HALF_HIGH) for x in (0.07, -0.07)]
        else:
            path += [(cx * HALF_WIDE, cz * z) for z in (0.09, -0.09)]
    b.tube([(x, back(x) - THICK / 2, z) for x, z in path], 0.0125, 6, "iron", closed=True, up=(0, 1, 0), rough=0.07, density=240)
    # Rivets where the straps and battens are nailed through
    for z in (BATTEN, -BATTEN):
        for x in (-0.157, -0.079, 0.0, 0.079, 0.157):  # one to a board
            b.lump((x + rng.uniform(-0.004, 0.004), back(x) - THICK - 0.003, z), (0.017, 0.012, 0.017), "steel", 5)
    for z in (-BATTEN, BATTEN):
        x = HALF_WIDE - 0.035
        for side in (-1, 1):  # in two halves, meeting at the middle, to follow the curve
            b.beam((0, -0.001, z), (side * x, back(x) - 0.001, z), 0.040, 0.024, (0, 1, 0), "post0", segs=1, ends=("dark", "dark"), jag=0.0, wobble=0.001)
    strap(b, 0.075, 0.045, 0.078, ARM + 0.072, sink=lambda x, z: -back(x))
    strap(b, -0.160, 0.026, 0.070, ARM + 0.026, sink=lambda x, z: -back(x))
    b.deform(lambda p: np.array([p[0], p[1] - CENTRE, p[2] + HALF_HIGH]))
    b.ground()
