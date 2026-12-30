"""Shared body: mesh helpers for build.py (headless Blender; deterministic, no hand edits)."""
import json
import math

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

JOINT_TOLERANCE_CM = 0.1
MAX_INFLUENCES = 4

# ---------- import and skeleton ----------


def import_gltf(path, clean=True):
    """(armature, {source mesh name: object}) with meshes in world space, welded, UVs in a layer named 'src'.

    `clean` drops the packs' vertex colours by name. Without it they go through a list that shifts as it's read: some stay,
    and on some models the UVs go instead. The male parts are still read that way, so line_soldier's file doesn't change.
    """
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new = [o for o in bpy.data.objects if o not in before]
    arm = next(o for o in new if o.type == "ARMATURE")
    meshes = {}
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
        if clean:
            for name in [a.name for a in o.data.color_attributes]:
                o.data.color_attributes.remove(o.data.color_attributes[name])
        else:
            for a in list(o.data.color_attributes):
                o.data.color_attributes.remove(a)
        if o.data.uv_layers:
            while len(o.data.uv_layers) > 1:
                o.data.uv_layers.remove(o.data.uv_layers[-1])
            o.data.uv_layers[0].name = "src"
        clear_custom_normals(o)
        weld(o)
        meshes[o.name.split(".")[0]] = o
    return arm, meshes


def clear_custom_normals(o):
    bpy.context.view_layer.objects.active = o
    bpy.ops.mesh.customdata_custom_splitnormals_clear()


def weld(o, dist=1e-5):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist)
    bm.to_mesh(o.data)
    bm.free()


def joints(arm):
    return {b.name: arm.matrix_world @ b.head_local for b in arm.data.bones}


def joint_gap_cm(a, b):
    ja, jb = joints(a), joints(b)
    if set(ja) != set(jb):
        raise SystemExit(f"bone names differ: {set(ja) ^ set(jb)}")
    worst = max(ja, key=lambda n: (ja[n] - jb[n]).length)
    return round((ja[worst] - jb[worst]).length * 100, 3), worst


def refit(o, arm, lock):
    """Move a mesh from its own rest skeleton onto the locked one: linear blend of each bone's rest-to-rest move."""
    names = [b.name for b in lock.data.bones]
    move = np.array([
        np.array((lock.matrix_world @ lock.data.bones[n].matrix_local) @ (arm.matrix_world @ arm.data.bones[n].matrix_local).inverted())
        for n in names
    ])
    v, w = positions(o), weights(o, names)
    set_positions(o, deform(v, w, move[:, :3, :]))


# ---------- numpy views ----------


def positions(o):
    v = np.empty(len(o.data.vertices) * 3)
    o.data.vertices.foreach_get("co", v)
    return v.reshape(-1, 3)


def set_positions(o, v):
    o.data.vertices.foreach_set("co", np.asarray(v, dtype=np.float32).ravel())
    o.data.update()


def mirror(o):
    """Swap its left and right."""
    set_positions(o, positions(o) * [-1, 1, 1])
    o.data.flip_normals()


def triangles(o):
    o.data.calc_loop_triangles()
    t = np.empty(len(o.data.loop_triangles) * 3, dtype=np.int64)
    o.data.loop_triangles.foreach_get("vertices", t)
    return t.reshape(-1, 3)


def weights(o, names):
    index = {o.vertex_groups[n].index: i for i, n in enumerate(names) if n in o.vertex_groups}
    w = np.zeros((len(o.data.vertices), len(names)))
    for v in o.data.vertices:
        for g in v.groups:
            if g.group in index:
                w[v.index, index[g.group]] = g.weight
    return w / np.maximum(w.sum(axis=1, keepdims=True), 1e-9)


def set_weights(o, names, w):
    """Write weights back, keeping the strongest MAX_INFLUENCES per vertex (what Godot stores)."""
    o.vertex_groups.clear()
    groups = [o.vertex_groups.new(name=n) for n in names]
    for i, row in enumerate(w):
        top = np.argsort(row)[-MAX_INFLUENCES:]
        total = row[top].sum()
        for j in top:
            if row[j] > 1e-4:
                groups[j].add([i], float(row[j] / total), "REPLACE")


