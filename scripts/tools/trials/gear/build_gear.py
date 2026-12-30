"""Swappable gear trial: build the body and every piece of gear, each to its own GLB on the shared skeleton.
gear.py runs it, then check.py:

    blender -b --factory-startup -P scripts/tools/trials/gear/build_gear.py -- --poses <json> --out <dir>

It uses the shared body's own steps (scripts/shared_body/) and changes none of them. What's new is that nothing is fitted
to the other clothes it happens to be worn with, only to the body and to four shared lines:

- the neck: a collar goes round the hero's neck, and never moves it
- the belt line: a chest piece lies inside the belt, and moves with it there
- the waistband: his own waist is inside the trousers' top
- the elbow: his upper arms end as the sleeves' own shape, so sleeve, cuff and bare arm agree
"""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(HERE), str(ROOT / "scripts" / "shared_body"), str(ROOT / "scripts")]
import bakekit as bk  # noqa: E402
import build  # noqa: E402
import catalog  # noqa: E402
import cloth  # noqa: E402
import hair  # noqa: E402
import meshkit as mk  # noqa: E402
import paint  # noqa: E402
import pieces as P  # noqa: E402
import skin  # noqa: E402

# Two parts the shipped catalogue doesn't have: his body below the neck, and the tunic's belt on its own
catalog.PARTS["bare_body"] = {**catalog.PARTS["head"], "importance": 0.55}
catalog.PARTS["belt"] = {**catalog.PARTS["peasant_tunic"], "kind": "hard", "importance": 1.0}
BODY = [  # line_soldier's own head, hair and hands
    dict(part="head", keep=0.85, stubble=True), dict(part="bare_body", keep=0.35), dict(part="bare_arms", keep=0.6),
    dict(part="hair_parted", keep=0.8, dye="dark_hair"), dict(part="brows", keep=0.3, dye="dark_hair"), dict(part="eyes", keep=0.5)]
BODY_TRIANGLES, BODY_TEXTURE = 8200, 1024
FACE = {"age": 0.08, "grounded": True, "painted_hair": True}

BELT_PIECES = (1408, 112)  # triangles of the tunic's belt and its buckle in the pack
# The skin an open collar shows: this far round the neck's middle, and down to a line that's low in front and high behind
NECK_RADIUS, NECK_AXIS, NECK_LINE = 0.125, (0.0, 0.03), ((-0.09, 0.06), (1.455, 1.53))
CHIN, JAW = 1.565, 1.605  # above the first it's his head; a collar stands off the neck up to the second
ARM_BLEND = (0.30, 0.44)  # his upper arm takes the sleeves' shape from here to here (metres from the middle)
ARM_END = 0.455
NECKLINE = (1.35, 1.46)  # a chest piece moves with his neck and stays off it above the second height, near the neck only:
NECK_NEAR = (0.08, 0.18)  # wholly this close to the neck's middle, not at all this far (metres)
NECK_OFF = 0.007  # how far off the skin it stays
WAISTBAND = (1.06, 1.20)  # his waist is inside the trousers' top below the first, his own past the second
SHIN, WRIST, SHOULDER = 0.47, 0.79, 0.19
FINGERS = 0.0015  # metres off the pack's own bare fingers, after reducing
BELT_THICK, BELT_EDGE, BELT_FADE = 0.008, 0.008, 0.05  # a chest piece keeps this far under the belt's face (its edges are round), and moves as it likes again this far past it
BELT_FLARE = 1.2  # and it may widen by this much for each metre above or below the belt
# The body, this much thinner, stands in for whatever is worn when a piece's hidden faces are dropped. His shoulders are wider
# than the clothes, and his hands and feet too thin to make thinner, so there's none of it there: it hid parts that show
CORE, CORE_SHOULDER, CORE_HAND, CORE_FOOT = 0.03, (0.13, 0.30), 0.72, 0.12  # metres from the middle, and up from the floor
paint.SKIRT_TOP = 1.13  # the gambeson's own waist is cloth down from here: its leather band looked like a second belt


def only(o, keep):
    mk.keep_faces(o, keep)
    return o


def centres(o):
    return mk.positions(o)[mk.triangles(o)].mean(axis=1)


# ---------- the body ----------


