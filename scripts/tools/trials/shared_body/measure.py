"""Shared-body trial: the acceptance numbers, taken from the real retargeted clips (dump_poses.gd).

- Edge stretch: posed edge length over rest length, 99th percentile over all frames of a clip, per part. The
  baseline is the untouched Ranger's soft parts with the artist's own weights.
- Skin through clothing: rays from around the gameplay camera's height and distance. A pixel counts when the first
  thing hit is skin and the outer side of the garment that covers that spot (within 6 cm of it in the rest pose, so
  a hand resting on a thigh doesn't count) lies less than 2 cm behind it: the skin has come through.
"""
import meshkit as mk
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SOFT = ("ranger_sleeves", "ranger_body", "ranger_legs", "ranger_cowl", "cloth_shirt", "cloth_trousers", "leather_mantle", "leather_belt")
RIGID = ("ranger_plate", "iron_bracers")
MIN_EDGE = 0.004
CAMERA_HEIGHT, CAMERA_DISTANCE = 1.75, 2.0
YAWS = 6
PIXEL = 0.012  # metres on the character
POKE = 0.02
COVERS = 0.06


def ratios(objects, names, frames):
    out = []
    for o in objects:
        v, w = mk.positions(o), mk.weights(o, names)
        e = np.array([x.vertices[:] for x in o.data.edges])
        rest = np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1)
        e, rest = e[rest > MIN_EDGE], rest[rest > MIN_EDGE]
        for mats in frames:
            p = mk.deform(v, w, mats)
            out.append(np.linalg.norm(p[e[:, 0]] - p[e[:, 1]], axis=1) / rest)
    return np.concatenate(out)


def stretch(parts, names, poses, wanted):
    chosen = [o for o in parts if o.name in wanted]
    return {clip: round(float(np.percentile(ratios(chosen, names, frames), 99)), 3) for clip, frames in poses.items()}


def stretch_by_part(parts, names, poses):
    """Each soft part's worst clip."""
    return {o.name: max(stretch([o], names, poses, SOFT).values()) for o in parts if o.name in SOFT}


def rigid_range(parts, names, poses):
    chosen = [o for o in parts if o.name in RIGID]
    r = np.concatenate([ratios(chosen, names, frames) for frames in poses.values()])
    return [round(float(r.min()), 4), round(float(r.max()), 4)]


def skin_through(parts, names, poses):
    """{clip: worst frame's share of the character's pixels that are skin poking through a garment, in percent}"""
    v, tris, w, skin, start = [], [], [], [], 0
    for o in parts:
        v.append(mk.positions(o))
        t = mk.triangles(o)
        tris.append(t + start)
        kind = 1 if o.name.startswith("skin") else (0 if o.name in ("hair", "beard", "brows", "eyes") else 2)
        skin.append(np.full(len(t), kind))
        w.append(mk.weights(o, names))
        start += len(v[-1])
    v, tris, w, kind = np.vstack(v), np.vstack(tris), np.vstack(w), np.concatenate(skin)
    rest = v[tris].mean(axis=1)
    out = {}
    for clip, frames in poses.items():
        worst = (0.0, 0, 0, 0)
        for f, mats in enumerate(frames):
            p = mk.deform(v, w, mats)
            bvh = BVHTree.FromPolygons([tuple(x) for x in p], [tuple(t) for t in tris])
            low, high = p.min(axis=0), p.max(axis=0)
            mid = (low + high) / 2
            for k in range(YAWS):
                worst = max(worst, _view(bvh, kind, rest, mid, low, high, 2 * np.pi * k / YAWS) + (f,))
        out[clip] = {"percent": round(worst[0], 3), "pixels": worst[1], "at_the_hands": worst[2], "frame": worst[3]}
    return out


def _view(bvh, kind, rest, mid, low, high, yaw):
    eye = Vector((mid[0] + CAMERA_DISTANCE * np.sin(yaw), mid[1] + CAMERA_DISTANCE * np.cos(yaw), CAMERA_HEIGHT))
    side = Vector((np.cos(yaw), -np.sin(yaw), 0))
    half = max(high[0] - low[0], high[1] - low[1]) / 2 + 0.05
    hits = pokes = hands = 0
    for a in np.arange(-half, half, PIXEL):
        for z in np.arange(low[2], high[2], PIXEL):
            target = Vector((mid[0], mid[1], z)) + side * a
            ray = (target - eye).normalized()
            point, _, face, _ = bvh.ray_cast(eye, ray, 6.0)
            if face is None:
                continue
            hits += 1
            if kind[face] != 1:
                continue
            _, normal, behind, _ = bvh.ray_cast(point + ray * 1e-4, ray, POKE)
            if behind is not None and kind[behind] == 2 and normal.dot(ray) < 0:
                through = bool(np.linalg.norm(rest[behind] - rest[face]) < COVERS)
                pokes += through
                hands += int(through and abs(rest[face][0]) > 0.5)
    return 100.0 * pokes / max(hits, 1), pokes, hands
