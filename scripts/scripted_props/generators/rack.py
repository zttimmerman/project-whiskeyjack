"""A standing weapon rack in worn oak and iron, 1.5 m tall: two posts on braced feet, a trough for butts and a rail of forged
hooks. An axe and two boar spears stand in it; its two pegs at the left take a sword hung by the guard (peg height SWORD_PEG),
which the level adds as its own piece."""
import math

import numpy as np

SWORD_X, SWORD_PEG = -0.30, 1.225
RAIL_Y, RAIL_Z = 0.03, 1.21
HOOK_Y = -0.085  # how far in front of the rail a shaft stands


def build(b, variant):
    rng = b.rng
    for s in (-1, 1):
        x = s * 0.485
        b.beam((x, -0.235, 0.045), (x, 0.235, 0.045), 0.115, 0.09, (0, 0, 1), b.pick("plank", 5), wear=0.25)
        b.beam((x, RAIL_Y, 0.07), (x - s * 0.012, RAIL_Y, 1.46 + rng.uniform(-0.02, 0.02)), 0.10, 0.095, (0, -1, 0.02), b.pick("post", 3), segs=3, square=True, wobble=0.005)
        b.beam((x, -0.195, 0.075), (x - s * 0.004, RAIL_Y - 0.03, 0.46), 0.065, 0.055, (0, -1, 0.5), b.pick("post", 3))
        for z in (0.155, 1.33):  # iron collars on the posts
            rings = []
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                d = np.array([sx, sy, 0.0])
                p = np.array([x - s * 0.012 * z / 1.46, RAIL_Y, z]) + d * 0.058 + (0, 0, rng.uniform(-0.004, 0.004))
                rings.append([p + (0, 0, -0.022), p + (0, 0, 0.022), p - d * 0.014 + (0, 0, 0.022), p - d * 0.014 + (0, 0, -0.022)])
            b.loft(rings, [("strap", 1, 0), ("strap", 0, 0.2), ("strap", 0, 1), ("strap", 0.8, 1)], closed=True, step=1 / 4)
    # Rails, and the trough: a bed board with a lip nailed to its front
    b.beam((-0.545, RAIL_Y - 0.02, RAIL_Z + 0.006), (0.55, RAIL_Y - 0.02, RAIL_Z - 0.008), 0.125, 0.060, (0, -1, 0), b.pick("plank", 5), segs=3, wobble=0.006)
    b.beam((-0.46, RAIL_Y, 0.66), (0.46, RAIL_Y, 0.652), 0.095, 0.045, (0, -1, 0), b.pick("plank", 5), segs=2, wobble=0.006)
    b.beam((-0.54, -0.055, 0.215), (0.54, -0.055, 0.215), 0.24, 0.045, (0, 0, 1), b.pick("plank", 5), segs=2)
    b.beam((-0.555, -0.178, 0.245), (0.55, -0.178, 0.240), 0.115, 0.035, (0, -1, 0), b.pick("plank", 5), segs=2, wobble=0.005)
    # Two pegs for a sword's guard
    for s in (-1, 1):
        x = SWORD_X + s * 0.048
        b.tube([(x, RAIL_Y - 0.04, SWORD_PEG - 0.014), (x, HOOK_Y - 0.01, SWORD_PEG - 0.010), (x, HOOK_Y - 0.035, SWORD_PEG + 0.018)], [0.012, 0.010, 0.008], 5, "iron", density=300)
    hook(b, 0.02)
    hook(b, 0.215)
    hook(b, 0.375)
    axe(b, 0.02)
    spear(b, 0.215, 1.67, 0.012)
    spear(b, 0.375, 1.55, -0.02)
    b.ground()


