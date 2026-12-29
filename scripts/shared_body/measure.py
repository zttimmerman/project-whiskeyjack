"""Shared body: the numbers a character must meet, taken from the real retargeted clips (dump_poses.gd).

- Edge stretch: posed edge length over rest length, 99th percentile over all frames of a clip. The baseline is the
  untouched outfit with the artist's own weights.
- Coming through: rays from around the gameplay camera's height and distance. A pixel counts when the first thing hit
  is an inner layer (skin, or a sleeve) and the outer side of a garment worn over that spot (within 6 cm of it in the
  rest pose, so a hand resting on a thigh doesn't count) lies less than 2 cm behind it.
"""
import catalog
import meshkit as mk
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

MIN_EDGE = 0.004
CAMERA_HEIGHT, CAMERA_DISTANCE = 1.75, 2.0
YAWS = 6
PIXEL = 0.012  # metres on the character
POKE = 0.02
COVERS = 0.06
SKIN, INNER, OUTER, TOP = 1, 2, 3, 4  # what's worn over what; 0 is left out
LAYERS = {
    "head": SKIN, "hands": SKIN, "ranger_sleeves": INNER, "ranger_trousers": INNER, "peasant_trousers": INNER,
    "ranger_vest": OUTER, "peasant_tunic": OUTER, "ranger_collar": TOP, "ranger_belts": TOP, "ranger_boots": TOP,
    "ranger_bracers": TOP, "ranger_pauldron": TOP, "peasant_boots": TOP,
    "bare_arms": SKIN, "peasant_cuffs": OUTER, "hair_long": SKIN, "ranger_hood": TOP,
    "f_head": SKIN, "f_hands": SKIN, "f_hair_long": SKIN, "f_sleeves": INNER, "f_loose_trousers": INNER, "f_loose_tunic": OUTER,
    "f_hood": TOP, "f_boots": TOP,
    "f_wool_sleeves": INNER, "f_robe": TOP,
}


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


def stretch(objects, names, poses):
    return {clip: round(float(np.percentile(ratios(objects, names, frames), 99)), 3) for clip, frames in poses.items()}


def soft(parts):
    return [o for o in parts if catalog.PARTS[o.name]["kind"] == "soft"]


def rigid_range(parts, names, poses):
    chosen = [o for o in parts if catalog.PARTS[o.name].get("rigid")]
    if not chosen:
        return None
    r = np.concatenate([ratios(chosen, names, frames) for frames in poses.values()])
    return [round(float(r.min()), 4), round(float(r.max()), 4)]


def coming_through(parts, names, poses):
    """{clip: the worst frame's share of the character's pixels, in percent, for skin and for an inner garment}"""
    v, tris, w, layer, owner, start = [], [], [], [], [], 0
    for i, o in enumerate(parts):
        v.append(mk.positions(o))
        t = mk.triangles(o)
        tris.append(t + start)
        layer.append(np.full(len(t), LAYERS.get(o.name, 0)))
        owner.append(np.full(len(t), i))
        w.append(mk.weights(o, names))
        start += len(v[-1])
    v, tris, w, layer, owner = np.vstack(v), np.vstack(tris), np.vstack(w), np.concatenate(layer), np.concatenate(owner)
    rest = v[tris].mean(axis=1)
    out = {}
    for clip, frames in poses.items():
        worst = {"skin": (0.0, 0, None), "cloth": (0.0, 0, None)}
        for f, mats in enumerate(frames):
            p = mk.deform(v, w, mats)
            bvh = BVHTree.FromPolygons([tuple(x) for x in p], [tuple(t) for t in tris])
            low, high = p.min(axis=0), p.max(axis=0)
            for k in range(YAWS):
                hits, through = _view(bvh, layer, rest, low, high, 2 * np.pi * k / YAWS)
                for kind in worst:
                    pairs = [(a, b) for a, b in through if (layer[a] == SKIN) == (kind == "skin")]
                    share = 100.0 * len(pairs) / max(hits, 1)
                    if share > worst[kind][0]:
                        names_hit = [f"{parts[owner[a]].name} > {parts[owner[b]].name}" for a, b in pairs]
                        worst[kind] = (share, f, max(set(names_hit), key=lambda n: (names_hit.count(n), n)))
        out[clip] = {k: {"percent": round(s, 3), "frame": f, "mostly": m} for k, (s, f, m) in worst.items()}
    return out


def _view(bvh, layer, rest, low, high, yaw):
    mid = (low + high) / 2
    eye = Vector((mid[0] + CAMERA_DISTANCE * np.sin(yaw), mid[1] + CAMERA_DISTANCE * np.cos(yaw), CAMERA_HEIGHT))
    side = Vector((np.cos(yaw), -np.sin(yaw), 0))
    half = max(high[0] - low[0], high[1] - low[1]) / 2 + 0.05
    hits, through = 0, []
    for a in np.arange(-half, half, PIXEL):
        for z in np.arange(low[2], high[2], PIXEL):
            ray = (Vector((mid[0], mid[1], z)) + side * a - eye).normalized()
            point, _, face, _ = bvh.ray_cast(eye, ray, 6.0)
            if face is None:
                continue
            hits += 1
            if not SKIN <= layer[face] < TOP:
                continue
            _, normal, behind, _ = bvh.ray_cast(point + ray * 1e-4, ray, POKE)
            if behind is not None and layer[behind] > layer[face] and normal.dot(ray) < 0:
                if np.linalg.norm(rest[behind] - rest[face]) < COVERS:
                    through.append((face, behind))
    return hits, through
