"""Shared body: the numbers a character must meet, taken from the real retargeted clips (dump_poses.gd).

- Edge stretch: posed edge length over rest length, 99th percentile over all frames of a clip. The baseline is the
  untouched outfit with the artist's own weights.
- Coming through: rays from around the gameplay camera's height and distance. A pixel counts when the first thing hit
  is an inner layer (skin, or a sleeve) and the outer side of a garment worn over that spot (within 6 cm of it in the
  rest pose, so a hand resting on a thigh doesn't count) lies less than 2 cm behind it.
"""
import catalog
import faces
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
    "f_wool_sleeves": INNER, "f_robe": TOP, "wool_sleeves": INNER, "robe": TOP, "f_apron": TOP, "apron": TOP,
    "f_cloak": TOP, "cloak": TOP, "f_belt_pouch": TOP, "belt_pouch": TOP, "f_herb_bundles": TOP, "herb_bundles": TOP,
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


NECK_VIEWS, NECK_DOWN = 8, (0.0, 0.35)  # directions round them, and how steeply the camera looks down (radians)
NECK_WIDE, NECK_BELOW, NECK_ABOVE = 0.16, 0.10, 0.12  # metres round the hood's edge that are looked at
NECK_STEP = (0.01, 0.005)  # across and up
NECK_FROM_CHIN = 0.015  # skin this far under the chin, in the rest pose, is neck


def bare_neck(parts, names, poses):
    """{clip: cm}: the tallest strip of skin that shows between a hood's lower edge and what lies on the shoulders, from any
    side, in any frame. Only the neck counts: a face leans out of its hood. {} without a hood."""
    hood = next((o for o in parts if o.name.endswith("hood")), None)
    if hood is None:
        return {}
    v, tris, w, owner, start = [], [], [], [], 0
    for o in parts:
        v.append(mk.positions(o))
        t = mk.triangles(o)
        tris.append(t + start)
        kind = np.full(len(t), 2 if o == hood else 0)
        if o.name in catalog.HEADS:
            chin = faces.LANDMARKS["female" if o.name.startswith("f_") else "male"]["chin"][1]
            kind[v[-1][t][:, :, 2].max(axis=1) < chin - NECK_FROM_CHIN] = 1
        owner += kind.tolist()
        w.append(mk.weights(o, names))
        start += len(v[-1])
    v, tris, w = np.vstack(v), np.vstack(tris), np.vstack(w)
    hv, hw = mk.positions(hood), mk.weights(hood, names)
    out = {}
    for clip, frames in poses.items():
        worst = 0
        for mats in frames:
            p, h = mk.deform(v, w, mats), mk.deform(hv, hw, mats)
            bvh = BVHTree.FromPolygons([tuple(x) for x in p], [tuple(t) for t in tris])
            mid, low = (h.min(axis=0) + h.max(axis=0)) / 2, h[:, 2].min()
            for k in range(NECK_VIEWS):
                for down in NECK_DOWN:
                    worst = max(worst, _bare_strip(bvh, owner, mid, low, 2 * np.pi * k / NECK_VIEWS, down))
        out[clip] = round(100 * worst * NECK_STEP[1], 1)
    return out


def _bare_strip(bvh, owner, mid, low, yaw, down):
    """The most skin samples in one upright line of this view that lie under the hood's lowest point in that line."""
    way = Vector((-np.sin(yaw) * np.cos(down), -np.cos(yaw) * np.cos(down), -np.sin(down)))
    side, most = np.array([np.cos(yaw), -np.sin(yaw), 0]), 0
    for a in np.arange(-NECK_WIDE, NECK_WIDE, NECK_STEP[0]):
        skin = 0
        for z in np.arange(low - NECK_BELOW, low + NECK_ABOVE, NECK_STEP[1]):
            at = Vector((*(mid[:2] + side[:2] * a), z)) - way * 1.0
            face = bvh.ray_cast(at, way, 3.0)[2]
            what = owner[face] if face is not None else 0
            if what == 2:
                most = max(most, skin)
                break
            skin += what == 1
    return most
