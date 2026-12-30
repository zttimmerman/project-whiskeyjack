"""Shared body: build one character from the CC0 parts its brief lists, onto the shared skeleton. scripts/pipeline.py runs
this as the clean stage of a brief with `source: shared_body`.

    blender -b --factory-startup -P scripts/shared_body/build.py -- --params <json> --poses <json> --output <glb> --report <json>

Order: check every part's joints against the shared skeleton (0.1 cm), refit the free body onto it, give the head and body
the brief's `face` and `build` (faces.py), seat the sleeves and the collar, drop faces no pose can show, pack and paint one atlas, reduce the parts to the triangle budget, export,
measure. Nothing is random and nothing is done by hand.
"""
import argparse
import importlib
import json
import sys
import traceback
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent)]
import bakekit as bk  # noqa: E402
import aging  # noqa: E402
import belt_goods  # noqa: E402
import blender_cleanup  # noqa: E402
import catalog  # noqa: E402
import cloak  # noqa: E402
import cloth  # noqa: E402
import clothes  # noqa: E402
import faces  # noqa: E402
import hair  # noqa: E402
import measure  # noqa: E402
import meshkit as mk  # noqa: E402
import own_hair  # noqa: E402
import paint  # noqa: E402
import proportions  # noqa: E402
import skin  # noqa: E402

FILL = 0.985  # aim a little under the budget: the reducer overshoots by a few triangles
SUPERSAMPLE = 2  # the atlas is baked at this multiple of its size
VISIBILITY_FRAMES = {"idle": [0], "idle_guard": [0], "run": [2, 8], "attack_heavy": [4, 7], "attack_light": [5], "dodge_roll": [6], "death": [11],
                     "walk": [0, 2, 4, 6, 8, 10]}
# The sleeve goes under the vest up to the armhole and is his own past it (metres from the middle)
SLEEVE_FULL, SLEEVE_NONE = 0.195, 0.25
LONG_SLEEVE_FULL, LONG_SLEEVE_NONE = 0.29, 0.33  # the loose tunic has short sleeves, over these to the elbow
COLLAR_CUT = ((0, 0.03, 1.625), (0, -0.35, 1))
COLLAR_FROM_HEAD = 0.9  # the hood turned with the head; cut down to a collar it rests on the shoulders and neck
NECK_FULL, NECK_NONE = 1.60, 1.65  # heights: below, the neck keeps inside the collar and moves with it
BUCKLE_SIZE = 200  # the loose tunic's buckle and buttons have fewer triangles than this, its belt far more
TAB_TOP = ((0.19, 0.25, 0.33), (1.474, 1.484, 1.490))  # its sleeve tabs stand off the cuff: pressed to this height along x
FEMALE_DROP = 0.05  # her head and neck sit this much lower than his
BARE_CHEST, BARE_LOW = 0.125, 1.38  # an open neck: skin this far round the neck's axis, down to this height
LASHES_WIDE = 0.055  # her lashes end here, not in a wing
BUN_SIZE = 0.105  # metres from the middle: her pinned-up hair without the two buns at its sides
SKULL = {"female": (0.0, 0.01, 1.66), "male": (0.0, 0.01, 1.70)}  # the skull's middle, which hair is pulled in towards to fit under a hood
HOODS = ("f_hood", "ranger_hood")


