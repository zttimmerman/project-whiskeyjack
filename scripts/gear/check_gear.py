"""The hero's gear: what one outfit measures in every clip, against the one-mesh hero the user approved. gear.py runs it:

    blender -b --factory-startup -P scripts/gear/check_gear.py -- --poses <json> --out <json> --worn <asset id,...|today> <parts.blend>...

- stretch: the soft clothes' 99th-percentile edge stretch, as a share of the artist's own (art bible, outfit_stretch_p99_ratio)
- skin, cloth: an inner layer showing in front of the one over it, in percent of him, worst frame and side (measure.py's rays)
- inside: a look into empty clothes: the first face a ray meets is seen from behind
`today` is line_soldier. Its parts are joined, so only `inside` is measured here; the rest is in its manifest.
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
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "scripts" / "shared_body"), str(ROOT / "scripts")]
import build  # noqa: E402
import catalog  # noqa: E402
import gear_catalog as G  # noqa: E402
import measure  # noqa: E402
import meshkit as mk  # noqa: E402

LAYERS = {**measure.LAYERS, "belt": measure.TOP, "peasant_cuffs": measure.INNER}
KINDS = ("skin", "cloth", "inside")


def layer_of(name):
    return (0 if "hair" in name else measure.SKIN) if name.startswith("skin_") else LAYERS[name]


def look(objects, names, poses, layered=True):
    """{clip: {kind: worst %}} and {clip: {kind: [mostly what (and how high on him, in the rest pose), frame]}}"""
    v, t, w, owner, layer, start = [], [], [], [], [], 0
    for i, o in enumerate(objects):
        v.append(mk.positions(o))
        t.append(mk.triangles(o) + start)
        w.append(mk.weights(o, names))
        owner.append(np.full(len(t[-1]), i))
        layer.append(np.full(len(t[-1]), layer_of(o.name) if layered else 0))
        start += len(v[-1])
    v, t, w, owner, layer = np.vstack(v), np.vstack(t), np.vstack(w), np.concatenate(owner), np.concatenate(layer)
    rest, worst, mostly = v[t].mean(axis=1), {}, {}
    for clip, frames in poses.items():
        worst[clip], mostly[clip] = dict.fromkeys(KINDS, 0.0), {}
        for f, mats in enumerate(frames):
            p = mk.deform(v, w, mats)
            bvh = BVHTree.FromPolygons([tuple(x) for x in p], [tuple(x) for x in t])
            low, high = p.min(axis=0), p.max(axis=0)
            for k in range(measure.YAWS):
                yaw = 2 * np.pi * k / measure.YAWS
                hits, into = backs(bvh, low, high, yaw)
                found = {"inside": [f"{objects[owner[a]].name} at {rest[a][2]:.1f} m" for a in into]}
                if layered:
                    hits, pairs = measure._view(bvh, layer, rest, low, high, yaw)
                    for kind in ("skin", "cloth"):
                        found[kind] = [f"{objects[owner[a]].name} > {objects[owner[b]].name}" for a, b in pairs
                                       if (layer[a] == measure.SKIN) == (kind == "skin")]
                for kind, spots in found.items():
                    share = round(100 * len(spots) / max(hits, 1), 3)
                    if share > worst[clip][kind]:
                        counts = {n: round(100 * spots.count(n) / hits, 2) for n in sorted(set(spots))}
                        worst[clip][kind] = share
                        mostly[clip][kind] = [dict(sorted(counts.items(), key=lambda x: -x[1])[:3]), f]
    return worst, mostly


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
    ap.add_argument("--worn", required=True)
    ap.add_argument("blends", nargs="*")
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    src = build.Sources({"skeleton": catalog.SKELETONS["male"]})
    poses = mk.load_poses(args.poses, ROOT / "data/rigs/quaternius_bone_map.tres", src.names)
    if args.worn == "today":
        _, meshes = mk.import_gltf(ROOT / "assets/meshes/line_soldier.glb")
        worst, mostly = look(list(meshes.values()), src.names, poses, layered=False)
    else:
        worn, objects = args.worn.split(","), []
        bare = G.bare(worn, G.load_pieces())
        for blend in args.blends:
            with bpy.data.libraries.load(blend) as (there, here):
                here.objects = [n for n in there.objects if not n.startswith("skin_") or n[5:].rsplit("_", 1)[0] in bare]
            for o in here.objects:
                bpy.context.collection.objects.link(o)
            objects += here.objects
        worst, mostly = look(objects, src.names, poses)
        soft = measure.soft([o for o in objects if not o.name.startswith("skin_")])
        artist = {a.name: a for o in soft if catalog.PARTS[o.name].get("shape") != "collar" for a in src.artist(o.name)}
        mine, theirs = measure.stretch(soft, src.names, poses), measure.stretch(list(artist.values()), src.names, poses)
        for clip in poses:
            worst[clip]["stretch"] = round(mine[clip] / theirs[clip], 3)
    args.out.write_text(json.dumps({"worst": worst, "mostly": mostly}, indent=1) + "\n")


if __name__ == "__main__":
    main()
