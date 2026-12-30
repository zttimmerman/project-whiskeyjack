"""Shared body: one person's own head and build, from the brief's `face` and `build` (names and limits: catalog.py).

Every setting is a list of soft pushes and stretches placed once, on the female head. A man's head is read through its
landmarks (`to_reference`), so both heads share the tables here and in aging.py. The kinds of head and the settings in
catalog.OWN_SHAPES come from heads.py instead, which has each body's own. Everything on the head is moved by the same
field, so eyes stay in their lids, and hair and beard follow.

Axes are the build's: x across (her left is +), -y out of the face, z up, metres in the rest pose.
"""
import aging
import catalog
import heads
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
HIPS, CHEST = (0.78, 0.95), (1.30, 1.44)  # grows in between; fades out past both
ARM = (0.17, 0.24)
AROUND, AT_WAIST, BELLY = 0.13, 0.18, 0.085
BACKBONE = 0.03  # y
# The locked skeletons' joints on the left: shoulder, elbow, wrist; hip, knee, ankle
ARMS = {
    "female": np.array([[0.1516, 0.0543, 1.4181], [0.3919, 0.0588, 1.4181], [0.6411, 0.0516, 1.4181]]),
    "male": np.array([[0.1919, 0.0654, 1.4555], [0.4429, 0.0730, 1.4555], [0.6832, 0.0654, 1.4555]]),
}
LEGS = {
    "female": np.array([[0.1114, 0.0518, 0.9441], [0.1114, 0.0323, 0.5347], [0.1114, 0.0765, 0.0707]]),
    "male": np.array([[0.0906, 0.0360, 0.9712], [0.0906, 0.0361, 0.5424], [0.0906, 0.0875, 0.0865]]),
}
UPPER_ARM, FOREARM, THIGH, CALF, NECK_GROWS = 0.30, 0.20, 0.20, 0.12, 0.20
INNER_THIGH = 0.4  # legs grow this much of it towards each other, so they don't meet

# The packs' eyes are a cartoon's: they show 1.7 times as much as MakeHuman's average man's, and 1.5 times her size for size. A grounded
# person's are this much smaller, lids and all, and their brows are thinner
SMALLER_EYES = {"male": 0.11, "female": 0.16}
EYE_MIDDLE, EYE_ROUND, EYE_FADE = (0.0345, -0.064, EYE), (0.018, 0.035, 0.015), (0.7, 1.5)  # nothing past the socket moves
BROWS_THINNER = 0.62
BROWS_SUNK = {"male": 0.0012, "female": 0.0}  # metres closer to the skin, or his stand out as a shelf; hers would go under it

# A grounded face is shaded a little crisper than its mesh: each normal leans further from the average of those within
# FIRMER_REACH metres, by FIRMER_MOST degrees at most. The mesh doesn't move, and it holds under any light. How much further
# is skin.FIRMER, by age: in full it also draws the folds from nose to mouth
FIRMER_REACH, FIRMER_MOST = 0.009, 24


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
    out = {k: face[k] for k in ("length", *SHAPES, *catalog.OWN_SHAPES, "grounded") if face.get(k)}
    if face.get("head", "plain") != "plain":
        out["head"] = face["head"]
    return out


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
    if "grounded" in chosen:
        for side in (1, -1):
            away = r - np.array(EYE_MIDDLE) * [side, 1, 1]
            near = 1 - smooth(np.linalg.norm(away / EYE_ROUND, axis=1), *EYE_FADE)[:, None]
            out -= SMALLER_EYES[body] * near * away * [1, 0, 1]
    if "length" in chosen:
        up = r[:, 2] - EYE
        out[:, 2] += chosen["length"] * up * np.where(up < 0, LENGTH_BELOW, LENGTH_ABOVE)
        out[:, 0] += chosen["length"] * r[:, 0] * LENGTH_WIDTH
    out += heads.move(v, chosen, body, catalog.OWN_SHAPES)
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


