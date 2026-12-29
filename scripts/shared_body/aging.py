"""Shared body: turn a free head into an old one, by the brief's `face: {age: 0 to 1}`. `reshape` moves the head's vertices
by a fixed table of small soft pushes, `paint` draws the lines, hollows and spots into its albedo. Both are placed by position
on the female head; a man's is read through its landmarks (faces.to_reference).

Axes are the build's: x across, -y out of the face, z up, metres in the rest pose. Landmarks on this head: eyes
(0.033, 1.653), nose tip (0, 1.615), mouth line 1.585 with corners at x 0.027, chin 1.545.
"""
import numpy as np

# (centre on her left side, how far it spreads, move); mirrored to the other side. Eyes and lids stay put.
PUSHES = (
    ((0.050, -0.050, 1.603), 0.014, (-0.0050, 0.0040, 0.0)),  # hollow cheeks
    ((0.040, -0.052, 1.562), 0.011, (0.0045, -0.0015, -0.0055)),  # jowls
    ((0.070, -0.015, 1.690), 0.016, (-0.0040, 0.0, 0.0)),  # sunken temples
    ((0.034, -0.077, 1.636), 0.006, (0.0, -0.0022, -0.001)),  # bags under the eyes
    ((0.0, -0.111, 1.615), 0.009, (0.0, -0.0025, -0.0040)),  # nose tip, longer and lower
    ((0.0, -0.089, 1.645), 0.008, (0.0, -0.0025, 0.0)),  # a bump on the bridge
    ((0.0, -0.094, 1.584), 0.014, (0.0, 0.0050, 0.0)),  # lips drawn in
    ((0.0, -0.088, 1.553), 0.009, (0.0, -0.0040, 0.001)),  # chin forward of them
)
MOUTH = 1.585
LIP_THINNING = 0.35
LASHES_BELOW = 1.667  # her brow mesh carries heavy lashes below this height; an old woman's don't show
LASHES_UNTIL = 0.6  # the age they go at


def reshape(v, amount=1.0):
    out = v.copy()
    for centre, spread, move in PUSHES:
        for side in ((1, -1) if centre[0] else (1,)):
            mirror = np.array([side, 1, 1])
            near = np.exp(-(((v - np.array(centre) * mirror) / spread) ** 2).sum(axis=1) / 2)
            out += amount * near[:, None] * np.array(move) * mirror
    lips = np.exp(-((v[:, 0] / 0.024) ** 2 + ((v[:, 2] - MOUTH) / 0.010) ** 2) / 2) * (v[:, 1] < -0.06)
    out[:, 2] -= (v[:, 2] - MOUTH) * (LIP_THINNING * amount) * lips
    return out


def stroke(x, z, points, half):
    """1 on a line through the points (x, z), fading to 0 at `half` metres from it."""
    near = np.full(len(x), np.inf)
    for (x0, z0), (x1, z1) in zip(points, points[1:]):
        dx, dz = x1 - x0, z1 - z0
        t = np.clip(((x - x0) * dx + (z - z0) * dz) / (dx * dx + dz * dz), 0, 1)
        near = np.minimum(near, np.hypot(x - x0 - t * dx, z - z0 - t * dz))
    return np.clip(1 - near / half, 0, 1)


def blob(x, z, cx, cz, rx, rz):
    return np.exp(-(((x - cx) / rx) ** 2 + ((z - cz) / rz) ** 2) / 2)


