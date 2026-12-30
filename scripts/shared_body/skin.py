"""Shared body: skin with form in it. The packs' heads are smooth and evenly coloured, so in the game's soft light they read
as clay beside clothes whose folds, seams and wear are painted. This paints the same into the skin: the planes of a face,
how closed in each spot is (baked), broken-up colour, dirt, and a man's shaven beard.

Real isn't old. Crisp creases, a clear lip, blood in the cheeks, freckles, pores and grime are at full strength at any age;
hollows, folds, bags, blotches and grey come with the years (`aged`). Weakening both together gives play dough at twenty.

Every shadow is soft-edged and the same on both sides, and none has a light behind it, so it holds under any torch. Positions
are on the female head, as in aging.py; a man's is read through its landmarks (faces.to_reference).
"""
import aging
import numpy as np
from aging import blob, smooth

YEARS = (20, 80)  # how old the brief's `age` 0 and 1 make the skin; hair and build add to what people see
AGED = (0.04, 0.50)  # the ages between which the old share below takes over: hardly at 25, three quarters at 40

# (points on their left side, half width, strength at twenty, strength once aged): what is always darker on a face, and what
# always catches light. Creases and contacts are real at any age; hollows and folds are what makes a face old
SHADOWS = (
    (((0.0120, 1.668), (0.0115, 1.650), (0.0125, 1.634)), 0.0060, 0.17, 0.30),  # beside the bridge of the nose
    (((0.016, 1.667), (0.030, 1.6695), (0.047, 1.665)), 0.0065, 0.09, 0.24),  # under the brow
    (((0.020, 1.6585), (0.033, 1.6635), (0.049, 1.6600)), 0.0020, 0.36, 0.30),  # the lid's crease
    (((0.018, 1.647), (0.030, 1.640), (0.044, 1.642)), 0.0050, 0.0, 0.15),  # under the eye
    (((0.0165, 1.622), (0.0205, 1.615), (0.0195, 1.607)), 0.0028, 0.38, 0.34),  # round the nostril's wing
    (((0.0, 1.6030), (0.014, 1.6040)), 0.0045, 0.32, 0.30),  # under the nose
    (((0.021, 1.612), (0.029, 1.598), (0.033, 1.587)), 0.0050, 0.0, 0.17),  # nose to mouth
    (((0.069, 1.702), (0.066, 1.682)), 0.0130, 0.0, 0.18),  # the temple
    (((0.0, 1.5838), (0.014, 1.5845), (0.026, 1.5850)), 0.0020, 0.48, 0.42),  # between the lips
    (((0.027, 1.5845), (0.031, 1.5810)), 0.0040, 0.24, 0.28),  # the mouth's corner
    (((0.0, 1.5710), (0.016, 1.5725)), 0.0045, 0.34, 0.32),  # under the lower lip
    (((0.0, 1.601), (0.0, 1.593)), 0.0024, 0.16, 0.14),  # the groove above the lip
    (((0.0, 1.549), (0.020, 1.548), (0.044, 1.560), (0.060, 1.580)), 0.0070, 0.12, 0.0),  # under the jaw, clean while it's firm
)
LIGHTS = (
    (((0.0, 1.656), (0.0, 1.622)), 0.0040, 0.20, 0.18),  # the nose's ridge
    (((0.0, 1.617), (0.002, 1.615)), 0.0045, 0.12, 0.0),  # its tip
    (((0.029, 1.632), (0.046, 1.636), (0.063, 1.646)), 0.0080, 0.13, 0.20),  # the cheekbone
    (((0.020, 1.681), (0.042, 1.683)), 0.0070, 0.10, 0.12),  # the brow's bone
    (((0.0, 1.557), (0.011, 1.558)), 0.0085, 0.13, 0.14),  # the chin
    (((0.029, 1.553), (0.045, 1.567), (0.053, 1.582)), 0.0065, 0.13, 0.15),  # the jaw's edge
    (((0.0, 1.5785), (0.011, 1.5790)), 0.0030, 0.18, 0.12),  # the lower lip
    (((0.0, 1.5945), (0.007, 1.5955), (0.022, 1.5885)), 0.0016, 0.12, 0.05),  # the upper lip's rim
    (((0.0, 1.706), (0.028, 1.704)), 0.0150, 0.08, 0.08),  # the forehead
)
CHEEK_HOLLOW = (((0.068, 1.622), (0.056, 1.609), (0.044, 1.594)), 0.0140, 0.0, 0.30)  # under the cheekbone; not on a full face
HOLLOW = {"plain": 0.7, "round": 0.15, "square": 0.7, "long": 1.0, "wedge": 0.7, "pear": 0.2, "craggy": 1.0}
LIPS = ((0.0, 0.007, 0.016, 0.027), (1.5925, 1.5935, 1.5905, 1.5850), (1.5745, 1.5750, 1.5775, 1.5840))  # x, upper edge, lower edge
LIP_COLOUR = np.array([1.00, 0.70, 0.69])  # of the skin's own, and how much of it the young have
LIP_AMOUNT = {"male": 0.22, "female": 0.55}
CALM = 0.60  # how much of the mottling and grime a young forehead goes without: on so broad and smooth a place they read as sunspots
HOODED = 0.55  # how much of the dark in the eye sockets a hood takes away: the hood shades them already, and black ones read as a skull
FRECKLES = {"pale": 1.0, "fair": 0.7}  # by skin tone, gone by forty
LASH_LINE = (((0.0195, 1.6535), (0.028, 1.6580), (0.039, 1.6590), (0.0490, 1.6560)), 0.0016, {"male": 0.25, "female": 0.50})
CLOSED = 0.48  # how dark a fully closed-in spot goes
REACH, SAMPLES = 0.025, 64  # metres that count as closing a spot in; rays for each texel
DIRT = np.array([0.185, 0.150, 0.120])
FIRMER = (0.5, 0.9)  # how much crisper than its mesh a face is shaded (faces.firmer), at twenty and once aged
BEARD_SHADOW = {False: (0.13, 0.38), True: (0.80, 1.0)}  # a shaven man's and a `stubble` one's, at twenty and once aged


