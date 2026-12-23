"""Shared-body trial: headless review photos of posed characters (no window, no Godot).

    blender -b --factory-startup -P scripts/tools/trials/shared_body/photo.py -- shots.json

shots.json: [{"out", "size": [w, h], "camera": [x, y, z], "target": [x, y, z], "lens", "ortho" (width, optional),
"items": [{"model", "poses", "clip", "frame", "x", "turn" (degrees)}]}]. Blender axes; the character faces -Y.
Lights follow Level 1's standard: a cool key, warm ambient, a warm fill on the camera side.
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import meshkit as mk  # noqa: E402

RIGS = HERE.parents[3] / "data/rigs"


def place(item):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=item["model"])
    new = [o for o in bpy.data.objects if o not in before]
    arm = next(o for o in new if o.type == "ARMATURE")
    names = [b.name for b in arm.data.bones]
    rig = "mixamorig" if any(n.startswith("mixamorig") for n in names) else "quaternius"
    mats = None
    if item.get("clip"):
        mats = mk.load_poses(item["poses"], RIGS / f"{rig}_bone_map.tres", names)[item["clip"]][item["frame"]]
    turn = math.radians(item.get("turn", 0))
    spin = np.array([[math.cos(turn), -math.sin(turn), 0], [math.sin(turn), math.cos(turn), 0], [0, 0, 1]])
    for o in new:
        if o.type != "MESH" or o.name.startswith("Icosphere"):
            if o != arm:
                bpy.data.objects.remove(o)
            continue
        world = o.matrix_world.copy()
        o.parent = None
        o.modifiers.clear()
        o.data.transform(world)
        o.matrix_world.identity()
        v = mk.positions(o)
        if mats is not None:
            v = mk.deform(v, mk.weights(o, names), mats)
        mk.set_positions(o, v @ spin.T + [item.get("x", 0), item.get("y", 0), 0])
        for slot in o.material_slots:
            bsdf = next(n for n in slot.material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            if not bsdf.inputs["Roughness"].is_linked:
                bsdf.inputs["Specular IOR Level"].default_value = 0
    bpy.data.objects.remove(arm)


def light(kind, energy, color, direction):
    data = bpy.data.lights.new("l", kind)
    data.energy, data.color = energy, color
    o = bpy.data.objects.new("l", data)
    o.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(o)


def shoot(shot):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for item in shot["items"]:
        place(item)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.exposure = shot.get("exposure", 0)
    sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    bg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.27, 0.215, 0.17, 1)
    bg.inputs[1].default_value = 1.0
    light("SUN", 2.6, (0.78, 0.84, 1), (0.5, 0.75, -0.75))
    light("SUN", 1.1, (1, 0.72, 0.45), (-0.8, 0.5, -0.3))
    bpy.ops.mesh.primitive_plane_add(size=30)
    floor = bpy.data.materials.new("floor")
    floor.use_nodes = True
    next(n for n in floor.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs[0].default_value = (0.09, 0.08, 0.07, 1)
    bpy.context.object.data.materials.append(floor)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location = shot["camera"]
    cam.rotation_euler = (Vector(shot["target"]) - Vector(shot["camera"])).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = shot.get("lens", 50)
    if "ortho" in shot:
        cam.data.type, cam.data.ortho_scale = "ORTHO", shot["ortho"]
    sc.render.resolution_x, sc.render.resolution_y = shot["size"]
    sc.render.filepath = shot["out"]
    if shot["out"].endswith(".jpg"):
        sc.render.image_settings.file_format = "JPEG"
        sc.render.image_settings.quality = 88
    bpy.ops.render.render(write_still=True)


for s in json.load(open(sys.argv[sys.argv.index("--") + 1])):
    shoot(s)
    print("PHOTO", s["out"])
