"""Shared-body trial: build both trial characters from the CC0 Quaternius packs, in one run.

    blender -b --factory-startup -P scripts/tools/trials/shared_body/build_characters.py -- \
        --packs .downloads --poses .replay-out/poses.json --out assets/trials/shared_body [--only character1]

Order: assert every part's joints against the locked skeleton (0.1 cm), refit the free body onto it, build
the scripted garments, remove faces no pose can show, pack and bake one atlas, reduce to the triangle limit,
write each variant as .gltf + .bin + texture. Writes build_report.json. See docs/trials/shared-base-body.md.
"""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE))
import bakekit as bk  # noqa: E402
import looks  # noqa: E402
import measure  # noqa: E402
import meshkit as mk  # noqa: E402

BONE_MAP = ROOT / "data/rigs/quaternius_bone_map.tres"
TRIANGLE_LIMIT = 15000
RETRO_TRIANGLES = 3500
BAKE_SIZE = 2048
VISIBILITY_POSES = {"idle": [0], "run": [2, 8], "attack_heavy": [4, 7], "dodge_roll": [6], "death": [11]}


class Sources:
    def __init__(self, packs):
        self.outfits = packs / "mco/Modular Character Outfits - Fantasy[Standard]"
        self.base = packs / "ubc/Universal Base Characters[Standard]"
        legacy = self.outfits / "Legacy/Exports/glTF (Godot-Unreal)/Outfits"
        hair = self.base / "Hairstyles/Rigged to Head Bone/glTF (Godot -Unreal)"
        self.gaps = {}
        lock_arm, self.lock_marks = mk.import_gltf(ROOT / "assets/trials/shared_body/lock_skeleton.glb")
        self.lock = lock_arm
        for o in self.lock_marks.values():
            bpy.data.objects.remove(o)
        self.names = [b.name for b in self.lock.data.bones]
        self.meshes = {}
        self.add(legacy / "Male_Ranger.gltf")
        self.add(legacy / "Male_Peasant.gltf")
        for style in ("Hair_SimpleParted", "Hair_Buzzed", "Hair_Beard"):
            self.add(hair / f"{style}.gltf")
        self.add(self.base / "Base Characters/Godot - UE/Superhero_Male_FullBody.gltf", refit=True)

    def add(self, path, refit=False):
        arm, meshes = mk.import_gltf(path)
        gap, bone = mk.joint_gap_cm(arm, self.lock)
        self.gaps[path.stem] = {"max_joint_gap_cm": gap, "bone": bone, "refit": refit}
        if gap > mk.JOINT_TOLERANCE_CM and not refit:
            raise SystemExit(f"{path.name}: {bone} is {gap} cm from the locked skeleton")
        for name, o in meshes.items():
            if refit:
                mk.refit(o, arm, self.lock)
            o.name = name
            self.meshes[name] = o
        bpy.data.objects.remove(arm)

    def take(self, name, as_name):
        return mk.copy(self.meshes[name], as_name)


def split_by_material(src, name, material, as_name):
    """The faces of a source mesh that use one of its materials (the Ranger's sleeve mesh also holds his hands)."""
    o = src.take(name, as_name)
    index = next(i for i, s in enumerate(o.material_slots) if s.material.name.startswith(material))
    mk.keep_faces(o, [p.material_index == index for p in o.data.polygons])
    return o


def merge(objects, name):
    return mk.join(objects, name) if len(objects) > 1 else objects[0]


def unhide(parts):
    for o in parts:
        o.hide_render = False
    return parts


def neck_and_head(src, bottom=((0, 0, 1.5), (0, 0, -1)), radius=0.085):
    """The free head on its neck. Below the jaw only a neck-sized column stays, so his shoulders can't poke out."""
    o = src.take("SuperHero_Male", "skin_head")
    mk.cut(o, [bottom, ((0.13, 0, 0), (1, 0, 0)), ((-0.13, 0, 0), (-1, 0, 0))])
    v = mk.positions(o)
    inside = [
        all(v[i][2] > 1.55 or (v[i][0] ** 2 + (v[i][1] - 0.03) ** 2) ** 0.5 < radius for i in p.vertices) for p in o.data.polygons
    ]
    mk.keep_faces(o, inside)
    return o