def deform(v, w, mats):
    h = np.c_[v, np.ones(len(v))]
    return np.einsum("nb,bij,nj->ni", w, mats, h, optimize=True)


def load_poses(path, bone_map_tres, names):
    """{clip: [frames of (bones, 3, 4)]} in Blender axes, from dump_poses.gd's Godot-space matrices."""
    profile = {}
    for line in open(bone_map_tres):
        if line.startswith("bone_map/"):
            key, value = line.strip().split(" = ")
            profile[value.strip('&"')] = key.split("/")[1]
    to_godot = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]], float)
    back = np.linalg.inv(to_godot)
    out = {}
    for clip, frames in json.load(open(path))["clips"].items():
        out[clip] = []
        for frame in frames:
            mats = []
            for n in names:
                key = n.replace(":", "_")  # Godot's bone names have no colons
                m = np.vstack([np.array(frame[profile.get(key, key)]).reshape(3, 4), [0, 0, 0, 1]])
                mats.append((back @ m @ to_godot)[:3])
            out[clip].append(np.array(mats))
    return out


# ---------- building garments ----------


def cut(o, planes):
    """Keep only what lies on the negative side of each (point, normal) plane, with clean edge loops."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    for point, normal in planes:
        geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=point, plane_no=normal, clear_outer=True, dist=1e-5)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()


def pieces(o):
    """Per triangle, which loose piece it belongs to."""
    t, group = triangles(o), list(range(len(o.data.vertices)))

    def root(i):
        while group[i] != i:
            i = group[i]
        return i

    for a, b, c in t:
        group[root(a)] = root(b)
        group[root(b)] = root(c)
    return [root(a) for a in t[:, 0]]


def drop_small_pieces(o, under):
    """Remove the loose pieces (buckles, buttons) with fewer than `under` triangles."""
    piece = pieces(o)
    size = {k: piece.count(k) for k in set(piece)}
    keep_faces(o, [size[k] >= under for k in piece])


def drop_pieces_past(o, x):
    """Remove the loose pieces whose middle is further than `x` from the body's."""
    piece, middles = np.array(pieces(o)), np.abs(positions(o)[triangles(o)][:, :, 0]).mean(axis=1)
    far = {k for k in set(piece) if middles[piece == k].mean() > x}
    keep_faces(o, [k not in far for k in piece])


def copy(o, name):
    new = o.copy()
    new.data = o.data.copy()
    new.name = name
    bpy.context.collection.objects.link(new)
    return new


def tree(o):
    return BVHTree.FromPolygons([tuple(p) for p in positions(o)], [tuple(t) for t in triangles(o)])


# ---------- reduction ----------


def nearest_weights(garment, names):
    """f(point) -> (hit, normal, distance, weights there) on a garment's surface, weights interpolated in the face."""
    gv, gt, gw = positions(garment), triangles(garment), weights(garment, names)
    bvh = BVHTree.FromPolygons([tuple(p) for p in gv], [tuple(t) for t in gt])

    def at(p):
        hit, normal, face, distance = bvh.find_nearest(Vector(p))
        share = 1 / (np.linalg.norm(gv[gt[face]] - np.array(hit), axis=1) + 1e-5)
        return np.array(hit), np.array(normal), distance, (gw[gt[face]] * (share / share.sum())[:, None]).sum(axis=0)

    return at


def tuck(o, over, names, amount, full, none, clearance=0.007):
    """Seat a garment under the one worn over it, where they overlap: each vertex moves inside the outer garment by at
    least `clearance` and takes its weights, so the two can't cross when the joint turns. `amount(p)` is a distance along
    the garment: fully tucked up to `full`, untouched past `none`."""
    v, w, at = positions(o), weights(o, names), nearest_weights(over, names)
    moved = 0
    for i, p in enumerate(v):
        share = float(np.clip((none - amount(p)) / (none - full), 0, 1))
        if share <= 0:
            continue
        hit, normal, distance, theirs = at(p)
        if distance > 0.05:
            continue
        gap = float((p - hit) @ normal)  # negative inside
        if gap > -clearance:
            v[i] = p - normal * (gap + clearance) * share
            moved += 1
        w[i] = w[i] * (1 - share) + theirs * share
    set_positions(o, v)
    set_weights(o, names, w)
    return moved


