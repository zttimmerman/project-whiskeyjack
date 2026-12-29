"""The sealed way out: two oak leaves that fill the crypt doorway, shut by three broad iron straps across both, with ring
pulls."""
import math

import numpy as np

HIGH = 2.90


def build(b, variant):
    rng = b.rng

    def half(z):
        return 1.235 - 0.022 * z
    b.beam((0, 0, 0.04), (0, 0, HIGH - 0.05), 2.30, 0.07, (0, -1, 0), "dark", wobble=0, wear=0.02, ends=("dark", "dark"), jag=0)
    for s in (-1, 1):
        cuts = np.linspace(0.012, 1.0, 5)
        cuts[1:-1] += rng.uniform(-0.035, 0.035, 3)
        for i in range(4):
            u, w = (cuts[i] + cuts[i + 1]) / 2, (cuts[i + 1] - cuts[i]) * half(1.4) - 0.010
            top = HIGH - (rng.uniform(0.0, 0.02))
            low = 0.012 + (rng.uniform(0.03, 0.10) if rng.random() < 0.4 else 0)  # rotted off short
            out = rng.uniform(-0.008, 0.008)
            b.beam((s * u * half(low), out, low), (s * u * half(top), out, top), w, 0.13, (0, -1, 0), b.pick("plank", 7), segs=2, wobble=0.005,
                   taper=half(top) / half(low), jag=0.012)
    for z in (0.52, 1.36, 2.22):  # the three lines
        for face in (-1, 1):
            tilt = rng.uniform(-0.012, 0.012)
            for s in (-1, 1):
                z0 = z + rng.uniform(-0.008, 0.008)
                b.beam((s * 0.03, face * 0.078, z0), (s * (half(z) - 0.05), face * 0.078, z0 + tilt), 0.15, 0.035, (0, face, 0), "strap", wobble=0.003, segs=2)
    for face in (-1, 1):
        for s in (-1, 1):
            c = np.array([s * 0.24, face * 0.085, 1.08])
            b.lump(c + (0, 0, 0.11), (0.10, 0.10, 0.10), "iron")
            ring = [c + (0.095 * math.cos(t), face * 0.012, 0.095 * math.sin(t)) for t in (2 * math.pi * k / 9 for k in range(9))]
            b.tube(ring, 0.016, 4, "iron", closed=True, up=(0, 1, 0), density=140)
    b.ground()