def character1(src):
    """The pack's Ranger with the free head and a cropped hairstyle; his hood is cut down to its collar."""
    cowl = src.take("Male_Ranger_Head_Hood", "ranger_cowl")
    mk.cut(cowl, [((0, 0.03, 1.625), (0, -0.35, 1))])
    return [
        neck_and_head(src),
        split_by_material(src, "Male_Ranger_Arms", "MI_Regular", "skin_hands"),
        src.take("Hair_SimpleParted", "hair"),
        src.take("Eyebrows", "brows"),
        src.take("Eyes", "eyes"),
        split_by_material(src, "Male_Ranger_Arms", "MI_Ranger", "ranger_sleeves"),
        src.take("Male_Ranger_Body", "ranger_body"),
        cowl,
        merge([src.take("Male_Ranger_Body_Belt_1", "b1"), src.take("Male_Ranger_Body_Belt_2", "b2")], "ranger_belts"),
        src.take("Male_Ranger_Legs", "ranger_legs"),
        src.take("Male_Ranger_Feet_Boots", "ranger_boots"),
        src.take("Male_Ranger_Arms_Bracer", "ranger_bracers"),
        src.take("Male_Ranger_Acc_Pauldron", "ranger_plate"),
    ]


def shell(body, body_tree, name, planes, clearance, smooth, depth=0.012):
    """A garment from the body's own faces: cut out, relaxed so muscles vanish, then pushed clear of the body."""
    o = mk.copy(body, name)
    mk.cut(o, planes)
    mk.smooth_positions(o, smooth)
    mk.push_out(o, body_tree, clearance)
    mk.smooth_positions(o, 3, lock_border=False)
    mk.push_out(o, body_tree, clearance * 0.8, rounds=2)
    if depth:
        mk.rim(o, depth)
    return o


def character2(src):
    """The free head and hands, garments made by script from the free body's own surface, one rigid plate."""
    body = src.take("SuperHero_Male", "body")
    body_tree = mk.tree(body)
    left, right = src.take("SuperHero_Male", "hand_l"), src.take("SuperHero_Male", "hand_r")
    mk.cut(left, [((0.635, 0, 0), (-1, 0, 0))])
    mk.cut(right, [((-0.635, 0, 0), (1, 0, 0))])
    hands = merge([left, right], "skin_hands2")
    wrists = [((0.665, 0, 0), (1, 0, 0)), ((-0.665, 0, 0), (-1, 0, 0))]
    collar = ((0, 0.03, 1.53), (0, -0.4, 1))
    shirt = shell(body, body_tree, "cloth_shirt", [collar, ((0, 0, 0.915), (0, 0, -1)), *wrists], 0.016, 30, 0)
    trousers = shell(
        body, body_tree, "cloth_trousers", [((0, 0, 1.0), (0, 0, 1)), ((0, 0, 0.25), (0, 0, -1))], 0.012, 25, 0)
    mk.extend_hem(shirt, 0.79, 0.025, rows=4)
    mk.push_out(shirt, mk.tree(trousers), 0.012, only=lambda p: p[2] < 0.95)
    mk.follow(shirt, trousers, src.names, below=0.93)
    mk.rim(shirt, 0.012)
    shirt_tree = mk.tree(shirt)
    mantle = shell(
        body, shirt_tree, "leather_mantle",
        [((0, 0.03, 1.595), (0, -0.4, 1)), ((0, 0, 1.33), (0.42, 0, -1)), ((0, 0, 1.33), (-0.42, 0, -1)),
         ((0.27, 0, 0), (1, 0, 0)), ((-0.27, 0, 0), (-1, 0, 0))],
        0.014, 30, 0)
    mk.push_out(mantle, body_tree, 0.012)  # the shirt stops below the neck, so clear the neck itself too
    mk.drape(mantle, top=1.53, bottom=1.36, amount=0.03)
    mk.rim(mantle, 0.014)
    belt = shell(
        shirt, shirt_tree, "leather_belt", [((0, 0, 1.075), (0, 0, 1)), ((0, 0, 1.02), (0, 0, -1))], 0.006, 0, 0.008)
    bracers = []
    for side, bone in ((1, "lowerarm_l"), (-1, "lowerarm_r")):
        planes = [((side * 0.665, 0, 0), (side, 0, 0)), ((side * 0.49, 0, 0), (-side, 0, 0))]
        b = shell(body, shirt_tree, f"iron_bracer_{bone}", planes, 0.008, 6)
        mk.bind_rigid(b, bone)
        bracers.append(b)
    plate = src.take("Male_Ranger_Acc_Pauldron", "ranger_plate")
    mk.bind_rigid(plate, "upperarm_l")
    mk.push_out(plate, mk.tree(mantle), 0.004, rounds=1)
    bpy.data.objects.remove(body)
    return [
        neck_and_head(src, ((0, 0.03, 1.565), (0, 0.4, -1))),
        hands,
        src.take("Hair_Buzzed", "hair"),
        src.take("Hair_Beard", "beard"),
        src.take("Eyebrows", "brows"),
        src.take("Eyes", "eyes"),
        shirt,
        trousers,
        mantle,
        belt,
        merge(bracers, "iron_bracers"),
        src.take("Male_Peasant_Feet", "peasant_boots"),
        plate,
    ]