def thin_brows(v, body):
    """The brow mesh drawn in towards its own middle line, which takes most of its ragged edge with it."""
    out = np.array(v, dtype=float)
    for side in (v[:, 0] > 0, v[:, 0] < 0):
        x, z = v[side, 0], v[side, 2]
        middle = np.polyval(np.polyfit(x, z, 2), x)
        out[side, 2] = middle + (z - middle) * BROWS_THINNER
    out[:, 1] += BROWS_SUNK[body]
    return out


def firmer(v, normals, body, amount):
    """The face's normals with its planes set apart, as an unsharp mask does an image. The neck, ears and skull keep theirs."""
    r = to_reference(v, body)
    share = smooth(r[:, 2], 1.545, 1.565) * (1 - smooth(r[:, 2], 1.695, 1.715)) * (1 - smooth(r[:, 1], -0.035, -0.010))
    out = np.array(normals, dtype=float)
    face = np.flatnonzero(share > 0)
    near = np.flatnonzero(r[:, 1] < 0.03)
    for i in range(0, len(face), 512):
        at = face[i:i + 512]
        weight = np.exp(-((v[at, None] - v[None, near]) ** 2).sum(axis=2) / (2 * FIRMER_REACH ** 2))
        around = weight @ normals[near] / weight.sum(axis=1, keepdims=True)
        lean = (normals[at] - around) * (amount * share[at])[:, None]
        lean -= normals[at] * (lean * normals[at]).sum(axis=1, keepdims=True)  # sideways only
        size = np.linalg.norm(lean, axis=1, keepdims=True)
        out[at] = normals[at] + lean * np.minimum(1, np.tan(np.radians(FIRMER_MOST)) / np.maximum(size, 1e-9))
    return out / np.linalg.norm(out, axis=1, keepdims=True)


def limb(v, joints, along, upper, lower):
    """Each point's way out from a limb's bones, times how much the limb grows there. `along`: the axis it runs down."""
    at, first, middle, last = v[:, along], *joints[:, along]
    order = np.argsort(joints[:, along])
    axis = np.stack([np.interp(at, joints[order, along], joints[order, k]) for k in range(3)], axis=1)
    out = v - axis
    out[:, along] = 0
    down = (at - first) / (last - first)
    bend = (middle - first) / (last - first)
    grows = np.interp(down, [bend * 0.6, bend, 0.75, 0.95], [upper, (upper + lower) / 2, lower, 0])
    return out * grows[:, None]


def build(v, amount, body):
    """How far a lean (-1) to heavy (1) build moves each point of the body and its clothes. The face and hands stay."""
    rise = MALE_WAIST_RISE if body == "male" else 0.0
    x, y, z = v[:, 0], v[:, 1] - BACKBONE, v[:, 2] - rise
    side = np.abs(x)
    torso = smooth(z, *HIPS) * (1 - smooth(z, *CHEST)) * (1 - smooth(side, *ARM))
    waist = np.exp(-(((z - WAIST) / WAIST_SPREAD) ** 2) / 2)
    grow = torso * (AROUND + AT_WAIST * waist)
    out = np.stack([x * grow, y * grow, np.zeros(len(v))], axis=1)
    out[:, 1] -= max(np.sign(amount), 0) * torso * waist * BELLY * smooth(-y, 0.0, 0.10)

    left = v * np.where(v[:, :1] < 0, [[-1, 1, 1]], [[1, 1, 1]])
    arms = limb(left, ARMS[body], 0, UPPER_ARM, FOREARM)
    arms *= (smooth(side, *ARM) * (z > 1.2))[:, None]
    legs = limb(left, LEGS[body], 2, THIGH, CALF)
    legs[:, 0] *= np.where(legs[:, 0] < 0, INNER_THIGH, 1)
    legs *= ((1 - smooth(z, *HIPS)) * (side < 0.4))[:, None]
    limbs = arms + legs
    limbs[:, 0] *= np.sign(x)

    chin = LANDMARKS[body]["chin"][1]
    neck = smooth(v[:, 2], chin - 0.16, chin - 0.09) * (1 - smooth(v[:, 2], chin - 0.03, chin + 0.02)) * (1 - smooth(side, 0.06, 0.13))
    out[:, :2] += np.stack([x, y], axis=1) * (neck * NECK_GROWS)[:, None]
    return (out + limbs) * amount