class Sources:
    def __init__(self, params):
        self.params = params
        self.lock, marks = mk.import_gltf(ROOT / params["skeleton"])
        for o in marks.values():
            bpy.data.objects.remove(o)
        self.names = [b.name for b in self.lock.data.bones]
        self.files, self.gaps = {}, {}

    def path(self, pack, inside):
        path = ROOT / catalog.PACKS[pack] / inside
        if not path.exists():
            raise SystemExit(f"{path} is missing: download the pack again (assets/sources.json has its page and hash)")
        return path

    def texture(self, part):
        return self.path(*catalog.TEXTURES[catalog.PARTS[part]["texture"]])

    def file(self, key):
        if key not in self.files:
            pack, model, refit, body = catalog.FILES[key]
            arm, meshes = mk.import_gltf(self.path(pack, model), clean=body != "male")
            gap, bone = mk.joint_gap_cm(arm, self.lock)
            self.gaps[key] = {"max_joint_gap_cm": gap, "bone": bone, "refit": refit}
            if gap > mk.JOINT_TOLERANCE_CM and not refit:
                raise SystemExit(f"{model}: {bone} is {gap} cm from the shared skeleton")
            for o in meshes.values():
                if refit:
                    mk.refit(o, arm, self.lock)
                o.hide_render = True  # the untouched originals must not reach the bake
            bpy.data.objects.remove(arm)
            self.files[key] = meshes
        return self.files[key]

    def artist(self, part):
        """The part's untouched meshes, with the artist's weights."""
        spec = catalog.PARTS[catalog.PARTS[part].get("instead_of", part)]
        return [self.file(spec["file"])[n] for n in spec["meshes"]]

    def take(self, part):
        spec = catalog.PARTS[part]
        copies = [mk.copy(o, f"{part}_{i}") for i, o in enumerate(self.artist(part))]
        o = mk.join(copies, part) if len(copies) > 1 else copies[0]
        o.name = part
        if spec.get("mirrored"):  # bound to the head alone, so its weights stay
            mk.mirror(o)
        if "material" in spec:
            index = next(i for i, s in enumerate(o.material_slots) if s.material.name.startswith(spec["material"]))
            mk.keep_faces(o, [p.material_index == index for p in o.data.polygons])
        o.hide_render = False
        return o


def head_on_neck(o, drop=0.0, radius=0.085, low=1.5):
    """The free head on its neck. Below the jaw only a neck-sized column stays, so his shoulders can't poke out."""
    mk.cut(o, [((0, 0, low - drop), (0, 0, -1)), ((0.13, 0, 0), (1, 0, 0)), ((-0.13, 0, 0), (-1, 0, 0))])
    v = mk.positions(o)
    mk.keep_faces(o, [
        all(v[i][2] > 1.55 - drop or (v[i][0] ** 2 + (v[i][1] - 0.03) ** 2) ** 0.5 < radius for i in p.vertices)
        for p in o.data.polygons
    ])


def plain_tunic(o):
    """The loose tunic without its buckle and buttons, its raised sleeve tabs lying flat on the cuff."""
    mk.drop_small_pieces(o, BUCKLE_SIZE)
    v = mk.positions(o)
    x = np.abs(v[:, 0])
    v[:, 2] = np.where(x > TAB_TOP[0][0], np.minimum(v[:, 2], np.interp(x, *TAB_TOP)), v[:, 2])
    mk.set_positions(o, v)


def trim_lashes(o):
    v = mk.positions(o)
    mk.keep_faces(o, [not all(v[i][2] < aging.LASHES_BELOW and abs(v[i][0]) > LASHES_WIDE for i in p.vertices) for p in o.data.polygons])


def seat_sleeves(parts, names):
    if "ranger_sleeves" in parts and "ranger_vest" in parts:
        mk.tuck(parts["ranger_sleeves"], parts["ranger_vest"], names, lambda p: abs(p[0]), SLEEVE_FULL, SLEEVE_NONE)
    if "f_sleeves" in parts and "f_loose_tunic" in parts:
        mk.tuck(parts["f_sleeves"], parts["f_loose_tunic"], names, lambda p: abs(p[0]), LONG_SLEEVE_FULL, LONG_SLEEVE_NONE)


def seat_neck(parts, names):
    """Inside the vest's standing collar and the hood's, so no skin comes through at the back when he bends."""
    for garment in ("ranger_vest", "ranger_collar", "peasant_tunic"):
        if "head" in parts and garment in parts:
            mk.tuck_neck(parts["head"], parts[garment], names, NECK_FULL, NECK_NONE)
    if "f_head" in parts and "f_loose_tunic" in parts:
        mk.tuck_neck(parts["f_head"], parts["f_loose_tunic"], names, NECK_FULL - FEMALE_DROP, NECK_NONE - FEMALE_DROP)


def seat_hair(parts, body):
    """Hair under a raised hood keeps inside it."""
    for hood in (h for h in HOODS if h in parts):
        for name in (n for n in parts if "hair_" in n or n in catalog.GROWN):
            mk.pull_inside(parts[name], parts[hood], SKULL[body])


