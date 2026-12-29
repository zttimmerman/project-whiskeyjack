"""Shared-body trial: mesh helpers for build_characters.py (headless Blender; deterministic, no hand edits)."""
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


def import_gltf(path):
    """(armature, {source mesh name: object}) with meshes in world space, welded, UVs in a layer named 'src'."""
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


def copy(o, name):
    new = o.copy()
    new.data = o.data.copy()
    new.name = name
    bpy.context.collection.objects.link(new)
    return new


def smooth_positions(o, rounds, lock_border=True):
    v = positions(o)
    edges = np.array([e.vertices[:] for e in o.data.edges])
    border = border_vertices(o)
    count = np.zeros(len(v))
    np.add.at(count, edges.ravel(), 1)
    for _ in range(rounds):
        total = np.zeros_like(v)
        np.add.at(total, edges[:, 0], v[edges[:, 1]])
        np.add.at(total, edges[:, 1], v[edges[:, 0]])
        new = v + 0.5 * (total / count[:, None] - v)
        if lock_border:
            new[border] = v[border]
        v = new
    set_positions(o, v)


def border_vertices(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    out = np.array([v.is_boundary for v in bm.verts])
    bm.free()
    return out


def vertex_normals(o):
    n = np.empty(len(o.data.vertices) * 3)
    o.data.vertices.foreach_get("normal", n)
    return n.reshape(-1, 3)


def push_out(o, body_tree, clearance, rounds=4, only=None):
    """Offset a shell so every vertex sits at least `clearance` outside the body."""
    for _ in range(rounds):
        v = positions(o)
        for i, p in enumerate(v):
            if only and not only(p):
                continue
            hit, normal, _, _ = body_tree.find_nearest(Vector(p))
            gap = (Vector(p) - hit).dot(normal)
            if gap < clearance:
                v[i] = np.array(Vector(p) + normal * (clearance - gap))
        set_positions(o, v)


def inflate(o, distance):
    set_positions(o, positions(o) + vertex_normals(o) * distance)


def rim(o, depth):
    """Turn each open edge inward so a cuff or hem reads as thick cloth."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.normal_update()
    border = [e for e in bm.edges if e.is_boundary]
    inward = {v: -v.normal.copy() for e in border for v in e.verts}
    out = bmesh.ops.extrude_edge_only(bm, edges=border)
    olds = {tuple(round(c, 6) for c in v.co): d for v, d in inward.items()}
    for v in [g for g in out["geom"] if isinstance(g, bmesh.types.BMVert)]:
        v.co += olds[tuple(round(c, 6) for c in v.co)] * depth
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()


def extend_hem(o, bottom_z, flare, rows=3):
    """Drop the lowest open loop to bottom_z as a short skirt; each row flares out from the body's axis."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    low = min(v.co.z for v in bm.verts)
    loop = [e for e in bm.edges if e.is_boundary and all(v.co.z < low + 0.02 for v in e.verts)]
    step = (bottom_z - low) / rows
    for _ in range(rows):
        out = bmesh.ops.extrude_edge_only(bm, edges=loop)
        for v in [g for g in out["geom"] if isinstance(g, bmesh.types.BMVert)]:
            radial = Vector((v.co.x, v.co.y - 0.03, 0)).normalized()
            v.co += Vector((0, 0, step)) + radial * (flare / rows)
        loop = [g for g in out["geom"] if isinstance(g, bmesh.types.BMEdge)]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()


def follow(o, under, names, below, rounds=12):
    """Give a hem the weights of the garment under it (nearest surface), so a thigh can't come through. The
    weights are then averaged with their neighbours, which softens the split between the legs."""
    v, w = positions(o), weights(o, names)
    uv, ut, uw = positions(under), triangles(under), weights(under, names)
    bvh = BVHTree.FromPolygons([tuple(p) for p in uv], [tuple(t) for t in ut])
    low = np.nonzero(v[:, 2] < below)[0]
    for i in low:
        hit, _, face, _ = bvh.find_nearest(Vector(v[i]))
        share = 1 / (np.linalg.norm(uv[ut[face]] - np.array(hit), axis=1) + 1e-4)
        w[i] = (uw[ut[face]] * (share / share.sum())[:, None]).sum(axis=0)
    edges = np.array([e.vertices[:] for e in o.data.edges])
    count = np.zeros(len(v))
    np.add.at(count, edges.ravel(), 1)
    for _ in range(rounds):
        total = np.zeros_like(w)
        np.add.at(total, edges[:, 0], w[edges[:, 1]])
        np.add.at(total, edges[:, 1], w[edges[:, 0]])
        w[low] = 0.5 * w[low] + 0.5 * (total / np.maximum(count, 1)[:, None])[low]
    set_weights(o, names, w)


def drape(o, top, bottom, amount):
    """Hang a cape away from the shirt: nothing at the neck, `amount` at its lower edge."""
    v = positions(o)
    down = np.clip((top - v[:, 2]) / (top - bottom), 0, 1)
    set_positions(o, v + vertex_normals(o) * (amount * down)[:, None])


def bind_rigid(o, bone):
    o.vertex_groups.clear()
    o.vertex_groups.new(name=bone).add(range(len(o.data.vertices)), 1.0, "REPLACE")


def tree(o):
    return BVHTree.FromPolygons([tuple(p) for p in positions(o)], [tuple(t) for t in triangles(o)])


# ---------- reduction ----------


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