def hook(b, x):
    """A forged U that keeps a shaft against the rail."""
    y0 = RAIL_Y - 0.045
    b.tube([(x - 0.040, y0, RAIL_Z), (x - 0.038, HOOK_Y - 0.010, RAIL_Z), (x - 0.018, HOOK_Y - 0.034, RAIL_Z + 0.002),
            (x + 0.018, HOOK_Y - 0.034, RAIL_Z + 0.002), (x + 0.038, HOOK_Y - 0.010, RAIL_Z), (x + 0.040, y0, RAIL_Z)],
           0.0095, 4, "iron", density=300)


def shaft(b, x, top, lean, r):
    """A round haft from the trough to `top`, through its hook. Returns a point at a height on its centre line."""
    foot = np.array([x + lean, HOOK_Y - 0.012, 0.222])
    head = np.array([x - lean * 0.3, HOOK_Y, top])
    at = lambda z: foot + (head - foot) * (z - foot[2]) / (head[2] - foot[2])
    b.tube([at(z) + (b.rng.uniform(-0.003, 0.003), 0, 0) for z in np.linspace(0.222, top, 5)], r, 6, b.pick("post", 3), ("end0", "end1"), rough=0.05, up=(0, 1, 0))
    return at


def spear(b, x, tip, lean):
    """A boar spear: a broad leaf blade with a midrib, a socket and two lugs."""
    at = shaft(b, x, tip - 0.34, lean, 0.0175)
    base = tip - 0.38
    b.tube([at(z) for z in (base, base + 0.08, base + 0.135)], [0.0245, 0.0210, 0.0140], 6, "steel", ("steel", "steel"), up=(0, 1, 0))
    lug = at(base + 0.050)
    b.beam(lug + (-0.064, 0, 0.014), lug + (0.064, 0, 0.014), 0.024, 0.016, (0, -1, 0), "steel", ends=("steel", "steel"), jag=0, wobble=0.002)
    rings = []
    for u, half, thick in ((0.0, 0.012, 0.0100), (0.18, 0.041, 0.0095), (0.36, 0.0455, 0.0085), (0.70, 0.027, 0.0060), (1.0, 0.0014, 0.0010)):
        p = at(base + 0.12 + u * 0.26)
        nick = b.rng.uniform(0, 0.0035, 2)
        rings.append([p + d for d in ((-half + nick[0], 0, 0), (0, -thick, 0), (half - nick[1], 0, 0), (0, thick, 0))])
    b.loft(rings, [("blade", 0, 0.26), ("blade", 0.74, 1), ("blade", 1, 0.74), ("blade", 0.26, 0)], ("steel", "steel"))


def axe(b, x):
    """A bearded axe, head up, its edge to the left."""
    at = shaft(b, x, 1.49, 0.006, 0.0180)
    c = at(1.415)
    b.beam(c + (0.038, 0, 0), c + (-0.022, 0, 0), 0.072, 0.050, (0, -1, 0), "steel", ends=("steel", "steel"), jag=0, wobble=0.001, wear=0.25)
    rings = []  # from the eye out to the edge: a thin neck, then the bit flares and the beard drops
    for dx, up, down, thick in ((-0.012, 0.030, -0.030, 0.0190), (-0.055, 0.028, -0.034, 0.0120), (-0.095, 0.046, -0.080, 0.0080), (-0.140, 0.074, -0.138, 0.0050), (-0.163, 0.066, -0.130, 0.0008)):
        lip = 0.12 * (up - down)
        rings.append([c + d for d in ((dx, 0, up), (dx, -thick, up - lip), (dx, -thick, down + lip), (dx, 0, down), (dx, thick, down + lip), (dx, thick, up - lip))])
    b.loft(rings[:4], "steel", ("steel", "steel"))
    bright = ("blade", 0.0, 0.10)  # the ground edge, paler than the cheek
    b.loft([[p + (0.002, 0, 0) for p in rings[3]], rings[4]], [bright] * 6, ("steel", "steel"))
    for z in (0.60, 0.67, 0.74):  # leather turns on the grip
        b.tube([at(z), at(z + 0.045)], [0.0225, 0.0210], 6, "leather", ("leather", "leather"), up=(0, 1, 0))
