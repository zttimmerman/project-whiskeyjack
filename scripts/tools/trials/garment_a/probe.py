"""Trial garment A: what the garment has to fit, printed in the idle pose (Blender axes: -y is her front).
    blender -b --factory-startup -P probe.py -- <params.json> <poses.json>"""
import json
import sys
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "scripts/shared_body"), str(ROOT / "scripts")]
import build  # noqa: E402
import meshkit as mk  # noqa: E402

params_path, poses_path = sys.argv[sys.argv.index("--") + 1:][:2]
params = json.loads(Path(params_path).read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
src = build.Sources(params)
poses = mk.load_poses(poses_path, ROOT / params["bone_map"], src.names)
parts = build.assemble(src, [p for p in params["parts"] if p["part"] != "f_robe"], poses)
print(src.names)
for name, o in parts.items():
    v, w = mk.positions(o), mk.weights(o, src.names)
    used = sorted(((round(float(w[:, i].sum() / len(w)), 2), n) for i, n in enumerate(src.names)), reverse=True)[:7]
    print(f"\n{name}: bind z {v[:, 2].min():.2f}..{v[:, 2].max():.2f} |x| {np.abs(v[:, 0]).max():.2f}", used)
    for clip, f in (("idle", 0), ("walk", 0), ("walk", 6)):
        p = mk.deform(v, w, poses[clip][f])
        for z in np.arange(0.1, 1.75, 0.1 if clip == "walk" else 0.05):
            s = p[np.abs(p[:, 2] - z) < 0.02]
            if len(s) > 3:
                print(f"  {clip}{f} z{z:.2f} x {s[:, 0].min():+.3f}..{s[:, 0].max():+.3f} y {s[:, 1].min():+.3f}..{s[:, 1].max():+.3f}")
