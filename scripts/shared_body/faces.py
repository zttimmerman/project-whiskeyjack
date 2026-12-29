"""Shared body: one person's own head and build, from the brief's `face` and `build` (names and limits: catalog.py).

Every setting is a list of soft pushes and stretches placed once, on the female head. A man's head is read through its
landmarks (`to_reference`), so both heads share the tables here and in aging.py. Everything on the head is moved by the same
field, so eyes stay in their lids, and hair and beard follow.

Axes are the build's: x across (her left is +), -y out of the face, z up, metres in the rest pose.
"""
import aging
import numpy as np

# (y, z) down the middle of each head; the eye's are its front, off to the side
LANDMARKS = {
    "female": {"crown": (0.010, 1.767), "brow": (-0.091, 1.677), "eye": (-0.0750, 1.656), "nose": (-0.1119, 1.615),
               "mouth": (-0.0930, 1.585), "chin": (-0.0830, 1.539)},
    "male": {"crown": (0.010, 1.810), "brow": (-0.0945, 1.715), "eye": (-0.0806, 1.6986), "nose": (-0.1152, 1.656),
             "mouth": (-0.0925, 1.6245), "chin": (-0.0860, 1.578)},
}
EYE = 1.656
NECK = (1.475, 1.555)  # on the reference head: nothing moves below the first height, everything may above the second
HEAD_HALF = (0.17, 0.21)  # and nothing past this far to the side (hands and sleeves)

PUSH, STRETCH = "push", "stretch"
# What each setting does at 1; -1 is the opposite. (kind, centre on her left side, spread, amount): a push moves by
# `amount` metres, a stretch grows the distance from the centre by that share. Mirrored when the centre is off the middle.
SHAPES = {
    "jaw": (
        (PUSH, (0.056, -0.015, 1.574), (0.020, 0.034, 0.018), (0.0075, 0.0, -0.0020)),
        (PUSH, (0.022, -0.074, 1.548), (0.013, 0.016, 0.013), (0.0055, -0.0020, -0.0020)),
        (PUSH, (0.0, -0.083, 1.550), (0.016, 0.020, 0.014), (0.0, -0.0045, -0.0045)),
    ),
    "cheeks": (
        (PUSH, (0.050, -0.050, 1.598), (0.017, 0.022, 0.018), (0.0070, -0.0045, -0.0010)),
        (PUSH, (0.060, -0.045, 1.632), (0.013, 0.016, 0.010), (-0.0030, 0.0010, 0.0)),
    ),
    "nose": (
        (PUSH, (0.0, -0.112, 1.614), (0.015, 0.022, 0.012), (0.0, -0.0080, -0.0055)),
        (PUSH, (0.0, -0.092, 1.640), (0.009, 0.020, 0.010), (0.0, -0.0050, 0.0)),
    ),
    "nose_width": (
        (STRETCH, (0.0, -0.100, 1.612), (0.020, 0.024, 0.011), (0.40, 0.0, 0.0)),
        (STRETCH, (0.0, -0.092, 1.638), (0.012, 0.020, 0.014), (0.25, 0.0, 0.0)),
    ),
    "brow": (
        (PUSH, (0.032, -0.078, 1.678), (0.024, 0.020, 0.009), (0.0, -0.0055, -0.0050)),
        (PUSH, (0.010, -0.090, 1.674), (0.010, 0.020, 0.010), (0.0, -0.0020, -0.0035)),
    ),
    "eyes": ((STRETCH, (0.0345, -0.064, EYE), (0.020, 0.022, 0.012), (0.17, 0.0, 0.36)),),
    "lips": (
        (STRETCH, (0.0, -0.092, 1.585), (0.022, 0.020, 0.010), (0.14, 0.0, 0.50)),
        (PUSH, (0.0, -0.092, 1.585), (0.018, 0.020, 0.010), (0.0, -0.0025, 0.0)),
    ),
}
# A long face: lower below the eyes, a little higher above them, narrower throughout
LENGTH_BELOW, LENGTH_ABOVE, LENGTH_WIDTH = 0.11, 0.05, -0.085

# The build: how the torso grows at 1, by height on the female body. The man's is this much taller at the waist.
MALE_WAIST_RISE = 0.04
WAIST, WAIST_SPREAD = 1.07, 0.11
LEGS, CHEST = (0.45, 0.90), (1.25, 1.42)  # grows in between; fades out past both
ARM = (0.17, 0.24)
AROUND, AT_WAIST, BELLY = 0.09, 0.18, 0.075
BACKBONE = 0.03  # y


def smooth(x, low, high):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def to_reference(v, body):
    """Where these points of a body's head lie on the female head."""
    if body == "female":
        return v
    here, there = (sorted(LANDMARKS[b].values(), key=lambda p: p[1]) for b in (body, "female"))
    z = [p[1] for p in here]
    out = np.array(v, dtype=float)
    for axis in (0, 1):  # y, then z: each moves by its offset at that height
        offset = [b[axis] - a[axis] for a, b in zip(here, there)]
        out[:, axis + 1] += np.interp(v[:, 2], z, offset)
    return out


def shapes(face):
    return {k: face[k] for k in ("length", *SHAPES) if face.get(k)}


def move(v, face, body):
    """How far the face settings (all but age) move each point."""
    out = np.zeros((len(v), 3))
    chosen = shapes(face)
    if not chosen:
        return out
    r = to_reference(v, body)
    for name, amount in chosen.items():
        for kind, centre, spread, change in SHAPES.get(name, ()):
            for side in ((1, -1) if centre[0] else (1,)):
                mirror = np.array([side, 1, 1])
                away = r - np.array(centre) * mirror
                near = np.exp(-((away / spread) ** 2).sum(axis=1) / 2)[:, None]
                out += amount * near * np.array(change) * (mirror if kind == PUSH else away)
    if "length" in chosen:
        up = r[:, 2] - EYE
        out[:, 2] += chosen["length"] * up * np.where(up < 0, LENGTH_BELOW, LENGTH_ABOVE)
        out[:, 0] += chosen["length"] * r[:, 0] * LENGTH_WIDTH
    fade = smooth(r[:, 2], *NECK) * (1 - smooth(np.abs(r[:, 0]), *HEAD_HALF))
    return out * fade[:, None]


def apply(v, face, body, ages):
    """(the points on this person's head, how far `move` took them). `ages`: skin and what grows on it, not the eyes."""
    r = to_reference(v, body)
    out = v
    if ages and face.get("age"):
        aged = aging.reshape(r, face["age"])
        out = aged if r is v else v + (aged - r)
    shift = move(v, face, body)
    return out + shift if shapes(face) else out, shift


def build(v, amount, body):
    """How far a lean (-1) to heavy (1) build moves each point of the body and its clothes."""
    rise = MALE_WAIST_RISE if body == "male" else 0.0
    x, y, z = v[:, 0], v[:, 1] - BACKBONE, v[:, 2] - rise
    torso = smooth(z, *LEGS) * (1 - smooth(z, *CHEST)) * (1 - smooth(np.abs(x), *ARM))
    waist = np.exp(-(((z - WAIST) / WAIST_SPREAD) ** 2) / 2)
    grow = amount * torso * (AROUND + AT_WAIST * waist)
    out = np.zeros((len(v), 3))
    out[:, 0] = x * grow
    out[:, 1] = y * grow - max(amount, 0) * torso * waist * BELLY * smooth(-y, 0.0, 0.10)
    return out
