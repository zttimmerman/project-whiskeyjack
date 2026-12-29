"""Trial garment A: does anything come through the robe, on frames the fitting didn't use? The build's own measure only
counts skin, sleeves and trousers, so this counts legs and boots outside the robe, and hands inside it, per frame.
    blender -b --factory-startup -P check.py -- <params.json> <fitting poses.json> <finer poses.json>"""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "scripts/shared_body"), str(ROOT / "scripts")]
import build  # noqa: E402
import garment_a as ga  # noqa: E402
import meshkit as mk  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
params = json.loads(Path(args[0]).read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
src = build.Sources(params)
fitting, finer = (mk.load_poses(p, ROOT / params["bone_map"], src.names) for p in args[1:3])
parts = build.assemble(src, params["parts"], fitting)
code = np.empty(len(parts["f_robe"].data.loops) * 3, dtype=np.float32)
parts["f_robe"].data.attributes["quilt"].data.foreach_get("vector", code)
code = code.reshape(-1, 3)[::3, 2]
body = ga.Body(parts, src.names, finer)
v, t, w = body.data["f_robe"]
body.data["skirt"] = (v, t[code + 1e-4 < ga.CAPE], w)
print("CHECK robe", len(t), "triangles before hidden faces go")
for clip, frames in finer.items():
    for f, mats in enumerate(frames):
        robe, robe_t, _ = body.soup([("skirt", [])], mats)
        used = np.unique(robe_t)
        legs = body.bvh([("f_loose_trousers", []), ("f_boots", [])], mats)
        skirt = body.bvh([("skirt", [])], mats)
        waist = robe[used][robe[used, 2] < 0.95]
        mid = (waist.min(axis=0) + waist.max(axis=0)) / 2

        def outward(p):
            d = np.array([p[0] - mid[0], p[1] - mid[1], 0])
            return Vector(d / max(np.linalg.norm(d), 1e-6))

        legs_out = [(ga.last_hit(legs, p, outward(p), 0.3), p) for p in waist]
        deep = max(legs_out, key=lambda x: x[0])
        hands = mk.deform(body.data["f_hands"][0], body.data["f_hands"][2], mats)
        low = [p for p in hands if p[2] < 0.98]
        inside = [r for r in (skirt.ray_cast(Vector(p), outward(p), 0.2)[3] for p in low) if r is not None]
        print(f"CHECK {clip} {f:2d}: {sum(d > 0 for d, _ in legs_out)} of {len(waist)} skirt points inside a leg, "
              f"deepest {deep[0] * 100:.1f} cm at {np.round(deep[1], 2)}; {len(inside)} hand points in the skirt, "
              f"deepest {max(inside, default=0) * 100:.1f} cm")
