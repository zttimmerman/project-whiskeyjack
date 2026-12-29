"""Other coopers' work from the barrel's staves: keg (0.66 m), tun (a big cask lying on two chocks) and tub (wide and low,
its head gone)."""
import math

import numpy as np

from generators import barrel

SCALE = {"keg": (0.66, 0.66), "tun": (1.10, 1.45), "tub": (1.28, 0.58)}  # across, along


def build(b, variant):
    rng = b.rng
    barrel.build(b, "open" if variant == "tub" else "closed")
    across, along = SCALE[variant]
    b.deform(lambda p: np.array([p[0] * across, p[1] * across, p[2] * along]))
    if variant != "tun":
        return
    roll = rng.uniform(0, 2 * math.pi)
    c, s = math.cos(roll), math.sin(roll)
    lie = 0.478 * across + 0.10
    b.deform(lambda p: np.array([p[2] - along / 2, p[0] * c - p[1] * s, p[0] * s + p[1] * c + lie]))
    for x in (-0.42, 0.42):
        for side in (-1, 1):
            b.beam((x + rng.uniform(-0.02, 0.02), side * 0.12, 0.05), (x, side * 0.46, 0.17), 0.16, 0.13, (0, 0, 1), b.pick("plank", 5), jag=0.02)
        b.beam((x, -0.44, 0.07), (x, 0.44, 0.07), 0.14, 0.14, (0, 0, 1), b.pick("plank", 5))
    b.ground()