def nude(src):
    """{part: object}: his head with the neck, the rest of his body, and the arms from the elbow (the sleeves' own shape)."""
    whole = src.take("head")
    whole.name = "whole"
    sleeves, trousers = src.take("ranger_sleeves"), src.take("ranger_trousers")
    elbows(whole, sleeves)
    mk.tuck(whole, trousers, src.names, lambda p: p[2] if p[2] > 0.95 and abs(p[0]) < 0.25 else 9, *WAISTBAND)
    v = centres(whole)
    top = (v[:, 2] > CHIN) | ((v[:, 2] > np.interp(v[:, 1], *NECK_LINE)) & (np.hypot(v[:, 0], v[:, 1] - NECK_AXIS[1]) < NECK_RADIUS))
    # before the cut, so that a neckline finds skin on both sides of it
    neck = only(mk.copy(whole, "neck"), v[:, 2] < JAW)
    skin_at = (mk.nearest_weights(neck, src.names), mk.tree(neck))
    parts = {"head": only(mk.copy(whole, "head"), top), "bare_body": only(mk.copy(whole, "bare_body"), ~top & (np.abs(v[:, 0]) < ARM_END))}
    for o in (whole, sleeves, trousers, neck):
        bpy.data.objects.remove(o)
    for name in ("bare_arms", "hair_parted", "eyes"):
        parts[name] = src.take(name)
    parts["bare_arms"] = only(parts["bare_arms"], np.abs(centres(parts["bare_arms"])[:, 0]) > ARM_END - 0.02)
    return parts, skin_at


def elbows(o, sleeves):
    v, bvh = mk.positions(o), mk.tree(sleeves)
    for i, p in enumerate(v):
        share = float(cloth.smooth(abs(p[0]), *ARM_BLEND)) if p[2] > 1.2 else 0
        if share:
            v[i] = p + (np.array(bvh.find_nearest(Vector(p))[0]) - p) * share
    mk.set_positions(o, v)


def off_neck(o, skin_at, names):
    """Lay a neckline round his neck, which stays as it is: the cloth near it moves as the skin under it does."""
    v, w, (nearest, neck) = mk.positions(o), mk.weights(o, names), skin_at
    for i, p in enumerate(v):
        away = np.hypot(p[0], p[1] - NECK_AXIS[1])
        share = float(cloth.smooth(p[2], *NECKLINE) * (1 - cloth.smooth(away, *NECK_NEAR)))
        if share <= 0:
            continue
        _, _, distance, theirs = nearest(p)
        if distance > 0.04:
            continue
        w[i] = w[i] * (1 - share) + theirs * share
        out = np.array([p[0], p[1] - NECK_AXIS[1], 0]) / max(away, 1e-6)  # level: under the jaw, the skin's own normal points down
        reach = neck.ray_cast(Vector((*NECK_AXIS, min(p[2], JAW - 0.004))), Vector(out), 0.2)[3]
        if reach is not None and away < reach + NECK_OFF:
            v[i] = p + out * (reach + NECK_OFF - away) * share
    mk.set_positions(o, v)
    mk.set_weights(o, names, w)


def region_of(name, at, fingers):
    """Which region each face of a body part belongs to, by its middle."""
    x, z = np.abs(at[:, 0]), at[:, 2]
    if name in ("hair_parted",):
        return np.full(len(at), "hair")
    if name in ("eyes",):
        return np.full(len(at), "head")
    if name == "head":
        return np.where(z > CHIN, "head", "neck")
    if name == "bare_arms":  # the fingers a fingerless glove leaves bare; the rest of the hand is the glove's own shape
        bare = [fingers.find_nearest(Vector(p))[3] < FINGERS for p in at]
        return np.where(bare, "fingers", np.where(x > WRIST, "hands", "forearms"))
    return np.select([(x > SHOULDER) & (z > 1.25), z > 1.0, z > SHIN], ["upper_arms", "torso", "legs"], "feet")


# ---------- the belt ----------


def split_belt(o, belt):
    """The belt and its buckle from the tunic they're modelled into, or the tunic without them."""
    piece = mk.pieces(o)
    size = {k: piece.count(k) for k in set(piece)}
    only(o, [(size[k] in BELT_PIECES) == belt for k in piece])