def hide_covered(parts, src, poses):
    """Drop faces nothing can see, in the rest pose or the sampled clip poses."""
    v, tris, w, start = [], [], [], 0
    owner = []
    for i, o in enumerate(parts):
        v.append(mk.positions(o))
        t = mk.triangles(o)
        tris.append(t + start)
        owner.append(np.full(len(t), i))
        w.append(mk.weights(o, src.names))
        start += len(v[-1])
    frames = [poses[c][f] for c, fs in VISIBILITY_POSES.items() for f in fs]
    seen = mk.visible_faces(np.vstack(v), np.vstack(tris), np.vstack(w), frames)
    owner = np.concatenate(owner)
    counts = {}
    for i, o in enumerate(parts):
        keep = seen[owner == i]
        counts[o.name] = [len(keep), int(keep.sum())]
        mk.keep_faces(o, keep)
    return counts


def reduce_to(o_parts, limit, ratios):
    """Collapse-reduce by part: `ratios` sets how much each part may lose first; then all scale to the limit."""
    for o in o_parts:
        mk.decimate(o, ratios.get(o.name, 1.0))
    total = sum(len(mk.triangles(o)) for o in o_parts)
    if total > limit:
        for o in o_parts:
            mk.decimate(o, 0.985 * limit / total)
    return {o.name: len(mk.triangles(o)) for o in o_parts}


def export(parts, src, out, material_images):
    """Join, bind to the locked skeleton, one material, one .gltf."""
    copies = [mk.copy(o, "x_" + o.name) for o in parts]
    o = mk.join(copies, "Character")
    me = o.data
    me.uv_layers.remove(me.uv_layers["src"])
    if "quilt" in me.attributes:
        me.attributes.remove(me.attributes["quilt"])
    w = mk.weights(o, src.names)
    mk.set_weights(o, src.names, w)
    mat = bpy.data.materials.new(out.stem)
    mat.use_nodes = True
    mat.use_backface_culling = False
    tree = mat.node_tree
    bsdf = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Metallic"].default_value = 0
    bsdf.inputs["Roughness"].default_value = 1
    for slot, path in material_images.items():
        tex = tree.nodes.new("ShaderNodeTexImage")
        tex.image = bk.image(path, "sRGB" if slot == "albedo" else "Non-Color")
        if slot == "albedo":
            tree.links.new(tex.outputs[0], bsdf.inputs["Base Color"])
        elif slot == "normal":
            node = tree.nodes.new("ShaderNodeNormalMap")
            tree.links.new(tex.outputs[0], node.inputs["Color"])
            tree.links.new(node.outputs[0], bsdf.inputs["Normal"])
        else:
            sep = tree.nodes.new("ShaderNodeSeparateColor")
            tree.links.new(tex.outputs[0], sep.inputs[0])
            tree.links.new(sep.outputs[1], bsdf.inputs["Roughness"])
            tree.links.new(sep.outputs[2], bsdf.inputs["Metallic"])
    me.materials.clear()
    me.materials.append(mat)
    for p in me.polygons:
        p.material_index = 0
    arm = src.lock
    arm.name = arm.data.name = "Armature"
    o.parent = arm
    o.modifiers.new("Armature", "ARMATURE").object = arm
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    arm.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(out), export_format="GLTF_SEPARATE", use_selection=True, export_animations=False,
        export_yup=True, export_image_format="AUTO", export_keep_originals=True)
    count = len(mk.triangles(o))
    bpy.data.objects.remove(o)
    return count


