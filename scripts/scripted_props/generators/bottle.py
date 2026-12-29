"""A stoppered glass flask, 0.32 m tall: a squat hand-blown body, a cork under a cap of run wax, a cord round the neck and a
vellum tag on it. The draught inside is painted on the glass (atlas "wares"), because materials are opaque."""
import math

import numpy as np

SIDES = 14
SCALE = 1.17  # the shape below is drawn 0.27 m tall; the shipped flask is a little over life size, to be seen from the camera
BODY = [(0.050, 0.0), (0.062, 0.006), (0.072, 0.026), (0.076, 0.054), (0.074, 0.084), (0.064, 0.112), (0.046, 0.134),
        (0.029, 0.150), (0.0215, 0.166), (0.0200, 0.198), (0.0205, 0.212), (0.0290, 0.217), (0.0295, 0.227), (0.0220, 0.231)]


def build(b, variant):
    rng = b.rng
    b.lathe(BODY, SIDES, "vial", dent=0.022, caps=("glass", "glass"))
    # A cork standing proud, and wax poured round it, over the lip and down the neck in uneven runs
    b.lathe([(0.0175, 0.222), (0.0185, 0.240), (0.0205, 0.268), (0.0190, 0.273)], 9, "cork", dent=0.06, caps=("cork", "cork"))
    n = 12
    runs = np.where(rng.random(n) < 0.35, rng.uniform(0.014, 0.024, n), rng.uniform(0.0, 0.005, n))
    turn = [2 * math.pi * k / n for k in range(n)]
    rings = []
    for r, z, hang in ((0.0205, 0.213, 0.9), (0.0265, 0.215, 1), (0.0318, 0.222, 0.3), (0.0310, 0.229, 0), (0.0235, 0.236, 0), (0.0205, 0.241, 0)):
        rings.append([((r - 0.35 * hang * runs[k] * (r > 0.022)) * math.cos(a), (r - 0.35 * hang * runs[k] * (r > 0.022)) * math.sin(a),
                       z - hang * runs[k] + rng.uniform(-0.001, 0.001)) for k, a in enumerate(turn)])
    b.loft(rings, "sealwax", ("sealwax", "sealwax"))
    # Cord: two turns and a knot, its tails hanging down the shoulder
    for z in (0.176, 0.1845):
        ring = [(0.0235 * math.cos(a), 0.0235 * math.sin(a), z + 0.002 * math.sin(a + z * 90)) for a in (2 * math.pi * k / 10 for k in range(10))]
        b.tube(ring, 0.0050, 5, "cord", closed=True, density=700)
    b.lump((0.006, -0.028, 0.180), (0.016, 0.013, 0.017), "cord", 6)
    b.tube([(0.006, -0.030, 0.178), (0.014, -0.040, 0.160), (0.019, -0.058, 0.138), (0.021, -0.071, 0.121)], 0.0028, 5, "cord", ("cord", "cord"), density=700)
    b.tube([(0.004, -0.030, 0.178), (-0.006, -0.041, 0.160), (-0.012, -0.056, 0.143)], [0.0030, 0.0028, 0.0040], 5, "cord", ("cord", "cord"), density=700)
    # The tag lies on the belly, following its slope
    top, low = np.array([0.021, -0.0705, 0.124]), np.array([0.026, -0.0815, 0.066])
    side = np.array([0.0200, 0.0055, 0.0015])
    mid = (top + low) / 2 + (0, -0.003, 0)
    out = np.array([0, -0.0016, 0])
    rings = [[p - side * k + out, p + side * k + out, p + side * k - out, p - side * k - out] for p, k in ((top, 0.62), (top * 0.8 + low * 0.2, 1.0), (mid, 1.03), (low, 0.97))]
    b.loft(rings, "tag", ("tag", "tag"))
    # Its picture is laid on flat from the front, u across and v down
    n = 4 * (len(rings) - 1) + 2
    b.uvs[-n:] = [[b.uv("tag", 0.5 + (np.array(b.verts[i]) - mid) @ side / (2.1 * side @ side), (top[2] - b.verts[i][2]) / (top[2] - low[2]))
                   for i in face] for face in b.faces[-n:]]
    b.deform(lambda p: p * SCALE)
    b.ground()