def shape_person(parts, face, build, body):
    """The brief's face and build. Each part keeps how far the face moved it, because skin is painted by position."""
    for name, o in parts.items():
        kind, v = catalog.PARTS[name]["kind"], mk.positions(o)
        if kind in ("skin", "hair", "eyes"):
            if face.get("grounded") and "brows" in name and not face.get("painted_hair"):
                v = faces.thin_brows(v, body)
            ages = name in catalog.HEADS or "brows" in name or name == "beard"
            out, shift = faces.apply(v, face, body, ages)
            if build and kind == "skin":
                out = out + faces.build(v, build, body)
                shift = shift + faces.build(v, build, body)
            if out is not v:
                mk.set_positions(o, out)
            if faces.shapes(face) or build:
                o.data.attributes.new("shift", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", shift.astype(np.float32).ravel())
        elif build:
            mk.set_positions(o, v + faces.build(v, build, body))


def made(name):
    return "made" in catalog.PARTS[name]


def assemble(src, wanted, poses):
    """({name: object}, {generated part: its own measurements})"""
    face, body = src.params.get("face") or {}, catalog.body_of(src.params["skeleton"])
    parts = {p["part"]: src.take(p["part"]) for p in wanted if not made(p["part"])}
    # A bare neck shows down to the top of the chest in an open collar; a hood or raised collar covers all of that
    bare = {} if any(n in parts for n in (*HOODS, "ranger_collar", "ranger_vest")) else {"radius": BARE_CHEST, "low": BARE_LOW}
    if "head" in parts:
        head_on_neck(parts["head"], **bare)
    if "f_head" in parts:
        head_on_neck(parts["f_head"], FEMALE_DROP, **bare)
    if "f_loose_tunic" in parts:
        plain_tunic(parts["f_loose_tunic"])
    if "peasant_tunic" in parts:
        mk.drop_small_pieces(parts["peasant_tunic"], BUCKLE_SIZE)
    if "f_brows" in parts and not aging.lashes(face):
        mk.cut(parts["f_brows"], [((0, 0, aging.LASHES_BELOW), (0, 0, -1))])
    if "f_brows" in parts and aging.lashes(face):
        trim_lashes(parts["f_brows"])
    if face.get("painted_hair"):  # brows are paint; only heavy lashes stay a mesh
        if "brows" in parts:  # out of the scene too, or it shades the skin under it
            bpy.data.objects.remove(parts.pop("brows"))
        if "f_brows" in parts:
            mk.cut(parts["f_brows"], [((0, 0, aging.LASHES_BELOW), (0, 0, 1))])
            if not len(parts["f_brows"].data.polygons):
                bpy.data.objects.remove(parts.pop("f_brows"))
    if "f_hair_up" in parts:
        mk.drop_pieces_past(parts["f_hair_up"], BUN_SIZE)
    shape_person(parts, face, src.params.get("build", 0), body)
    if "ranger_collar" in parts:
        mk.cut(parts["ranger_collar"], [COLLAR_CUT])
        mk.move_weight(parts["ranger_collar"], src.names, "Head", "neck_01", COLLAR_FROM_HEAD / 2)
        mk.move_weight(parts["ranger_collar"], src.names, "Head", "spine_03", COLLAR_FROM_HEAD / (2 - COLLAR_FROM_HEAD))
    seat_sleeves(parts, src.names)
    seat_neck(parts, src.names)
    seat_hair(parts, body)
    measured = {}
    for name in (p["part"] for p in wanted if made(p["part"])):  # generated clothes are fitted over the finished person
        garment = importlib.import_module(catalog.PARTS[name]["made"])
        spec = next(p for p in wanted if p["part"] == name)
        grown = name in catalog.GROWN
        sheet = garment.dress(parts, src.names, poses, body, spec, *([] if grown else [src.params.get("build", 0)]))
        parts[name], measured[name] = sheet.build(name, src.names), sheet.measured
        if grown:
            seat_hair(parts, body)
    return parts, measured


def hide_covered(parts, names, poses):
    """Drop faces nothing can see, in the rest pose or the sampled clip poses."""
    v, tris, w, owner, start = [], [], [], [], 0
    for i, o in enumerate(parts):
        v.append(mk.positions(o))
        t = mk.triangles(o)
        tris.append(t + start)
        owner.append(np.full(len(t), i))
        w.append(mk.weights(o, names))
        start += len(v[-1])
    frames = [poses[c][f] for c, fs in VISIBILITY_FRAMES.items() if c in poses for f in fs]
    owner = np.concatenate(owner)
    v, tris, w = np.vstack(v), np.vstack(tris), np.vstack(w)
    grown = np.isin(owner, [i for i, o in enumerate(parts) if o.name in catalog.GROWN])
    seen = mk.visible_faces(v, tris, w, frames)
    if grown.any():  # hair of our own hides nothing but itself: its locks have gaps
        seen[~grown] = mk.visible_faces(v, tris[~grown], w, frames)
    counts = {}
    for i, o in enumerate(parts):
        keep = seen[owner == i]
        counts[o.name] = [len(keep), int(keep.sum())]
        mk.keep_faces(o, keep)
    return counts


def count(parts):
    return sum(len(mk.triangles(o)) for o in parts)


def reduce_to(parts, recipe, budget):
    """Collapse-reduce by part: `keep` sets what each part may lose first, only as far as the budget asks; then all scale.
    Generated clothes keep every triangle: they're made at their final size, and a collapsed fold is a dent."""
    ready = [o for o in parts if made(o.name)]
    parts, target = [o for o in parts if not made(o.name)], FILL * budget - count(ready)
    total = count(parts)
    if total > target:
        spare = sum(len(mk.triangles(o)) * (1 - recipe[o.name].get("keep", 1.0)) for o in parts)
        ease = min((total - target) / max(spare, 1), 1.0)
        for o in parts:
            mk.decimate(o, 1 - (1 - recipe[o.name].get("keep", 1.0)) * ease)
    total = count(parts)
    if total > target:
        for o in parts:
            mk.decimate(o, target / total)
    return {o.name: len(mk.triangles(o)) for o in parts + ready}


def density(o, spec):
    """How fine its texture is against the other parts'."""
    if "flow" in o.data.attributes:
        return hair.TEXELS
    return own_hair.TEXELS if spec.get("way") == "broad2" else catalog.PARTS[o.name].get("importance", 1.0)


def firm_planes(parts, body, amount):
    """Shade a grounded face crisper than its mesh (faces.firmer)."""
    o = next((parts[n] for n in catalog.HEADS if n in parts), None)
    if not o:
        return
    normals = np.zeros(len(o.data.vertices) * 3)
    o.data.vertices.foreach_get("normal", normals)
    firm = faces.firmer(mk.positions(o), normals.reshape(-1, 3), body, amount)
    layer = o.data.attributes.new(cloth.NORMAL, "FLOAT_VECTOR", "POINT")
    layer.data.foreach_set("vector", firm.astype(np.float32).ravel())


def export(parts, src, out, albedo):
    """Join, bind to the shared skeleton, one albedo-only material, one GLB."""
    o = mk.join([mk.copy(p, "x_" + p.name) for p in parts], "Character")
    me = o.data
    me.uv_layers.remove(me.uv_layers["src"])
    for name in [n for n in ("quilt", "shift", "flow") if n in me.attributes]:
        me.attributes.remove(me.attributes[name])
    mk.set_weights(o, src.names, mk.weights(o, src.names))
    if cloth.NORMAL in me.attributes:  # only generated clothes have it; a zero leaves the others' own normals
        point = np.empty(len(me.vertices) * 3)
        me.attributes[cloth.NORMAL].data.foreach_get("vector", point)
        me.attributes.remove(me.attributes[cloth.NORMAL])
        corner = np.empty(len(me.loops), dtype=np.int64)
        me.loops.foreach_get("vertex_index", corner)
        me.normals_split_custom_set(point.reshape(-1, 3)[corner])
    mat = bpy.data.materials.new("shared_body")
    mat.use_nodes = True
    mat.use_backface_culling = False
    tree = mat.node_tree
    bsdf = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Metallic"].default_value = 0
    bsdf.inputs["Roughness"].default_value = 1
    tex = tree.nodes.new("ShaderNodeTexImage")
    tex.image = bk.image(albedo, "sRGB")
    tree.links.new(tex.outputs[0], bsdf.inputs["Base Color"])
    me.materials.clear()
    me.materials.append(mat)
    me.polygons.foreach_set("material_index", [0] * len(me.polygons))
    src.lock.name = src.lock.data.name = "Armature"
    o.parent = src.lock
    o.modifiers.new("Armature", "ARMATURE").object = src.lock
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    src.lock.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(out), export_format="GLB", use_selection=True, export_animations=False, export_yup=True)
    return o


