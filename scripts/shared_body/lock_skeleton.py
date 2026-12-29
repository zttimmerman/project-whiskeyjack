"""Shared body: write the rest skeleton every part and character must match, from the CC0 outfit pack.

    blender -b --factory-startup -P scripts/shared_body/lock_skeleton.py -- assets/shared_body/male_skeleton.glb

It's the skeleton of the Quaternius Legacy outfits and hairstyles. The GLB carries one tiny triangle per bone, bound
100% to it, so Godot keeps every joint in the skin (dump_poses.gd needs that). Run once; only a new pack changes it.
"""
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import catalog  # noqa: E402

pack, model, _ = catalog.FILES["ranger"]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(HERE.parents[1] / catalog.PACKS[pack] / model))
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
bpy.ops.export_scene.gltf(filepath=sys.argv[-1], export_format="GLB", export_animations=False, export_yup=True)
print("LOCK", len(arm.data.bones), "bones ->", sys.argv[-1])
