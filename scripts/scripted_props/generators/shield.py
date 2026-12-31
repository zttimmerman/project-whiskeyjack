"""A round wooden shield: five oak planks in a shallow dome, an iron rim, a riveted iron boss, two battens behind, and the
two straps his arm goes through. Its back lies at y 0 with the arm behind it (+Y), pointing down, the hand lowest.
make_held_props.gd seats it by RADIUS and ARM."""
import math

import numpy as np

RADIUS = 0.31
ARM = 0.068  # m from the back of the boards to the middle of the forearm: his sleeve is up to 0.065 thick there
DOME = 0.030
THICK = 0.016


def dome(x, z):
    """How far the boards stand forward of the rim here."""
    return DOME * (1 - min(1.0, (x * x + z * z) / RADIUS ** 2))


def plank(b, x0, x1, region):
    """One board, its ends cut to the circle, bent with the dome, its grain running up."""
    slip = b.rng.uniform(-0.0025, 0.0025)
    xs, rows = np.linspace(x0, x1, 3), np.linspace(-1, 1, 5)
    n, m = len(xs), len(rows)
    verts, faces, uvs = [], [], []
    for front in (True, False):
        for t in rows:
            for x in xs:
                z = t * math.sqrt(max(RADIUS ** 2 - x * x, 0))
                # The long front edges are worn down, so each joint shows as a groove
                worn = 0.005 if front and x != xs[1] else 0
                verts.append((x, -dome(x, z) - (THICK - worn + slip if front else 0), z))

    def uv(i):
        x, _, z = verts[i]
        return b.uv(region, (z + RADIUS) / (2 * RADIUS), 0.04 + 0.92 * (x - x0) / (x1 - x0))

    def quad(*ids):
        faces.append(list(ids))
        uvs.append([uv(i) for i in ids])
    k = n * m
    for r in range(m - 1):
        for c in range(n - 1):
            i = r * n + c
            quad(i, i + 1, i + n + 1, i + n)
            quad(k + i, k + i + 1, k + i + n + 1, k + i + n)
    ring = [c for c in range(n)] + [r * n + n - 1 for r in range(1, m)] + [(m - 1) * n + c for c in range(n - 2, -1, -1)] + [r * n for r in range(m - 2, 0, -1)]
    for p, q in zip(ring, ring[1:] + ring[:1]):
        faces.append([p, q, k + q, k + p])
        # The edges are thin: a strip of the plank's own picture, a few pixels in
        z = [(verts[i][2] + RADIUS) / (2 * RADIUS) for i in (p, q)]
        x = [(verts[i][0] - x0) / (x1 - x0) for i in (p, q)]
        if p % n == q % n:
            uvs.append([b.uv(region, z[0], 0.0), b.uv(region, z[1], 0.0), b.uv(region, z[1], 0.12), b.uv(region, z[0], 0.12)])
        else:
            uvs.append([b.uv(region, 0.0, x[0]), b.uv(region, 0.0, x[1]), b.uv(region, 0.03, x[1]), b.uv(region, 0.03, x[0])])
    b._part(verts, faces, uvs)


def strap(b, z, wide, half, deep, tilt=0.0, sink=dome):
    """A leather band from the boards round his arm and back, `half` to each side of it and `deep` behind the boards.
    sink: how far the boards stand forward of y 0 at (x, z), so the ends reach into them."""
    rings = []
    for q in np.linspace(0, math.pi, 9):
        c, s = math.cos(q), math.sin(q)
        out = np.array([c * half, s ** 0.7 * deep if s > 0 else 0.0])
        way = np.array([c, max(s, 0.0)]) * 0.0045
        up = z + tilt * c
        rings.append([(*(out - way), up - wide / 2), (*(out + way), up - wide / 2), (*(out + way), up + wide / 2), (*(out - way), up + wide / 2)])
    # Its two ends run into the boards
    for ring in (rings[0], rings[-1]):
        x, z0 = ring[0][0], ring[0][2]
        ring[:] = [(p[0], -sink(x, z0) - 0.006, p[2]) for p in ring]
    # Between two turns of the atlas's wrapped leather, or the band comes out striped
    b.loft(rings, [("leather", 0.27, 0.73)] * 4, ("leather", "leather"), (0.075, 0.12))


def build(b, variant):
    rng = b.rng
    cuts = np.linspace(-0.985, 0.985, 6) * RADIUS
    cuts[1:-1] += rng.uniform(-0.010, 0.010, 4)
    for i, region in enumerate(rng.permutation(7)[:5]):
        plank(b, cuts[i] + 0.001, cuts[i + 1] - 0.001, f"plank{region}")
    around = [2 * math.pi * k / 24 for k in range(24)]
    b.tube([(RADIUS * math.cos(q), -THICK / 2, RADIUS * math.sin(q)) for q in around], 0.0135, 6, "iron", closed=True, up=(0, 1, 0), rough=0.06, density=240)
    # The boss: a flange nailed to the boards and a hammered dome
    front = -DOME - THICK
    rings = []
    for r, out in ((0.092, -0.006), (0.090, 0.006), (0.066, 0.009), (0.060, 0.027), (0.042, 0.046), (0.016, 0.056)):
        rings.append([(r * math.cos(q) * (1 + rng.uniform(-0.015, 0.015)), front - out, r * math.sin(q) * (1 + rng.uniform(-0.015, 0.015)))
                      for q in (2 * math.pi * (k + 0.5) / 12 for k in range(12))])
    b.loft(rings, "iron", ("iron", "steel"))
    for k in range(5):
        q = 2 * math.pi * (k + 0.25) / 5
        b.lump((0.079 * math.cos(q), front - 0.008, 0.079 * math.sin(q)), (0.015, 0.012, 0.015), "steel", 4)
    # Two battens hold the boards together behind
    for z in (-0.135, 0.150):
        half = math.sqrt(RADIUS ** 2 - z * z) - 0.035
        b.beam((-half, 0.0 - dome(half, z) * 0.5, z), (half, 0.0 - dome(half, z) * 0.5, z), 0.042, 0.022, (0, 1, 0), b.pick("post", 3), segs=1, jag=0.006, wobble=0.002)
    strap(b, 0.075, 0.045, 0.078, ARM + 0.072)
    strap(b, -0.190, 0.026, 0.070, ARM + 0.026)
    b.deform(lambda p: np.array([p[0], p[1], p[2] + RADIUS]))
    b.ground()
