"""A one-handed arming sword: a notched, fullered blade, a drooping iron guard, a wrapped grip and a wheel pommel.
Pommel at the origin, blade along +Z (the held-prop convention), flat of the blade facing -Y."""
import math

import numpy as np

GRIP_CENTRE = 0.105  # m above the pommel end; make_held.gd seats this in the fist


def build(b, variant):
    rng = b.rng
    guard, tip = 0.165, 0.92
    rings = []
    # Nicks are narrow: each is three close-set sections, only the middle one cut in, on one edge
    where = np.array([0.36, 0.52, 0.57, 0.73]) + rng.uniform(-0.018, 0.018, 4)
    notches = {float(z): (side, rng.uniform(0.0025, 0.0070)) for z, side in zip(where, rng.permutation([0, 0, 0, 1]))}
    zs = sorted([guard - 0.012, guard + 0.03, 0.27, 0.44, 0.645, 0.80, 0.86, 0.897, tip]
                + [z + s for z in notches for s in (-0.007, 0.0, 0.009)])
    for z in zs:
        u = (z - guard) / (tip - guard)
        half = np.interp(u, [0, 0.70, 0.84, 0.93, 0.97, 1.0], [0.0265, 0.0215, 0.0185, 0.0125, 0.0070, 0.0010])
        thick = np.interp(u, [0, 0.8, 1.0], [0.0058, 0.0040, 0.0008])
        fuller = np.interp(u, [0, 0.60, 0.70], [0.45, 0.50, 1.0])
        bow = 0.0025 * math.sin(3 * u)  # a slight set from hard use
        side, cut = notches.get(z, (0, 0.0))
        nick = [half - rng.uniform(0, 0.0007) - (cut if side == k else 0) for k in range(2)]
        r = half * 0.40
        rings.append([(-nick[0], bow, z), (-r, bow - thick, z), (0, bow - thick * fuller, z), (r, bow - thick, z), (nick[1], bow, z),
                      (r, bow + thick, z), (0, bow + thick * fuller, z), (-r, bow + thick, z)])
    b.loft(rings, [("blade", 0, 0.34), ("blade", 0.34, 0.5), ("blade", 0.5, 0.66), ("blade", 0.66, 1),
                   ("blade", 1, 0.66), ("blade", 0.66, 0.5), ("blade", 0.5, 0.34), ("blade", 0.34, 0)], ("steel", "steel"))
    # Guard: a hammered bar, arms drooping toward the blade and swelling at the ends, one knocked lower
    arms = []
    for t in np.linspace(-1, 1, 9):
        droop = 0.020 * abs(t) ** 1.8 * (1.5 if t > 0 else 1.0)
        arms.append((t * 0.098, 0, guard + droop))
    b.tube(arms, [0.0170, 0.0125, 0.0100, 0.0115, 0.0165, 0.0115, 0.0100, 0.0125, 0.0180], 6, "iron", ("steel", "steel"), up=(0, 1, 0), rough=0.10, density=400)
    # Grip: leather cord over wood, each turn a ridge, thicker in the middle
    turns, rings = 9, []
    for i in range(turns + 1):
        u = i / turns
        r = (0.0125 + 0.0030 * math.sin(math.pi * u)) * (1.08 if i % 2 else 0.95)
        rings.append([(1.18 * r * math.cos(q), 0.88 * r * math.sin(q), 0.045 + u * 0.115 + 0.002 * math.sin(q)) for q in (2 * math.pi * k / 7 for k in range(7))])
    b.loft(rings, "leather", ("leather", "leather"))
    for z in (0.047, 0.152):  # worn brass collars
        b.lathe([(0.0150, z - 0.005), (0.0175, z), (0.0150, z + 0.006)], 7, "brass", dent=0.05, caps=("brass", "brass"))
    # Wheel pommel, its axis along Y, with a raised boss on each face
    rings = []
    for y, r in ((-0.0205, 0.009), (-0.0175, 0.0165), (-0.0095, 0.0265), (0.0095, 0.0265), (0.0175, 0.0165), (0.0205, 0.009)):
        rings.append([(r * math.cos(q) * (1 + 0.04 * math.sin(3 * q)), y, 0.0265 + r * math.sin(q)) for q in (2 * math.pi * k / 10 for k in range(10))])
    b.loft(rings, "steel", ("brass", "brass"))
    b.ground()