def build(name, make, src, poses, out, variants):
    parts = unhide(make(src))
    source = {o.name: len(mk.triangles(o)) for o in parts}
    covered = hide_covered(parts, src, poses)
    parts = [o for o in parts if len(o.data.polygons)]
    for o in parts:
        looks.quilt_coordinates(o)
        mk.shade(o, looks.sharp_angle(o.name))
    bk.pack(parts, {o.name: looks.importance(o.name) for o in parts})
    maps = looks.bake(parts, src, BAKE_SIZE, rich="rich" in variants)
    report = {"source_triangles": source, "after_hiding_covered": covered, "variants": {}}
    folder = out / name
    folder.mkdir(parents=True, exist_ok=True)
    if "rich" in variants:
        images = {}
        for slot, px in maps.items():
            images[slot] = folder / f"{name}_rich_{slot}.jpg"
            bk.save(px, images[slot], quality=90)
        report["variants"]["rich"] = {"triangles": export(parts, src, folder / f"{name}_rich.gltf", images), "px": BAKE_SIZE}
    kept = reduce_to(parts, TRIANGLE_LIMIT, looks.REDUCE)
    path = folder / f"{name}_albedo.png"
    bk.save(bk.halve(maps["albedo"], 1), path)
    report["variants"]["current"] = {
        "triangles": export(parts, src, folder / f"{name}.gltf", {"albedo": path}), "px": BAKE_SIZE // 2, "parts": kept}
    report["stretch_p99"] = measure.stretch(parts, src.names, poses, measure.SOFT)
    report["stretch_p99_worst_clip_by_part"] = measure.stretch_by_part(parts, src.names, poses)
    report["rigid_stretch_min_max"] = measure.rigid_range(parts, src.names, poses)
    report["skin_through_clothing"] = measure.skin_through(parts, src.names, poses)
    if "retro" in variants:
        reduce_to(parts, RETRO_TRIANGLES, {})
        path = folder / f"{name}_retro_albedo.png"
        bk.save(bk.halve(maps["albedo"], 3), path)
        report["variants"]["retro"] = {
            "triangles": export(parts, src, folder / f"{name}_retro.gltf", {"albedo": path}), "px": BAKE_SIZE // 8}
    for o in parts:
        bpy.data.objects.remove(o)
    return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--packs", type=Path, required=True)
    ap.add_argument("--poses", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--only")
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    src = Sources(args.packs.resolve())
    for o in src.meshes.values():
        o.hide_render = True  # the untouched originals must not shade the baked occlusion
    poses = mk.load_poses(args.poses, BONE_MAP, src.names)
    report_path = args.out.resolve() / "build_report.json"
    report = json.loads(report_path.read_text()) if report_path.exists() else {}
    report["joint_gaps"] = src.gaps
    artist = [src.meshes[n] for n in ("Male_Ranger_Arms", "Male_Ranger_Body", "Male_Ranger_Legs")]
    names = [o.name for o in artist]
    names.append("Male_Ranger_Head_Hood")
    hood = [*artist, src.meshes["Male_Ranger_Head_Hood"]]
    report["ranger_artist_worst_clip_by_part"] = {
        o.name: max(measure.stretch([o], src.names, poses, names).values()) for o in hood}
    report["ranger_artist_stretch_p99"] = measure.stretch(artist, src.names, poses, names)
    for name, make, variants in (
        ("character1", character1, ("rich", "current", "retro")),
        ("character2", character2, ("current",)),
    ):
        if args.only in (None, name):
            report[name] = build(name, make, src, poses, args.out.resolve(), variants)
            print("BUILT", name, json.dumps(report[name]))
    report_path.write_text(json.dumps(report, indent=1) + "\n")


main()