class BeltLine:
    """The one belt line every chest piece is fitted to: just under the belt's face, all round."""

    def __init__(self, belt, names):
        self.v, self.w = mk.positions(belt), mk.weights(belt, names)
        piece = np.array(mk.pieces(belt))
        ring = [k for k in set(piece) if (piece == k).sum() == BELT_PIECES[0]][0]
        used = np.unique(mk.triangles(belt)[piece == ring])
        self.v, self.w = self.v[used], self.w[used]
        self.middle = (self.v[:, :2].min(axis=0) + self.v[:, :2].max(axis=0)) / 2
        self.turn = np.arctan2(self.v[:, 0] - self.middle[0], -(self.v[:, 1] - self.middle[1]))
        self.reach = np.linalg.norm(self.v[:, :2] - self.middle, axis=1)

    def at(self, p):
        """(how far out a chest piece may reach, the belt's lowest and highest point, its weights) in the direction of `p`."""
        turn = np.arctan2(p[0] - self.middle[0], -(p[1] - self.middle[1]))
        near = np.abs((self.turn - turn + np.pi) % (2 * np.pi) - np.pi)
        band = near < 0.12
        close = np.exp(-(near / 0.08) ** 2)
        return self.reach[band].max() - BELT_THICK, self.v[band, 2].min() + BELT_EDGE, self.v[band, 2].max() - BELT_EDGE, close @ self.w / close.sum()

    def seat(self, o, names):
        """Lay a chest piece inside it. Returns how far it moved, at most (cm)."""
        v, w, most = mk.positions(o), mk.weights(o, names), 0.0
        for i, p in enumerate(v):
            if not 0.95 < p[2] < 1.3:
                continue
            most_out, low, high, theirs = self.at(p)
            past = max(low - p[2], p[2] - high, 0)
            share = 1 - float(cloth.smooth(past, 0.004, BELT_FADE))
            out = p[:2] - self.middle
            r = np.linalg.norm(out)
            if share <= 0:
                continue
            w[i] = w[i] * (1 - share) + theirs * share
            limit = most_out + past * BELT_FLARE
            if r > limit:
                most = max(most, r - limit)
                v[i][:2] = self.middle + out / r * limit
        mk.set_positions(o, v)
        mk.set_weights(o, names, w)
        return round(100 * most, 2)


# ---------- the gear ----------


def gear(src, name):
    """{part: object} of one piece, fitted to the shared lines. Nothing here looks at another piece."""
    parts = {}
    for spec in P.PIECES[name]["parts"]:
        part = spec["part"]
        if part == "belt":
            o = src.take("peasant_tunic")
            split_belt(o, True)
            o.name = "belt"
        else:
            o = src.take(part)
        parts[part] = o
    if "peasant_tunic" in parts:
        split_belt(parts["peasant_tunic"], False)
        mk.drop_small_pieces(parts["peasant_tunic"], build.BUCKLE_SIZE)
    if "ranger_collar" in parts:
        collar = parts["ranger_collar"]
        mk.cut(collar, [build.COLLAR_CUT])
        mk.move_weight(collar, src.names, "Head", "neck_01", build.COLLAR_FROM_HEAD / 2)
        mk.move_weight(collar, src.names, "Head", "spine_03", build.COLLAR_FROM_HEAD / (2 - build.COLLAR_FROM_HEAD))
    return parts


def seat(src, name, parts, line, skin_at):
    """Again after reducing, which moves the surfaces a little. Returns how far the belt line moved each (cm)."""
    moved = {}
    if P.PIECES[name]["slot"] == "chest":
        for part in ("ranger_vest", "peasant_tunic"):
            if part in parts:
                moved[part] = line.seat(parts[part], src.names)
                off_neck(parts[part], skin_at, src.names)
    build.seat_sleeves(parts, src.names)
    return moved


# ---------- hidden faces, texture, export ----------


def thin(parts, names):
    """His body drawn in by CORE: (vertices, triangles, weights). What's never seen past it is never seen past his clothes."""
    v, t, w, start = [], [], [], 0
    for n in ("head", "bare_body", "bare_arms"):
        o = mk.copy(parts[n], "core")
        at = centres(o)
        x = np.abs(at[:, 0])
        mk.keep_faces(o, ((x < CORE_SHOULDER[0]) | (x > CORE_SHOULDER[1])) & (x < CORE_HAND) & (at[:, 2] > CORE_FOOT))
        normals = np.zeros(len(o.data.vertices) * 3)
        o.data.vertices.foreach_get("normal", normals)
        v.append(mk.positions(o) - normals.reshape(-1, 3) * CORE)
        t.append(mk.triangles(o) + start)
        w.append(mk.weights(o, names))
        start += len(v[-1])
        bpy.data.objects.remove(o)
    return np.vstack(v), np.vstack(t), np.vstack(w)