# (points on one side of the face, half width, darkness)
LINES = (
    (((0.017, 1.618), (0.026, 1.603), (0.033, 1.588), (0.034, 1.576)), 0.0042, 0.42),  # nose to mouth
    (((0.028, 1.582), (0.032, 1.570), (0.031, 1.557)), 0.0028, 0.45),  # mouth to jaw
    (((0.016, 1.645), (0.026, 1.636), (0.040, 1.635), (0.050, 1.641)), 0.0026, 0.45),  # under the eye
    (((0.020, 1.638), (0.032, 1.628), (0.044, 1.629)), 0.0024, 0.25),
    (((0.052, 1.655), (0.066, 1.664)), 0.0022, 0.45),  # crow's feet
    (((0.053, 1.651), (0.069, 1.651)), 0.0022, 0.45),
    (((0.052, 1.647), (0.066, 1.638)), 0.0022, 0.40),
    (((0.006, 1.674), (0.0075, 1.686)), 0.0034, 0.28),  # frown
    (((0.0, 1.703), (0.022, 1.706), (0.044, 1.700)), 0.0034, 0.24),  # forehead
    (((0.0, 1.714), (0.024, 1.717), (0.047, 1.710)), 0.0034, 0.24),
    (((0.0, 1.726), (0.022, 1.728), (0.040, 1.722)), 0.0034, 0.18),
)


def smooth(x, low, high):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


# Her head is painted with dark violet shadow round the eyes: (its middle, how far it spreads) on the left side
EYESHADOW = ((0.0345, 1.660), (0.024, 0.017))


def lashes(face):
    """Whether her brow mesh keeps its heavy lashes: not on the old, nor on a grounded person unless she's made up."""
    return face.get("age", 0) < LASHES_UNTIL and (not face.get("grounded") or bool(face.get("eyeshadow")))


def bare_lids(px, where):
    """Her lids and the sockets round them in her cheeks' own skin, with a little of the shade left to give them depth."""
    x, y, z = np.abs(where[:, 0]), where[:, 1], where[:, 2]
    cheek = (x > 0.030) & (x < 0.055) & (y < -0.03) & (z > 1.605) & (z < 1.625)
    if not cheek.any():
        return px
    (cx, cz), (wide, high) = EYESHADOW
    from_middle = np.hypot((x - cx) / wide, (z - cz) / high)
    near = ((1 - smooth(from_middle, 0.75, 1.35)) * (y < -0.02))[:, None]
    tone = np.median(px[cheek], axis=0)
    weights = np.array([0.299, 0.587, 0.114])
    shade = np.clip((px @ weights) / (tone @ weights), 0, 1.15)
    bare = tone * (0.45 + 0.55 * shade)[:, None]
    return px * (1 - near) + bare * near


def plain_skull(px, noise, where):
    """The skull above the forehead in the forehead's own skin, so a bald or cropped head has no painted hairline."""
    x, y, z = np.abs(where[:, 0]), where[:, 1], where[:, 2]
    forehead = (x < 0.03) & (y < -0.04) & (z > 1.690) & (z < 1.715)
    if not forehead.any():
        return px
    front = smooth(z, 1.690, 1.712)
    behind = smooth(z, 1.655 - 0.045 * smooth(y, 0.035, 0.06), 1.690) * smooth(y, -0.045, -0.02)  # lower behind the ears
    over = ((front + (1 - front) * behind) * (x < 0.095))[:, None]
    tone = np.median(px[forehead], axis=0) * (0.94 + 0.10 * noise[:, 1:2] - 0.10 * smooth(y, -0.03, 0.08)[:, None])
    return px * (1 - over) + tone * over