def tuck_neck(o, collar, names, full, none, axis=(0.0, 0.035), clearance=0.014):
    """Keep a neck inside the collar round it: below `full` it takes the collar's weights and stays `clearance` inside
    the collar, seen from the neck's axis; above `none` it's untouched. A collar has an inside face, so the nearest
    normal can't say which way is in."""
    v, w, at = positions(o), weights(o, names), nearest_weights(collar, names)
    bvh = tree(collar)
    for i, p in enumerate(v):
        share = float(np.clip((none - p[2]) / (none - full), 0, 1))
        out = np.array([p[0] - axis[0], p[1] - axis[1], 0.0])
        radius = np.linalg.norm(out)
        if share <= 0 or radius < 1e-6:
            continue
        hit, _, _, reach = bvh.ray_cast(Vector((axis[0], axis[1], p[2])), Vector(out / radius), 0.2)
        if hit is None or reach > radius + 0.05:
            continue  # the open front
        if radius > reach - clearance:
            v[i][:2] = np.array(axis) + out[:2] / radius * (radius + (reach - clearance - radius) * share)
        w[i] = w[i] * (1 - share) + at(p)[3] * share
    set_positions(o, v)
    set_weights(o, names, w)


def pull_inside(o, shell, centre, clearance=0.006, reach=0.05):
    """Draw whatever reaches the shell, or stands up to `reach` past it, back towards `centre` until it's inside."""
    v, bvh = positions(o), tree(shell)
    for i, p in enumerate(v):
        out = p - np.array(centre)
        radius = np.linalg.norm(out)
        hit, _, _, wall = bvh.ray_cast(Vector(centre), Vector(out / radius), 0.4)
        if hit is not None and wall - clearance < radius < wall + reach:
            v[i] = np.array(centre) + out / radius * (wall - clearance)
    set_positions(o, v)


def move_weight(o, names, source, target, share):
    """Hand `share` of one bone's weight to another (a collar that should rest on the shoulders, not turn with the head)."""
    w = weights(o, names)
    a, b = names.index(source), names.index(target)
    w[:, b] += w[:, a] * share
    w[:, a] *= 1 - share
    set_weights(o, names, w)


def visible_faces(v, tris, w, poses, directions=14):
    """Per triangle: can any point of it be seen from outside, in the rest pose or any of `poses`?"""
    golden = math.pi * (3 - math.sqrt(5))
    seen = np.zeros(len(tris), bool)
    for mats in [None] + poses:
        p = v if mats is None else deform(v, w, mats)
        bvh = BVHTree.FromPolygons([tuple(x) for x in p], [tuple(t) for t in tris])
        a, b, c = p[tris[:, 0]], p[tris[:, 1]], p[tris[:, 2]]
        n = np.cross(b - a, c - a)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        mid = (a + b + c) / 3
        spots = [mid, mid * 0.3 + a * 0.7, mid * 0.3 + b * 0.7, mid * 0.3 + c * 0.7]
        for i in np.nonzero(~seen)[0]:
            seen[i] = _escapes(bvh, spots, n[i], i, directions, golden)
    return seen


def _escapes(bvh, spots, normal, i, directions, golden):
    normal = Vector(normal)
    side = normal.orthogonal().normalized()
    other = normal.cross(side)
    for k in range(directions):
        up = 1 - (k + 0.5) / directions * 0.9
        r = math.sqrt(1 - up * up)
        d = normal * up + side * (r * math.cos(golden * k)) + other * (r * math.sin(golden * k))
        for sign in (1, -1):
            ray = d * sign
            for spot in spots:
                if bvh.ray_cast(Vector(spot[i]) + ray * 2e-4, ray, 1.0)[0] is None:
                    return True
    return False


def keep_faces(o, keep):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f, k in zip(bm.faces, keep) if not k], context="FACES")
    bmesh.ops.delete(bm, geom=[x for x in bm.verts if not x.link_faces], context="VERTS")
    bm.to_mesh(o.data)
    bm.free()


def decimate(o, ratio):
    if ratio >= 1:
        return
    m = o.modifiers.new("dec", "DECIMATE")
    m.ratio = ratio
    m.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier="dec")


def shade(o, angle):
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.set_sharp_from_angle(angle=math.radians(angle))


def join(objects, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    objects[0].name = objects[0].data.name = name
    return objects[0]