def drop_hidden(parts, core, names, frames):
    """Drop the faces no outfit can show: hidden by the piece itself or by the body inside it."""
    v, t, w = [core[0]], [core[1]], [core[2]]
    start, owner = len(core[0]), [np.full(len(core[1]), -1)]
    for i, o in enumerate(parts):
        v.append(mk.positions(o))
        t.append(mk.triangles(o) + start)
        w.append(mk.weights(o, names))
        owner.append(np.full(len(t[-1]), i))
        start += len(v[-1])
    v, t, w, owner = np.vstack(v), np.vstack(t), np.vstack(w), np.concatenate(owner)
    seen = mk.visible_faces(v, t, w, frames)
    for i, o in enumerate(parts):
        mk.keep_faces(o, seen[owner == i])


def atlas(src, parts, recipe, size, path, px_per_m):
    """Pack, bake and save one albedo, with every other object out of the light."""
    objects = list(parts.values())
    for o in bpy.data.objects:
        o.hide_render = o not in objects
    for o in objects:
        if "quilt" not in o.data.attributes:
            paint.quilt_coordinates(o)
        mk.shade(o, paint.sharp_angle(o.name))
    bk.pack(objects, {o.name: build.density(o, recipe[o.name]) for o in objects})
    for o in objects:
        px_per_m[o.name] = round(texels(o, size))
    px = paint.bake(objects, recipe, lambda n: src.texture("peasant_tunic" if n == "belt" else "head" if n == "bare_body" else n),
                    size * build.SUPERSAMPLE, FACE if "head" in parts else None, "male", "head" in parts and "shift" in parts["head"].data.attributes)
    bk.save(bk.halve(px, build.SUPERSAMPLE // 2), path)


def texels(o, size):
    """Pixels of its albedo to a metre of its surface."""
    me = o.data
    uv = np.empty(len(me.loops) * 2)
    me.uv_layers["atlas"].data.foreach_get("uv", uv)
    me.calc_loop_triangles()
    loops = np.array([t.loops[:] for t in me.loop_triangles])
    a, b, c = (uv.reshape(-1, 2)[loops[:, k]] for k in range(3))
    flat = np.abs((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])).sum()
    p, q, r = (mk.positions(o)[mk.triangles(o)[:, k]] for k in range(3))
    return size * np.sqrt(flat / np.linalg.norm(np.cross(q - p, r - p), axis=1).sum())


def export(src, meshes, out, albedo):
    """One GLB: the shared skeleton and a mesh for each {name: [(object, faces or None)]}, all with one albedo."""
    mat = bpy.data.materials.new(out.stem)
    mat.use_nodes = True
    mat.use_backface_culling = False
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = 0, 1
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = bk.image(albedo, "sRGB")
    mat.node_tree.links.new(tex.outputs[0], bsdf.inputs["Base Color"])
    made, counts = [], {}
    for name, sources in meshes.items():
        copies = []
        for o, faces in sources:
            c = mk.copy(o, "x_" + o.name)
            hold_normals(c)  # a region's edge must be lit as if the body went on
            if faces is not None:
                mk.keep_faces(c, faces)
            if len(c.data.polygons):
                copies.append(c)
            else:
                bpy.data.objects.remove(c)
        o = mk.join(copies, name)
        me = o.data
        me.uv_layers.remove(me.uv_layers["src"])
        mk.set_weights(o, src.names, mk.weights(o, src.names))
        n = np.empty(len(me.loops) * 3, dtype=np.float32)
        me.attributes["held"].data.foreach_get("vector", n)
        for a in [a for a in ("quilt", "shift", "flow", "held", cloth.NORMAL) if a in me.attributes]:
            me.attributes.remove(me.attributes[a])
        me.normals_split_custom_set(n.reshape(-1, 3))
        me.materials.clear()
        me.materials.append(mat)
        me.polygons.foreach_set("material_index", [0] * len(me.polygons))
        o.parent = src.lock
        o.modifiers.new("Armature", "ARMATURE").object = src.lock
        made.append(o)
        counts[name] = len(me.polygons)
    src.lock.name = src.lock.data.name = "Armature"
    bpy.ops.object.select_all(action="DESELECT")  # each join above leaves only its own mesh selected
    for o in (*made, src.lock):
        o.select_set(True)
    bpy.context.view_layer.objects.active = src.lock
    bpy.ops.export_scene.gltf(filepath=str(out), export_format="GLB", use_selection=True, export_animations=False, export_yup=True)
    for o in made:
        bpy.data.objects.remove(o)
    return counts


def hold_normals(o):
    me = o.data
    n = np.empty(len(me.loops) * 3, dtype=np.float32)
    me.corner_normals.foreach_get("vector", n)
    n = n.reshape(-1, 3)
    if cloth.NORMAL in me.attributes:  # the face's crisper planes
        point, corner = np.empty(len(me.vertices) * 3, dtype=np.float32), np.empty(len(me.loops), dtype=np.int64)
        me.attributes[cloth.NORMAL].data.foreach_get("vector", point)
        me.loops.foreach_get("vertex_index", corner)
        firm = point.reshape(-1, 3)[corner]
        n = np.where(np.abs(firm).sum(axis=1, keepdims=True) > 0, firm, n)
    me.attributes.new("held", "FLOAT_VECTOR", "CORNER").data.foreach_set("vector", n.ravel())


def run(poses_path, out):
    report = {"triangles": {}, "texels_per_m": {}, "belt_line_moved_cm": {}}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    src = build.Sources({"skeleton": catalog.SKELETONS["male"]})
    poses = mk.load_poses(poses_path, ROOT / "data/rigs/quaternius_bone_map.tres", src.names)
    frames = [poses[c][f] for c, fs in build.VISIBILITY_FRAMES.items() if c in poses for f in fs]

    body, skin_at = nude(src)
    build.shape_person(body, FACE, 0, "male")
    hair.prepare(body["hair_parted"], catalog.PARTS["hair_parted"]["grows"], "male", body["head"])
    core = thin(body, src.names)
    drop_hidden([body["eyes"]], (*joined([body["head"]], src.names),), src.names, frames)
    recipe = {p["part"]: p for p in BODY}
    atlas(src, body, recipe, BODY_TEXTURE, out / "body.png", report["texels_per_m"])
    build.reduce_to(list(body.values()), recipe, BODY_TRIANGLES)
    build.firm_planes(body, "male", skin.between(*skin.FIRMER, FACE))
    regions, kept, fingers = {}, [], mk.tree(src.take("hands"))
    for name, o in body.items():
        where = region_of(name, centres(o), fingers)
        for r in set(where.tolist()):
            regions.setdefault(r, []).append((o, where == r))
    counts = export(src, {f"region_{r}": regions[r] for r in P.REGIONS}, out / "gear_body.glb", out / "body.png")
    report["triangles"]["body"] = {r: counts[f"region_{r}"] for r in P.REGIONS}
    for r, sources in regions.items():
        for i, (o, faces) in enumerate(sources):
            kept.append(only(mk.copy(o, f"skin_{r}_{i}"), faces))
    for o in body.values():
        bpy.data.objects.remove(o)

    belt = src.take("peasant_tunic")
    split_belt(belt, True)
    line = BeltLine(belt, src.names)
    bpy.data.objects.remove(belt)
    for name, piece in P.PIECES.items():
        parts = gear(src, name)
        moved = seat(src, name, parts, line, skin_at)
        if moved:
            report["belt_line_moved_cm"][name] = moved
        drop_hidden(list(parts.values()), core, src.names, frames)
        recipe = {p["part"]: p for p in piece["parts"]}
        atlas(src, parts, recipe, piece["texture"], out / f"{name}.png", report["texels_per_m"])
        build.reduce_to(list(parts.values()), recipe, piece["triangles"])
        seat(src, name, parts, line, skin_at)
        counts = export(src, {name: [(o, None) for o in parts.values()]}, out / f"gear_{name}.glb", out / f"{name}.png")
        report["triangles"].update(counts)
        kept += parts.values()
    report["outfits"] = {n: triangles_of(report, w) for n, w in P.OUTFITS.items()}
    (out / "pieces.json").write_text(json.dumps({"regions": P.REGIONS, "outfits": P.OUTFITS, "pieces": {
        n: {k: p[k] for k in ("slot", "hides", "fills")} for n, p in P.PIECES.items()}}, indent=1) + "\n")
    (out / "report.json").write_text(json.dumps(report, indent=1) + "\n")
    print("BUILT", json.dumps(report))
    for o in [o for o in bpy.data.objects if o not in kept]:
        bpy.data.objects.remove(o)
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "worn.blend"), check_existing=False)  # what check.py measures


def joined(objects, names):
    v, t, w, start = [], [], [], 0
    for o in objects:
        v.append(mk.positions(o))
        t.append(mk.triangles(o) + start)
        w.append(mk.weights(o, names))
        start += len(v[-1])
    return np.vstack(v), np.vstack(t), np.vstack(w)


def triangles_of(report, worn):
    return sum(report["triangles"][n] for n in worn) + sum(report["triangles"]["body"][r] for r in P.bare(worn))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--poses", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    run(args.poses, args.out.resolve())
