"""The metre rise between a room and its raised end. Variants: stairs (five worn 0.2 m steps, 2 m deep, climbing away from
the front) and ledge (the retaining wall that runs beside them, its back flush with the tile edge)."""
import numpy as np

from generators.masonry import core, course

TEETH = [0.14, -0.18, 0.10, -0.12, 0.16]


def build(b, variant):
    ledge(b) if variant == "ledge" else stairs(b)


def ledge(b):
    course(b, 0.0, 0.46, [(-2 + TEETH[0], 2 + TEETH[0], 0, 0)], 0.27, 0.045, 0.95, back=-0.04)
    course(b, 0.46, 1.0, [(-2 + TEETH[1], 2 + TEETH[1], 0, 0)], 0.33, 0.05, 1.15, chip=0.8, back=-0.04)
    core(b, [(-2, 0.02), (2, 0.02), (2, 0.93), (-2, 0.93)], 0.15, back=0.0)


def stairs(b):
    rng = b.rng
    # Under the steps, so the joints show grit
    core_steps = [(-1.0 + 0.06, 0.01)] + [p for i in range(5) for p in ((-1.0 + 0.4 * i + 0.06, 0.2 * i + 0.13), (-1.0 + 0.4 * (i + 1) + 0.06, 0.2 * i + 0.13))]
    core_steps = [(min(y, 1.0), z) for y, z in core_steps] + [(1.0, 0.01)]
    b.loft([[(x, y, z) for y, z in core_steps] for x in (-2.0, 2.0)], "dark")
    for i in range(5):
        x0, x1 = -2 + TEETH[i], 2 + TEETH[i]
        n = int(rng.integers(3, 5))
        cuts = np.linspace(x0, x1, n + 1)
        cuts[1:-1] += rng.uniform(-0.18, 0.18, n - 1) * 4 / n
        for k in range(n):
            tread(b, cuts[k] + (0.008 if k else 0), cuts[k + 1] - (0.008 if k < n - 1 else 0), -1.0 + 0.4 * i, 0.2 * i)


def tread(b, x0, x1, y0, z0):
    """One long step stone: a rounded nose, dished where feet have fallen for centuries."""
    rng = b.rng
    y1, z1 = min(y0 + 0.47, 1.0), z0 + 0.2 + rng.uniform(-0.006, 0.006)
    z0 = max(0.0, z0 - 0.005)
    out = rng.uniform(-0.012, 0.012) if z0 > 0 else 0.0
    nose = rng.uniform(0.03, 0.055)
    rings = []
    for u in (0.0, 0.05, 0.5, 0.95, 1.0):
        x = x0 + (x1 - x0) * u
        dish = 0.030 * np.exp(-(x / 0.75) ** 2) + rng.uniform(0, 0.005)
        end = 0.012 if u in (0.0, 1.0) else 0.0
        rings.append([(x, y0 + out + end, z0), (x, y0 + out + end, z1 - dish - nose), (x, y0 + out + nose + end, z1 - dish - end), (x, y1, z1 - dish * 0.4 - end), (x, y1, z0)])
    face, top = b.pick("stone", 8), b.pick("flag", 4)
    s = rng.uniform(0, 0.3)
    b.loft(rings, [(face, 0.95, 0.25), (face, 0.25, 0.05), (top, 0.95, 0.35), ("dark", 0, 1), ("dark", 0, 1)], (face, face), (s, s + 0.7))
