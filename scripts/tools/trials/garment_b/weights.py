"""Garment trial, route B: the robe's skin weights, all computed. Nothing is painted.

- bodice: the tunic's own weights, which come with the cloth it was cut from
- mantle: the nearest cloth under it (tunic and sleeves), evened out over the piece, none of it below the elbow
- skirt: the hips at the belt, graded to the thighs, each side following its own leg, blended across the middle.
  Below the knee a share goes to the shins, because a long skirt hangs from the knee instead of standing out straight
- cord: the hips and spine at the belt, and the skirt under it for the two tails
"""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

BELT_Z, THIGH_FULL_Z = 1.02, 0.70
THIGH_MOST = 0.97
SIDE_BLEND = 0.12  # metres either side of the middle over which the two legs' shares cross
SHIN_FROM_Z, SHIN_FULL_Z, SHIN_MOST = 0.66, 0.34, 0.45
BACK = (-0.04, 0.17)  # from here to here the cloth is behind her legs: it hangs from the hips, and the heel lifts it
BACK_LEGS, BACK_SHIN = 0.55, 0.75

ARM_MOST, ARM_FROM = 0.70, (0.07, 0.17)


def smoothstep(x, low, high):
    s = np.clip((x - low) / (high - low), 0, 1)
    return s * s * (3 - 2 * s)


def nearest(points, v, t, w):
    """The weights of the closest spot on a surface, blended inside the triangle it falls in."""
    bvh = BVHTree.FromPolygons([tuple(map(float, x)) for x in v], [tuple(map(int, x)) for x in t])
    out = np.zeros((len(points), w.shape[1]))
    for i, p in enumerate(points):
        hit, _, face, _ = bvh.find_nearest(Vector(p))
        share = 1 / (np.linalg.norm(v[t[face]] - np.array(hit), axis=1) + 1e-5)
        out[i] = (w[t[face]] * (share / share.sum())[:, None]).sum(axis=0)
    return out


def even_out(w, faces, times):
    e = np.unique(np.sort([(f[k], f[(k + 1) % len(f)]) for f in faces for k in range(len(f))], axis=1), axis=0)
    count = np.bincount(e.ravel(), minlength=len(w))[:, None]
    for _ in range(times):
        mean = np.zeros_like(w)
        np.add.at(mean, e[:, 0], w[e[:, 1]])
        np.add.at(mean, e[:, 1], w[e[:, 0]])
        w = 0.5 * w + 0.5 * mean / np.maximum(count, 1)
    return w


def skirt(v, names):
    x, z = v[:, 0], v[:, 2]
    legs = THIGH_MOST * (1 - smoothstep(z, THIGH_FULL_Z, BELT_Z))
    shin = SHIN_MOST * (1 - smoothstep(z, SHIN_FULL_Z, SHIN_FROM_Z))
    back = smoothstep(v[:, 1], *BACK)
    legs = legs * (1 - (1 - BACK_LEGS) * back)
    shin = shin / SHIN_MOST * (SHIN_MOST + (BACK_SHIN - SHIN_MOST) * back)
    left = smoothstep(x, -SIDE_BLEND, SIDE_BLEND)
    w = np.zeros((len(v), len(names)))
    w[:, names.index("pelvis")] = 1 - legs
    for side, share in (("l", left), ("r", 1 - left)):
        w[:, names.index(f"thigh_{side}")] = legs * share * (1 - shin)
        w[:, names.index(f"calf_{side}")] = legs * share * shin
    return w


def mantle(v, faces, under, names):
    w = nearest(v, *under)
    for side in "lr":  # it lies on the upper arm; the folded forearm must not drag it
        low = [i for i, n in enumerate(names) if n.endswith("_" + side) and not n.startswith(("clavicle", "upperarm"))]
        w[:, names.index(f"upperarm_{side}")] += w[:, low].sum(axis=1)
        w[:, low] = 0
    w = even_out(w, faces, 6)
    # An arm may only pull the cloth that lies on it, and never outweigh the back: folded and swinging arms are a third
    # of a turn apart, and a blend of two such turns collapses
    for sign, side in ((1, "l"), (-1, "r")):
        arm, away = names.index(f"upperarm_{side}"), sign * v[:, 0]
        kept = np.minimum(w[:, arm], ARM_MOST) * smoothstep(away, *ARM_FROM)
        w[:, names.index("spine_03")] += w[:, arm] - kept
        w[:, arm] = kept
    return even_out(w, faces, 4)


def strongest(w, most=4):
    """What the game keeps: the strongest four bones of each vertex."""
    drop = np.argsort(w, axis=1)[:, :-most]
    w = w.copy()
    np.put_along_axis(w, drop, 0, axis=1)
    return w / w.sum(axis=1, keepdims=True)


def unpose(p, w, mats):
    """Back to the rest pose: the inverse of the blended bone move at each vertex."""
    blended = np.einsum("nb,bij->nij", w, mats)
    return np.linalg.solve(blended[:, :, :3], (p - blended[:, :, 3])[:, :, None])[:, :, 0]


def weigh(pieces, bodice_weights, under, names):
    """{piece: weights} for {piece: (posed vertices, faces)}; `under` is (vertices, triangles, weights) of her clothes."""
    out = {"bodice": bodice_weights}
    out["skirt"] = skirt(pieces["skirt"][0], names)
    v, f = pieces["bodice"]
    # The waist under the cord moves with the hips alone, like the skirt's top, so the two can't part
    hips = 1 - smoothstep(v[:, 2], 1.04, 1.16)
    out["bodice"] = out["bodice"] * (1 - hips)[:, None]
    out["bodice"][:, names.index("pelvis")] += hips
    out["mantle"] = mantle(*pieces["mantle"], under, names)
    out["cord"] = skirt(pieces["cord"][0], names)
    return {k: strongest(w) for k, w in out.items()}
