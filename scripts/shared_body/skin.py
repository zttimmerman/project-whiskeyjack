"""Shared body: skin with form in it. The packs' heads are smooth and evenly coloured, so in the game's soft light they read
as clay beside clothes whose folds, seams and wear are painted. This paints the same into the skin: the planes of a face,
how closed in each spot is (baked), broken-up colour, dirt, and a man's shaven beard.

Every shadow is soft-edged and the same on both sides, and none has a light behind it, so it holds under any torch. Positions
are on the female head, as in aging.py; a man's is read through its landmarks (faces.to_reference).
"""
import aging
import numpy as np
from aging import blob, smooth

# (points on their left side, half width, strength): what is always darker on a face, and what always catches light
SHADOWS = (
    (((0.0120, 1.668), (0.0115, 1.650), (0.0125, 1.634)), 0.0060, 0.30),  # beside the bridge of the nose
    (((0.016, 1.667), (0.030, 1.6695), (0.047, 1.665)), 0.0065, 0.24),  # under the brow
    (((0.020, 1.6585), (0.033, 1.6635), (0.049, 1.6600)), 0.0022, 0.30),  # the lid's crease
    (((0.018, 1.647), (0.030, 1.640), (0.044, 1.642)), 0.0050, 0.15),  # under the eye
    (((0.0165, 1.622), (0.0205, 1.615), (0.0195, 1.607)), 0.0030, 0.34),  # round the nostril's wing
    (((0.0, 1.6030), (0.014, 1.6040)), 0.0050, 0.30),  # under the nose
    (((0.021, 1.612), (0.029, 1.598), (0.033, 1.587)), 0.0050, 0.17),  # nose to mouth
    (((0.069, 1.702), (0.066, 1.682)), 0.0130, 0.18),  # the temple
    (((0.0, 1.5838), (0.014, 1.5845), (0.026, 1.5850)), 0.0020, 0.42),  # between the lips
    (((0.027, 1.5845), (0.031, 1.5810)), 0.0045, 0.28),  # the mouth's corner
    (((0.0, 1.5710), (0.016, 1.5725)), 0.0055, 0.32),  # under the lower lip
    (((0.0, 1.601), (0.0, 1.593)), 0.0024, 0.14),  # the groove above the lip
)
LIGHTS = (
    (((0.0, 1.656), (0.0, 1.622)), 0.0045, 0.18),  # the nose's ridge
    (((0.029, 1.632), (0.046, 1.636), (0.063, 1.646)), 0.0080, 0.20),  # the cheekbone
    (((0.020, 1.681), (0.042, 1.683)), 0.0070, 0.12),  # the brow's bone
    (((0.0, 1.557), (0.011, 1.558)), 0.0085, 0.14),  # the chin
    (((0.029, 1.553), (0.045, 1.567), (0.053, 1.582)), 0.0065, 0.15),  # the jaw's edge
    (((0.0, 1.5785), (0.011, 1.5790)), 0.0032, 0.12),  # the lower lip
    (((0.0, 1.706), (0.028, 1.704)), 0.0150, 0.08),  # the forehead
)
CHEEK_HOLLOW = (((0.068, 1.622), (0.056, 1.609), (0.044, 1.594)), 0.0140, 0.30)  # under the cheekbone; not on a full face
HOLLOW = {"plain": 0.7, "round": 0.15, "square": 0.7, "long": 1.0, "wedge": 0.7, "pear": 0.2, "craggy": 1.0}
WORN = {"male": (0.62, 1.0), "female": (0.50, 1.0)}  # how much of the form and the blotches the young have, and the old
LASH_LINE = (((0.0195, 1.6535), (0.028, 1.6580), (0.039, 1.6590), (0.0490, 1.6560)), 0.0016, {"male": 0.25, "female": 0.50})
CLOSED = 0.48  # how dark a fully closed-in spot goes
REACH, SAMPLES = 0.025, 64  # metres that count as closing a spot in; rays for each texel
DIRT = np.array([0.185, 0.150, 0.120])
SHAVEN = 0.38  # of the full `stubble` flag, on a man without a beard


def soft_stroke(x, z, points, half):
    t = aging.stroke(x, z, points, half)
    return t * t * (3 - 2 * t)