def paint(px, noise, where, fade=False):
    """Weathered old skin; on the face, also its lines and hollows, which `fade` lets run out before the ears."""
    luma = px @ np.array([0.299, 0.587, 0.114])
    px = px * 0.72 + luma[:, None] * 0.28 * np.array([1.06, 1.0, 0.93])
    px = px * (1 + (noise[:, 1] - 0.5) * 0.35)[:, None]
    spots = np.clip((noise[:, 1] - 0.62) / 0.08, 0, 1) * 0.28
    px = px * (1 - spots[:, None] * np.array([0.7, 1.0, 1.15]))
    x, y, z = np.abs(where[:, 0]), where[:, 1], where[:, 2]
    head = (x < 0.095) & (z > 1.45)
    face = head & (y < 0.0) & (z > 1.54)
    lips = np.where(face, blob(x, z, 0, 1.585, 0.019, 0.006), 0)[:, None]
    skin = np.median(px[face], axis=0) if face.any() else np.array([0.4, 0.3, 0.25])
    px = px * (1 - 0.65 * lips) + skin * np.array([0.82, 0.70, 0.68]) * 0.65 * lips
    dark = np.zeros(len(px))
    for points, half, depth in LINES:
        dark = np.maximum(dark, stroke(x, z, points, half) * depth)
    dark = dark * np.clip(0.55 + noise[:, 1], 0, 1.1)
    pleats = (np.cos(x * 2 * np.pi / 0.0055) > 0.55) * blob(x, z, 0, 1.597, 0.020, 0.004) * 0.25
    hollows = (0.30 * blob(x, z, 0.050, 1.603, 0.013, 0.016) + 0.28 * blob(x, z, 0.033, 1.655, 0.020, 0.011)
               + 0.18 * blob(x, z, 0.070, 1.690, 0.012, 0.018))
    light = 0.16 * blob(x, z, 0.045, 1.628, 0.014, 0.006) + 0.12 * blob(x, z, 0.038, 1.570, 0.007, 0.008)
    drawn = np.where(face, (1 - np.maximum(dark, pleats)) * (1 - hollows) * (1 + light), 1)
    if fade:
        drawn = 1 + (drawn - 1) * (1 - smooth(y, -0.045, -0.005))
    px = px * drawn[:, None]
    neck = head & (z < 1.54)
    cords = np.clip(np.cos(np.arctan2(x, -(y - 0.03)) * 9 + 3 * noise[:, 0]), 0, 1) ** 3
    if fade:
        cords = cords * (1 - smooth(z, 1.50, 1.54))
    return px * np.where(neck, 1 - 0.2 * cords, 1)[:, None]


def scalp(px, noise, where, hair):
    """The skin under her hair takes its colour, behind the hairline."""
    x, y, z = np.abs(where[:, 0]), where[:, 1], where[:, 2]
    head = (x < 0.095) & (z > 1.45)
    under = np.where(head, np.clip((z - 1.735 + 0.5 * np.maximum(y, 0)) / 0.012, 0, 1), 0)[:, None]
    return px * (1 - under) + hair * (0.7 + 0.6 * noise[:, 2:3]) * under


# A healed cut: points (x, z) on the left side of the face, half width. Painted, so it moves with the skin
SCARS = {
    "brow": (((0.036, 1.700), (0.040, 1.684), (0.043, 1.668), (0.047, 1.640), (0.046, 1.628)), 0.0024),
    "cheek": (((0.058, 1.632), (0.048, 1.614), (0.040, 1.600), (0.034, 1.578)), 0.0028),
    "lip": (((0.010, 1.606), (0.013, 1.592), (0.012, 1.576), (0.016, 1.562)), 0.0022),
}


def scar(px, noise, where, name):
    """A pale, uneven line that thins towards its ends, a little darker along its edge, on their own left or right."""
    place, side = name.split("_")
    points, half = SCARS[place]
    x, y, z = where[:, 0] * (1 if side == "left" else -1), where[:, 1], where[:, 2]
    x = x + (noise[:, 1] - 0.5) * 0.004
    top, bottom = points[0][1], points[-1][1]
    along = np.clip((top - z) / (top - bottom), 0, 1)
    taper = np.sqrt(np.clip(np.sin(np.pi * (0.06 + 0.88 * along)), 0, 1)) * (y < 0)
    edge = stroke(x, z, points, half * 2.0) * taper
    line = np.clip(stroke(x, z, points, half) * taper * 1.6, 0, 1)
    px = px * (1 - 0.22 * edge)[:, None]
    skin = np.median(px[(y < 0) & (z > 1.54)], axis=0)
    line = (line * 0.9)[:, None]
    return px * (1 - line) + skin * np.array([1.32, 1.16, 1.12]) * line
