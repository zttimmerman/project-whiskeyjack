"""A standing iron brazier: a dented fire bowl in a cage of uneven spikes on three bent legs, heaped with coals."""
import math

import numpy as np


def build(b):
    rng = b.rng
    # Bowl: one closed skin, outside up to a rolled lip, then down the inside
    b.lathe([(0.10, 0.60), (0.24, 0.64), (0.335, 0.76), (0.365, 0.89), (0.385, 0.90), (0.375, 0.935), (0.335, 0.93), (0.30, 0.80)], 11,
            "iron", dent=0.035, caps=("iron", "soot"), wrap=0.25)
    b.lathe([(0.325, 0.83), (0.24, 0.90), (0.08, 0.955)], 9, "embers", dent=0.05, drape="embers")
    for i in range(10):
        a, r = 2.4 * i + rng.uniform(-0.3, 0.3), 0.27 * math.sqrt((i + 0.4) / 10)
        s = rng.uniform(0.09, 0.15)
        b.lump((r * math.cos(a), r * math.sin(a), 0.955 - 0.28 * r + rng.uniform(-0.01, 0.02)), (s, s * 0.8, s * 0.75), "embers" if i % 3 == 0 else "soot")
    for i in range(3):  # burnt billets stuck in the heap
        a = 0.6 + 2.1 * i + rng.uniform(-0.3, 0.3)
        d = np.array([math.cos(a), math.sin(a), 0])
        b.tube([d * -0.06 + (0, 0, 0.90), d * 0.17 + (0, 0, 1.02 + rng.uniform(-0.02, 0.03))], [0.045, 0.034], 5, "soot",
               ("soot", "embers"), rough=0.2, up=(0.1, 0.2, 1))
    # Cage: spikes riveted to the bowl, curling out and up to uneven points; one is broken off, one bent flat
    count, turn = 9, rng.uniform(0, 1)
    broken, bent = rng.permutation(count)[:2]
    for i in range(count):
        a = turn + 2 * math.pi * i / count + rng.uniform(-0.05, 0.05)
        d, s = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
        top = 1.20 + rng.uniform(-0.05, 0.05)
        lean = rng.uniform(-0.02, 0.02)
        path = [d * 0.325 + (0, 0, 0.71), d * 0.392 + (0, 0, 0.87), d * 0.425 + s * lean + (0, 0, 1.03), d * 0.375 + s * lean * 2 + (0, 0, top)]
        radii = [0.034, 0.036, 0.028, 0.004]
        if i == broken:
            path, radii = path[:2] + [d * 0.41 + (0, 0, 0.98)], [0.034, 0.036, 0.026]
        elif i == bent:
            path[3] = d * 0.455 + s * 0.13 + (0, 0, 1.10)
        b.tube(path, radii, 4, "iron", up=d, rough=0.10, flat=0.75, density=140)
    hoop = [(0.408 * math.cos(t) * (1 + rng.uniform(-0.02, 0.02)), 0.408 * math.sin(t) * (1 + rng.uniform(-0.02, 0.02)), 0.985 + rng.uniform(-0.012, 0.012))
            for t in (2 * math.pi * k / 12 for k in range(12))]
    b.tube(hoop, 0.030, 4, "strap", closed=True, flat=0.8, step=0.25)
    # Legs: thick at the knee, pinched at the ankle, splayed to flat feet; a ring ties them halfway
    for i in range(3):
        a = math.pi / 2 + 2 * math.pi * i / 3 + rng.uniform(-0.07, 0.07)
        d = np.array([math.cos(a), math.sin(a), 0])
        path = [d * r + (0, 0, z) for r, z in ((0.20, 0.70), (0.31, 0.60), (0.29, 0.42), (0.20, 0.24), (0.27, 0.09), (0.40, 0.030))]
        b.tube(path, [0.044, 0.066, 0.055, 0.043, 0.046, 0.058], 5, "iron", up=d + (0, 0, 0.6), rough=0.12, density=130)
        b.lump(d * 0.405 + (0, 0, 0.028), (0.17, 0.17, 0.075), "iron")
    ring = [(0.235 * math.cos(t), 0.235 * math.sin(t), 0.34 + rng.uniform(-0.008, 0.008)) for t in (2 * math.pi * k / 9 for k in range(9))]
    b.tube(ring, 0.026, 4, "iron", closed=True, rough=0.1, density=140)
    b.lathe([(0.05, 0.50), (0.085, 0.55), (0.11, 0.63)], 7, "steel", caps=("iron", "iron"))
    b.ground()


def flame(b):
    """The fire placeholder for the trial scene: three leaning tongues. Drawn unshaded there."""
    for x, y, r, h in ((0.0, 0.02, 0.15, 0.62), (-0.12, -0.05, 0.10, 0.40), (0.12, -0.03, 0.09, 0.34)):
        lean = b.jit(0.05, 2)
        rings = []
        for t, k in ((0.0, 0.55), (0.18, 1.0), (0.45, 0.72), (0.75, 0.34), (1.0, 0.03)):
            sway = 0.05 * math.sin(t * 5 + x * 20)
            rings.append([(x + lean[0] * t + sway + r * k * math.cos(q), y + lean[1] * t + r * k * math.sin(q), h * t)
                          for q in (2 * math.pi * i / 6 + t * 1.5 for i in range(6))])
        b.loft(rings, "flame", ("flame", "flame"))
