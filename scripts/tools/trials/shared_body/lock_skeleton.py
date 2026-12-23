"""Shared-body trial: write the locked male rest skeleton every part must match.

    blender -b --factory-startup -P scripts/tools/trials/shared_body/lock_skeleton.py -- <packs dir> <out.glb>

The skeleton is the one the Quaternius Legacy outfits and hairstyles use. The GLB carries one tiny
triangle per bone, bound 100% to it, so Godot keeps every joint in the skin (dump_poses.gd needs that).
"""
import sys
from pathlib import Path

import bpy

packs, out = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
src = Path(packs) / "mco/Modular Character Outfits - Fantasy[Standard]/Legacy/Exports/glTF (Godot-Unreal)/Outfits/Male_Ranger.gltf"
bpy.ops.import_scene.gltf(filepath=str(src))
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
for o in list(bpy.data.objects):
    if o != arm:
        bpy.data.objects.remove(o)
arm.name = arm.data.name = "Armature"
verts, faces = [], []
for i, b in enumerate(arm.data.bones):
    h = b.head_local
    verts += [h, h + type(h)((0.004, 0, 0)), h + type(h)((0, 0, 0.004))]
    faces.append((3 * i, 3 * i + 1, 3 * i + 2))
me = bpy.data.meshes.new("LockMarkers")
me.from_pydata(verts, [], faces)
ob = bpy.data.objects.new("LockMarkers", me)
bpy.context.collection.objects.link(ob)
ob.parent = arm
ob.modifiers.new("Armature", "ARMATURE").object = arm
for i, b in enumerate(arm.data.bones):
    ob.vertex_groups.new(name=b.name).add([3 * i, 3 * i + 1, 3 * i + 2], 1.0, "REPLACE")
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_animations=False, export_yup=True)
print("LOCK", len(arm.data.bones), "bones ->", out)