def run(args, report):
    params = json.loads(args.params.read_text())
    body = catalog.body_of(params["skeleton"])
    if params.get("grounded", True):  # the people approved before it keep their look
        params["face"] = {**(params.get("face") or {}), "grounded": True}
    if params.get("painted_hair", True):
        params["face"] = {**(params.get("face") or {}), "painted_hair": True}
    report["proportions"] = {k: round(float(x), 3) for k, x in proportions.measure(params.get("face") or {}, body).items()}
    report["errors"] += proportions.errors(params.get("face") or {}, body)
    if report["errors"]:
        return
    recipe = {p["part"]: p for p in params["parts"]}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    src = Sources(params)
    poses = mk.load_poses(args.poses, ROOT / params["bone_map"], src.names)
    parts, measured = assemble(src, params["parts"], poses)
    parts = list(parts.values())
    if (params.get("face") or {}).get("painted_hair"):
        head = next(o for o in parts if o.name in catalog.HEADS)
        for o in (o for o in parts if "grows" in catalog.PARTS[o.name]):
            hair.prepare(o, catalog.PARTS[o.name]["grows"], body, head)
    if measured:
        report["garments"] = measured
        report["errors"] += clothes.fit_errors(measured, params["parts"])
        report["errors"] += cloak.through_errors(measured) + belt_goods.buried_errors(measured)
    report["source_triangles"] = {o.name: len(mk.triangles(o)) for o in parts}
    report["after_hiding_covered"] = hide_covered(parts, src.names, poses)
    parts = [o for o in parts if len(o.data.polygons)]
    for o in parts:
        if not made(o.name) and "quilt" not in o.data.attributes:  # those carry their own
            paint.quilt_coordinates(o)
        mk.shade(o, paint.sharp_angle(o.name))
    size = params["texture_size"]
    bk.pack(parts, {o.name: density(o, recipe[o.name]) for o in parts})
    px = paint.bake(parts, recipe, src.texture, size * SUPERSAMPLE, params.get("face"), body,
                    any("shift" in o.data.attributes for o in parts), params.get("build", 0))
    albedo = args.report.parent / "albedo.png"
    bk.save(bk.halve(px, SUPERSAMPLE // 2), albedo)
    report["parts"] = reduce_to(parts, recipe, params["triangle_budget"])
    by_name = {o.name: o for o in parts}  # reducing moves the surfaces a little, so seat them again
    seat_sleeves(by_name, src.names)
    seat_neck(by_name, src.names)
    seat_hair(by_name, body)
    if (params.get("face") or {}).get("grounded"):
        firm_planes(by_name, body, skin.between(*skin.FIRMER, params["face"]))
    shown = export(parts, src, args.output, albedo)
    v = mk.positions(shown)
    report["triangle_count"] = len(mk.triangles(shown))
    report["textures"] = [{"name": "albedo", "size_after": [size, size]}]
    report["transform"] = {"true_dims_m": [round(float(d), 3) for d in v.max(axis=0) - v.min(axis=0)]}
    report["mesh_health"] = blender_cleanup.mesh_health([shown])
    bpy.data.objects.remove(shown)
    report["joint_gaps"] = src.gaps
    soft = measure.soft(parts)
    artist = {o.name: o for p in soft if catalog.PARTS[p.name].get("shape") != "collar" for o in src.artist(p.name)}
    report["stretch_p99"] = measure.stretch(soft, src.names, poses)
    report["stretch_p99_artist"] = measure.stretch(list(artist.values()), src.names, poses)
    report["stretch_p99_worst_clip_by_part"] = {o.name: max(measure.stretch([o], src.names, poses).values()) for o in soft}
    report["rigid_stretch_min_max"] = measure.rigid_range(parts, src.names, poses)
    for name in (n for n in catalog.ROBES if n in by_name):
        report["garments"][name]["bare_neck_cm"] = measure.bare_neck(parts, src.names, poses)
    report["coming_through"] = measure.coming_through(parts, src.names, poses)
    if report["triangle_count"] > params["triangle_budget"]:
        report["errors"].append(f"{report['triangle_count']} triangles, over the budget of {params['triangle_budget']}")


def main():
    ap = argparse.ArgumentParser()
    for name in ("params", "poses", "output", "report"):
        ap.add_argument(f"--{name}", type=Path, required=True)
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    args.output, args.report = args.output.resolve(), args.report.resolve()
    report = {"errors": [], "warnings": []}
    try:
        run(args, report)
    except (Exception, SystemExit) as e:
        traceback.print_exc()
        report["errors"].append(str(e) or repr(e))
    report["status"] = "fail" if report["errors"] else "pass"
    args.report.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
