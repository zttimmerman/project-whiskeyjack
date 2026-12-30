"""Swappable gear trial: what comes through what, and where a look into empty clothes is possible, for outfits in every
clip, seen as the game's camera sees them (measure.py's own rays). gear.py runs it:

    blender -b <out>/worn.blend --factory-startup -P scripts/tools/trials/gear/check.py -- --poses <json> --out <dir> \
        --outfits <name|piece+piece+...>,...

`today` is the shipped line_soldier. Its parts are joined, so only its `inside` can be measured here; what comes through on
it is in its manifest.
"""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(HERE), str(ROOT / "scripts" / "shared_body"), str(ROOT / "scripts")]
import build  # noqa: E402
import catalog  # noqa: E402
import measure  # noqa: E402
import meshkit as mk  # noqa: E402
import pieces as P  # noqa: E402

LAYERS = {**measure.LAYERS, "belt": measure.TOP, "peasant_cuffs": measure.INNER}
WORST_SHOWN = 6


def worn_objects(worn):
    parts = {p["part"] for n in worn for p in P.PIECES[n]["parts"]}
    bare = P.bare(worn)
    return [o for o in bpy.data.objects if o.name in parts or (o.name.startswith("skin_") and o.name[5:].rsplit("_", 1)[0] in bare)]


def layer_of(name):
    return (0 if "hair" in name else measure.SKIN) if name.startswith("skin_") else LAYERS.get(name, 0)


def look(objects, names, poses, layered=True):
    """{clip: {"through": {pair: worst %}, "inside": {part: worst %}}}"""
    v, t, w, owner, layer, start = [], [], [], [], [], 0
    for i, o in enumerate(objects):
        v.append(mk.positions(o))
        t.append(mk.triangles(o) + start)
        w.append(mk.weights(o, names))
        owner.append(np.full(len(t[-1]), i))
        layer.append(np.full(len(t[-1]), layer_of(o.name)))
        start += len(v[-1])
    v, t, w, owner, layer = np.vstack(v), np.vstack(t), np.vstack(w), np.concatenate(owner), np.concatenate(layer)
    rest, out = v[t].mean(axis=1), {}
    for clip, frames in poses.items():
        through, inside = {}, {}
        for f, mats in enumerate(frames):
            p = mk.deform(v, w, mats)
            bvh = BVHTree.FromPolygons([tuple(x) for x in p], [tuple(x) for x in t])
            low, high = p.min(axis=0), p.max(axis=0)
            for k in range(measure.YAWS):
                yaw = 2 * np.pi * k / measure.YAWS
                hits, into = backs(bvh, low, high, yaw)
                tally(inside, [objects[owner[a]].name for a in into], hits, f)
                tally(inside, ["all"] * len(into), hits, f)
                if layered:
                    hits, pairs = measure._view(bvh, layer, rest, low, high, yaw)
                    tally(through, [f"{objects[owner[a]].name} > {objects[owner[b]].name}" for a, b in pairs], hits, f)
        out[clip] = {"through": top(through), "inside": top(inside)}
    return out


def tally(worst, found, hits, frame):
    for name in set(found):
        share = 100 * found.count(name) / max(hits, 1)
        if share > worst.get(name, (0, 0))[0]:
            worst[name] = (round(share, 3), frame)


def top(worst):
    return dict(sorted(worst.items(), key=lambda x: -x[1][0])[:WORST_SHOWN])


def backs(bvh, low, high, yaw):
    """(rays that hit him, the faces first seen from behind): a look into an empty sleeve, collar or trouser leg."""
    mid = (low + high) / 2
    eye = Vector((mid[0] + measure.CAMERA_DISTANCE * np.sin(yaw), mid[1] + measure.CAMERA_DISTANCE * np.cos(yaw), measure.CAMERA_HEIGHT))
    side = Vector((np.cos(yaw), -np.sin(yaw), 0))
    half = max(high[0] - low[0], high[1] - low[1]) / 2 + 0.05
    hits, into = 0, []
    for a in np.arange(-half, half, measure.PIXEL):
        for z in np.arange(low[2], high[2], measure.PIXEL):
            ray = (Vector((mid[0], mid[1], z)) + side * a - eye).normalized()
            _, normal, face, _ = bvh.ray_cast(eye, ray, 6.0)
            if face is not None:
                hits += 1
                if normal.dot(ray) > 0:
                    into.append(face)
    return hits, into


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--poses", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--outfits", required=True)
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    lock, marks = mk.import_gltf(ROOT / catalog.SKELETONS["male"])
    for o in marks.values():
        bpy.data.objects.remove(o)
    names = [b.name for b in lock.data.bones]
    poses = mk.load_poses(args.poses, ROOT / "data/rigs/quaternius_bone_map.tres", names)
    report = {}
    for outfit in args.outfits.split(","):
        if outfit == "today":
            _, meshes = mk.import_gltf(ROOT / "assets/meshes/line_soldier.glb")
            report[outfit] = look(list(meshes.values()), names, poses, layered=False)
        else:
            worn = P.OUTFITS.get(outfit) or outfit.split("+")
            objects = worn_objects(worn)
            report[outfit] = look(objects, names, poses)
            soft = [o for o in objects if o.name in catalog.PARTS and catalog.PARTS[o.name]["kind"] == "soft"]
            report[outfit]["stretch_p99"] = measure.stretch(soft, names, poses)
            src = build.Sources({"skeleton": catalog.SKELETONS["male"]})
            artist = {a.name: a for o in soft if catalog.PARTS[o.name].get("shape") != "collar" for a in src.artist(o.name)}
            report[outfit]["stretch_p99_artist"] = measure.stretch(list(artist.values()), names, poses)
    args.out.write_text(json.dumps(report, indent=1) + "\n")


if __name__ == "__main__":
    main()