def age_at(years):
    """The brief's `age` for skin of these years."""
    return float(np.clip((years - YEARS[0]) / (YEARS[1] - YEARS[0]), 0, 1))


def aged(face):
    """How much of what makes skin old they have: nothing at twenty, all of it at fifty."""
    return float(smooth(face.get("age", 0), *AGED))


def between(young, old, face):
    return young + (old - young) * aged(face)


def freckled(face):
    return FRECKLES.get(face.get("skin"), 0) * (1 - aged(face) if face.get("age", 0) < AGED[1] else 0)


def beard_shadow(face, stubble):
    """How strongly paint.stubble shows on a man without a beard."""
    return between(*BEARD_SHADOW[bool(stubble)], face) if face.get("grounded") else float(bool(stubble))


def soft_stroke(x, z, points, half):
    t = aging.stroke(x, z, points, half)
    return t * t * (3 - 2 * t)


def form(x, y, z, face):
    """What the planes of the face multiply its colour by."""
    hollow = float(np.clip(HOLLOW[face.get("head", "plain")] - 0.6 * face.get("cheeks", 0), 0, 1))
    dark, light = np.zeros(len(x)), np.zeros(len(x))
    points, half, young, old = CHEEK_HOLLOW
    for points, half, young, old in (*SHADOWS, (points, half, young, old * hollow)):
        dark = 1 - (1 - dark) * (1 - between(young, old, face) * soft_stroke(x, z, points, half))
    for points, half, young, old in LIGHTS:
        light = np.maximum(light, between(young, old, face) * soft_stroke(x, z, points, half))
    front = 1 - smooth(y, -0.020, 0.010)
    return 1 + ((1 - dark) * (1 + light) - 1) * front


def closed_in(px, openness, young=0.0):
    """Folds, sockets and the skin under hair and hems, darkened and warmed a little, as light through skin is; warmer in the
    young (`young`, 0 to 1), whose shadows are red and not grey."""
    shut = (1 - np.clip(openness, 0, 1))[:, None] * CLOSED
    return px * (1 - shut * (np.array([0.90, 1.0, 1.04]) - young * np.array([0.22, 0.0, 0.0])))


def calm_forehead(z, front, face):
    return CALM * (1 - aged(face)) * front * smooth(z, 1.680, 1.694)


