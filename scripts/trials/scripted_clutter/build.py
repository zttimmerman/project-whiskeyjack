#!/usr/bin/env python3
"""Builds the scripted clutter GLBs and the shared atlas in headless Blender. One command, no arguments needed:

    python3 scripts/trials/scripted_clutter/build.py [asset ...]     # writes assets/trials/scripted_clutter/

Each asset is a generator module (crate, brazier, sword, wall) plus a seed from specs.json. Shading reuses the pipeline's
flat_shade_by_angle (scripts/blender_cleanup.py). Every GLB embeds the same atlas."""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ASSETS = ROOT / "assets" / "trials" / "scripted_clutter"
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
sys.path[:0] = [str(HERE), str(ROOT / "scripts"), str(ROOT / "scripts" / "tools")]


def run_blender(names, out):
    import godot_timeout
    out.mkdir(parents=True, exist_ok=True)
    proc = godot_timeout.run([BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-P", __file__, "--", out, *names],
                             "scripted clutter build", "BLENDER_TIMEOUT", 300, capture_output=True, text=True)
    if proc.returncode:
        raise SystemExit(proc.stdout[-3000:] + proc.stderr[-3000:])
    print("\n".join(line for line in proc.stdout.splitlines() if line.startswith("BUILT")))


def inside_blender(out, names):
    import importlib

    import bpy
    import numpy as np

    import atlas
    import blender_cleanup
    from clutter import Builder
    bpy.ops.wm.read_factory_settings(use_empty=True)
    started = time.time()
    pixels = np.ones((atlas.SIZE, atlas.SIZE, 4), np.float32)
    pixels[..., :3] = atlas.paint()[::-1]
    img = bpy.data.images.new("clutter_atlas", atlas.SIZE, atlas.SIZE, alpha=False)
    img.pixels.foreach_set(pixels.ravel())
    img.filepath_raw, img.file_format = str(out / "atlas.png"), "PNG"
    img.save()
    img.pack()
    (out / "atlas.json").write_text(json.dumps({"size": atlas.SIZE, "regions": atlas.REGIONS}) + "\n")
    print(f"BUILT atlas {time.time() - started:.2f} s")
    mat = bpy.data.materials.new("clutter")
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Metallic"].default_value = 0.0
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = img
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    specs = json.loads((HERE / "specs.json").read_text())["assets"]
    jobs = {n: (specs[n]["generator"], "build", specs[n]["seed"]) for n in names}
    if "brazier" in jobs:
        jobs["brazier_flame"] = ("brazier", "flame", specs["brazier"]["seed"])
    for name, (module, fn, seed) in jobs.items():
        started = time.time()
        b = Builder(seed)
        getattr(importlib.import_module(module), fn)(b)
        me = bpy.data.meshes.new(name)
        me.from_pydata(b.verts, [], b.faces)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", [c for f in b.uvs for p in f for c in p])
        me.materials.append(mat)
        obj = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(obj)
        blender_cleanup.flat_shade_by_angle([obj], None, {})
        for o in bpy.context.scene.objects:
            o.select_set(o == obj)
        bpy.ops.export_scene.gltf(filepath=str(out / f"{name}.glb"), export_format="GLB", use_selection=True, export_yup=True,
                                  export_animations=False)
        print(f"BUILT {name} {time.time() - started:.2f} s")


if __name__ == "__main__":
    if "--" in sys.argv:
        target, *wanted = sys.argv[sys.argv.index("--") + 1:]
        inside_blender(Path(target), wanted)
    else:
        run_blender(sys.argv[1:] or list(json.loads((HERE / "specs.json").read_text())["assets"]), ASSETS)