def form(x, y, z, hollow):
    """What the planes of the face multiply its colour by. `hollow`: how sunken their cheeks are."""
    dark, light = np.zeros(len(x)), np.zeros(len(x))
    points, half, depth = CHEEK_HOLLOW
    for points, half, depth in (*SHADOWS, (points, half, depth * hollow)):
        dark = 1 - (1 - dark) * (1 - depth * soft_stroke(x, z, points, half))
    for points, half, gain in LIGHTS:
        light = np.maximum(light, gain * soft_stroke(x, z, points, half))
    front = 1 - smooth(y, -0.020, 0.010)
    return 1 + ((1 - dark) * (1 + light) - 1) * front


def closed_in(px, openness):
    """Folds, sockets and the skin under hair and hems, darkened and warmed a little, as light through skin is."""
    shut = (1 - np.clip(openness, 0, 1))[:, None] * CLOSED
    return px * (1 - shut * np.array([0.90, 1.0, 1.04]))


def broken_colour(px, noise, x, y, z, face, worn):
    """No two patches of skin are one colour: blood near the surface, sallow and cool hollows, blotches, pores."""
    mid, fine = noise[:, 1] - 0.5, noise[:, 2] - 0.5
    warm = np.where(face, 0.8 * blob(x, z, 0.046, 1.620, 0.017, 0.013) + 0.55 * blob(x, z, 0, 1.614, 0.014, 0.010)
                    + 0.5 * blob(x, z, 0, 1.550, 0.014, 0.008) + 1.0 * smooth(x, 0.074, 0.080), 0.15)
    warm = warm * np.clip(1 + 3.5 * mid, 0.2, 1.8)
    cool = np.where(face, blob(x, z, 0.032, 1.645, 0.017, 0.008) + 0.6 * blob(x, z, 0.068, 1.695, 0.012, 0.018), 0)
    grey = (px @ np.array([0.299, 0.587, 0.114]))[:, None]
    px = px * (1 - 0.14 * worn) + grey * 0.14 * worn
    px = px * (1 + warm[:, None] * np.array([0.04, -0.07, -0.08])) * (1 - cool[:, None] * worn * np.array([0.14, 0.09, 0.03]))
    blotch = np.clip((noise[:, 1] - 0.57) / 0.12, 0, 1)[:, None] * 0.11 * worn
    return px * (1 + (0.20 + 0.18 * worn) * mid + 0.34 * fine)[:, None] * (1 - blotch * np.array([0.6, 1.0, 1.1]))


def dirt(px, noise, x, y, z, head):
    """A working day's: thickest on the neck, along the jaw and at the hairline, and on the hands."""
    patchy = np.clip((0.55 * noise[:, 0] + 0.45 * noise[:, 1] - 0.47) / 0.10, 0, 1) * (0.6 + 0.8 * noise[:, 2])
    where = np.where(head, 0.25 + 0.40 * (1 - smooth(z, 1.530, 1.585)) + 0.30 * blob(x, z, 0.045, 1.722, 0.040, 0.010) + 0.3 * smooth(x, 0.055, 0.075), 0.7)
    amount = (np.clip(patchy * where, 0, 1) * 0.42)[:, None]
    return px * (1 - amount) + DIRT * amount


def strands(px, painted, openness):
    """Hair with its locks apart: the pack's own painted strands, deeper, and dark where locks close in. `painted`: their luma."""
    locks = np.clip(painted / max(np.median(painted), 0.01), 0.3, 1.8)
    return closed_in(px * (0.45 + 0.55 * locks ** 1.4)[:, None], openness)


def ground(px, noise, where, openness, body, face, is_head):
    """`where` is on the female head. Hands and arms get everything but the face."""
    x, y, z = np.abs(where[:, 0]), where[:, 1], where[:, 2]
    head = np.full(len(px), is_head)
    front = head & (z > 1.535)
    young, old = WORN[body]
    worn = young + (old - young) * min(face.get("age", 0) * 1.6, 1)
    px = broken_colour(px, noise, x, y, z, front, worn)
    if is_head:
        hollow = float(np.clip(HOLLOW[face.get("head", "plain")] - 0.6 * face.get("cheeks", 0), 0, 1))
        px = px * np.where(front, 1 + (form(x, y, z, hollow) - 1) * (0.35 + 0.65 * worn), 1)[:, None]
        points, half, depth = LASH_LINE
        px = px * (1 - depth[body] * soft_stroke(x, z, points, half) * (y < -0.03))[:, None]
    return dirt(closed_in(px, openness), noise, x, y, z, head)