def sockets(x, y, z):
    return blob(x, z, 0.033, 1.656, 0.020, 0.013) * (y < -0.03)


def broken_colour(px, noise, x, y, z, front, face):
    """No two patches of skin are one colour: blood near the surface and pores at any age; with the years less blood,
    sallow and cool hollows, blotches."""
    old = aged(face)
    mid, fine = noise[:, 1] - 0.5, noise[:, 2] - 0.5
    warm = np.where(front, 0.9 * blob(x, z, 0.046, 1.620, 0.017, 0.013) + 0.6 * blob(x, z, 0, 1.614, 0.014, 0.010)
                    + 0.5 * blob(x, z, 0, 1.550, 0.014, 0.008) + 1.0 * smooth(x, 0.074, 0.080), 0.15)
    warm = warm * np.clip(1 + 3.5 * mid, 0.2, 1.8) * (1.3 - 0.3 * old)
    cool = np.where(front, blob(x, z, 0.032, 1.645, 0.017, 0.008) + 0.6 * blob(x, z, 0.068, 1.695, 0.012, 0.018), 0) * old
    grey = (px @ np.array([0.299, 0.587, 0.114]))[:, None]
    px = px * (1 - 0.14 * old) + grey * 0.14 * old
    px = px * (1 + warm[:, None] * np.array([0.04, -0.07, -0.08])) * (1 - cool[:, None] * np.array([0.14, 0.09, 0.03]))
    blotch = np.clip((noise[:, 1] - 0.57) / 0.12, 0, 1)[:, None] * 0.11 * old
    calm = calm_forehead(z, front, face)
    px = px * (1 + (mid * calm)[:, None] * np.array([0.30, 0.0, -0.30]))  # warm and cool there instead of light and dark
    px = px * (1 + ((0.26 + 0.12 * old) * mid + (0.46 - 0.10 * old) * fine) * (1 - calm))[:, None] * (1 - blotch * np.array([0.6, 1.0, 1.1]))
    where = np.where(front, blob(x, z, 0.0, 1.632, 0.050, 0.014) + 0.35 * blob(x, z, 0.0, 1.700, 0.050, 0.020), 0)
    spots = np.clip((noise[:, 2] - 0.565) / 0.05, 0, 1) * np.clip(where, 0, 1) * freckled(face)
    return px * (1 - spots[:, None] * np.array([0.20, 0.34, 0.42]))


def lips(px, x, y, z, face, body):
    """Their lips in their own skin with more blood, to a clear edge."""
    at, upper, lower = LIPS
    inside = np.minimum(np.interp(x, at, upper) - z, z - np.interp(x, at, lower))
    amount = (smooth(inside, -0.0008, 0.0012) * (x < at[-1]) * (y < -0.05) * between(LIP_AMOUNT[body], 0.15, face))[:, None]
    near = (x > 0.030) & (x < 0.055) & (y < -0.03) & (z > 1.575) & (z < 1.600)
    skin = np.median(px[near], axis=0) if near.any() else px
    return px * (1 - amount) + 0.5 * (px + skin) * LIP_COLOUR * amount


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


def ground(px, noise, where, openness, body, face, is_head, hooded=False):
    """`where` is on the female head. Hands and arms get everything but the face."""
    x, y, z = np.abs(where[:, 0]), where[:, 1], where[:, 2]
    head = np.full(len(px), is_head)
    front = head & (z > 1.535)
    young = 1 - aged(face)
    px = broken_colour(px, noise, x, y, z, front, face)
    if is_head:
        px = lips(px, x, y, z, face, body)
        px = px * np.where(front, form(x, y, z, face), 1)[:, None]
        points, half, depth = LASH_LINE
        px = px * (1 - depth[body] * soft_stroke(x, z, points, half) * (y < -0.03))[:, None]
        # a young lid is smooth in its socket: only the crease itself is dark
        openness = openness + (1 - openness) * max(0.55 * young, HOODED * hooded) * sockets(x, y, z)
    px = closed_in(px, openness, young)
    clean = calm_forehead(z, front, face)[:, None]
    return px * clean + dirt(px, noise, x, y, z, head) * (1 - clean)
