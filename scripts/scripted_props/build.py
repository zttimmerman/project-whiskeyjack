#!/usr/bin/env python3
"""Builds scripted props and their two shared atlases in headless Blender:

    python3 scripts/scripted_props/build.py [asset-id ...] [--out DIR]     # default: every scripted brief

Each asset is a generator in generators/ plus the variant and seed in its brief (assets/briefs/<id>.yaml,
`source: scripted`). This is the quick loop while shaping a generator: it writes GLBs only, to .replay-out/scripted/.
`scripts/pipeline.py <id> --stage all` builds the shipped mesh through run_blender() and records it.
Shading reuses the pipeline's flat_shade_by_angle (scripts/blender_cleanup.py)."""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ATLASES = ROOT / "assets" / "atlases" / "scripted"
SCRATCH = ROOT / ".replay-out" / "scripted"
sys.path[:0] = [str(HERE), str(ROOT / "scripts"), str(ROOT / "scripts" / "tools")]


def run_blender(briefs, out, atlases=None):
    """Builds these briefs' GLBs into `out`, and the two atlases into `atlases` when given."""
    import pipeline
    out.mkdir(parents=True, exist_ok=True)
    if atlases:
        atlases.mkdir(parents=True, exist_ok=True)
    jobs = [{k: b.get(k) for k in ("asset_id", "generator", "variant", "seed", "atlas")} for b in briefs]
    plan = json.dumps({"out": str(out), "atlases": str(atlases) if atlases else None, "jobs": jobs})
    proc = pipeline.godot_timeout.run([pipeline.BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-P", __file__, "--", plan],
                                      "scripted props build", "BLENDER_TIMEOUT", 300, capture_output=True, text=True)
    if proc.returncode:
        raise pipeline.PipelineError("scripted props build failed:\n" + proc.stdout[-2000:] + proc.stderr[-2000:])
    return [line for line in proc.stdout.splitlines() if line.startswith("BUILT")]


def inside_blender(plan):
    import importlib

    import bpy
    import numpy as np

    import atlas
    import blender_cleanup
    from builder import Builder
    bpy.ops.wm.read_factory_settings(use_empty=True)
    materials = {}
    for name in atlas.ATLASES if plan["atlases"] else sorted({j["atlas"] for j in plan["jobs"]}):
        started = time.time()
        pixels = np.ones((atlas.SIZE, atlas.SIZE, 4), np.float32)
        pixels[..., :3] = atlas.paint(name)[::-1]
        img = bpy.data.images.new(f"scripted_{name}", atlas.SIZE, atlas.SIZE, alpha=False)
        img.pixels.foreach_set(pixels.ravel())
        img.filepath_raw, img.file_format = str(Path(plan["atlases"] or plan["out"]) / f"{name}.png"), "PNG"
        img.save()
        img.pack()
        if plan["atlases"]:
            regions = {k: v[:4] for k, v in atlas.ATLASES[name].items()}
            (Path(plan["atlases"]) / f"{name}.json").write_text(json.dumps({"size": atlas.SIZE, "regions": regions}) + "\n")
        else:
            Path(img.filepath_raw).unlink()
        print(f"BUILT atlas {name} {time.time() - started:.2f} s")
        mat = materials[name] = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Roughness"].default_value = 1.0
        bsdf.inputs["Metallic"].default_value = 0.0
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = img
        mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    for job in plan["jobs"]:
        started = time.time()
        b = Builder(job["seed"], job["atlas"])
        importlib.import_module(f"generators.{job['generator']}").build(b, job["variant"])
        me = bpy.data.meshes.new(job["asset_id"])
        me.from_pydata(b.verts, [], b.faces)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", [c for f in b.uvs for p in f for c in p])
        me.materials.append(materials[job["atlas"]])
        obj = bpy.data.objects.new(job["asset_id"], me)
        bpy.context.scene.collection.objects.link(obj)
        blender_cleanup.flat_shade_by_angle([obj], None, {})
        for o in bpy.context.scene.objects:
            o.select_set(o == obj)
        bpy.ops.export_scene.gltf(filepath=str(Path(plan["out"]) / f"{job['asset_id']}.glb"), export_format="GLB", use_selection=True,
                                  export_yup=True, export_animations=False)
        print(f"BUILT {job['asset_id']} {time.time() - started:.2f} s")


def main():
    import argparse

    import check
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("assets", nargs="*")
    ap.add_argument("--out", type=Path, default=SCRATCH)
    args = ap.parse_args()
    print("\n".join(run_blender(check.scripted_briefs(args.assets), args.out, args.out)))


if __name__ == "__main__":
    if "--" in sys.argv:
        inside_blender(json.loads(sys.argv[sys.argv.index("--") + 1]))
    else:
        main()
