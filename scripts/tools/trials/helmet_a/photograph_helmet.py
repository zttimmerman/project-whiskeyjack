"""Fixed-view photos and fit checks for the trial helm (review only; build_helmet.py makes the asset).

    Blender -b --factory-startup -P photograph_helmet.py -- <out dir> [bare] [worn] [turn] [fit]
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../.."))
ARGS = sys.argv[sys.argv.index("--") + 1 :]
OUT, WHAT = ARGS[0], ARGS[1:] or ["bare", "worn", "turn", "fit"]
HEAD = Vector((0.0, 0.0174, 1.5998))

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=f"{ROOT}/assets/meshes/line_soldier.glb")
for o in list(bpy.data.objects):
    if o.name.startswith("Icosphere"):
        bpy.data.objects.remove(o)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
body = next(o for o in bpy.data.objects if o.type == "MESH")
bpy.ops.import_scene.gltf(filepath=f"{ROOT}/assets/trials/helmet_a/helmet.glb")
helm = bpy.data.objects["Helmet"]
helm.location = HEAD
for mat in bpy.data.materials:
    mat.use_backface_culling = True
    for n in mat.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            n.inputs["Specular IOR Level"].default_value = 0.0

s = bpy.context.scene
s.render.engine = "BLENDER_EEVEE"
s.view_settings.view_transform = "Standard"
s.world = bpy.data.worlds.new("w")
s.world.use_nodes = True
bg = next(n for n in s.world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs[0].default_value = (0.42, 0.40, 0.38, 1)
bg.inputs[1].default_value = 0.9
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
s.collection.objects.link(cam)
s.camera = cam
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
s.collection.objects.link(sun)
sun.data.energy = 3.2
sun.data.color = (1, 0.93, 0.82)


def shoot(name, az, el, dist, target, lens=50, size=(700, 700)):
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam.data.lens = lens
    cam.location = target + d * dist
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    k, ke = a - 0.7, 0.8
    l = Vector((math.sin(k) * math.cos(ke), -math.cos(k) * math.cos(ke), math.sin(ke)))
    sun.rotation_euler = (-l).to_track_quat("-Z", "Y").to_euler()
    s.render.resolution_x, s.render.resolution_y = size
    s.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)


def clothing(me, w):
    """Faces of every connected piece that isn't mostly the head (so not the face, neck, hair or eyes)."""
    key = [tuple(round(c, 5) for c in v.co) for v in me.vertices]
    parent = {k: k for k in key}

    def find(k):
        while parent[k] != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k

    for p in me.polygons:
        r = find(key[p.vertices[0]])
        for i in p.vertices[1:]:
            parent[find(key[i])] = r
    tot = {}
    for i, k in enumerate(key):
        t = tot.setdefault(find(k), [0, 0])
        t[0] += w[i]
        t[1] += 1
    return [tuple(p.vertices) for p in me.polygons if tot[find(key[p.vertices[0]])][0] < 0.5 * tot[find(key[p.vertices[0]])][1]]


def pose(yaw, pitch):
    """Turns the Head bone in the character's own axes; the helm follows rigidly. Pitch > 0 nods down."""
    q = Quaternion((0, 0, 1), math.radians(yaw)) @ Quaternion((1, 0, 0), math.radians(pitch))
    pb = arm.pose.bones["Head"]
    rest = pb.bone.matrix_local.to_quaternion()
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = rest.inverted() @ q @ rest
    helm.rotation_mode = "QUATERNION"
    helm.rotation_quaternion = q
    bpy.context.view_layer.update()


VIEWS = {"front": (0, 3), "side": (90, 3), "back": (180, 8), "three_quarter": (38, 8), "rear_quarter": (145, 14), "below": (20, -28)}
centre = HEAD + Vector((0, 0, 0.13))
if "bare" in WHAT:
    body.hide_render = True
    for n, (a, e) in VIEWS.items():
        shoot("bare_" + n, a, e, 1.25, centre, 80)
    body.hide_render = False
if "worn" in WHAT:
    for n, (a, e) in VIEWS.items():
        shoot("worn_" + n, a, e, 1.6, centre - Vector((0, 0, 0.05)), 70)
    # the third-person camera's distance, and the enemy's view of him
    shoot("game_back_5m", 172, 12, 5.0, Vector((0, 0, 1.25)), 75, (700, 700))
    shoot("game_front_5m", 25, 6, 5.0, Vector((0, 0, 1.25)), 75, (700, 700))
if "turn" in WHAT:
    for n, y, p, a in (("yaw40", 40, 0, 160), ("nod_down25", 0, 25, 60), ("nod_up20", 0, -20, 130)):
        pose(y, p)
        shoot("turn_" + n, a, 10, 1.6, centre - Vector((0, 0, 0.05)), 70)
    pose(0, 0)
if "fit" in WHAT:
    me = body.data
    ids = {body.vertex_groups[n].index for n in ("Head",)}
    w = [sum(g.weight for g in v.groups if g.group in ids) for v in me.vertices]
    hv = [(v.co.x, v.co.y, v.co.z) for v in helm.data.vertices]
    hf = [tuple(p.vertices) for p in helm.data.polygons]
    dark = [f for f, p in zip(hf, helm.data.polygons)]
    tree = BVHTree.FromPolygons([Vector(c) + HEAD for c in hv], dark)
    # Head skin and hair: from each vertex above the jaw, looking outward, the helm must be in front
    out = 0
    worst = []
    for v, k in zip(me.vertices, w):
        if k < 0.5 or v.co.z < 1.64:
            continue
        d = (v.co - Vector((0, 0.01, min(v.co.z, 1.76)))).normalized()
        if tree.ray_cast(v.co, d, 0.3)[0] is None:
            out += 1
            worst.append(tuple(round(c, 3) for c in v.co))
    print("FIT head vertices with no helm outside them:", out, worst[:8])
    # Collar and shoulders: triangle overlap of the posed helm with everything not on the head or neck
    bv = [v.co.copy() for v in me.vertices]
    bf = clothing(me, w)
    btree = BVHTree.FromPolygons(bv, bf)
    for yaw in (0, 20, 40, 60):
        r = []
        for pitch in (-25, -20, -15, -10, 0, 10, 20, 30):
            q = Quaternion((0, 0, 1), math.radians(yaw)) @ Quaternion((1, 0, 0), math.radians(pitch))
            ht = BVHTree.FromPolygons([q @ Vector(c) + HEAD for c in hv], hf)
            hits = ht.overlap(btree)
            r.append(f"{pitch:+d}:{len(hits)}")
            if yaw in (0, 40) and pitch in (-15, 0, 20):
                parts = {}
                for i, _ in hits:
                    c = sum((Vector(hv[k]) for k in hf[i]), Vector()) / 3 + HEAD
                    a = abs(math.degrees(math.atan2(c.x, 0.005 - c.y)))
                    key = (int(a // 30) * 30, round(c.z, 2))
                    parts[key] = parts.get(key, 0) + 1
                print("FIT  where", yaw, pitch, sorted(parts.items()))
        print("FIT yaw", yaw, "collar overlaps by pitch", *r)
    # Holes: sight lines that cross the helm yet meet only back faces, which the game culls
    holes, spots, seen = {}, {}, 0
    for el in (-10, 5, 20, 45, 80):
        for az in range(0, 360, 15):
            a, e = math.radians(az), math.radians(el)
            d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
            x = Vector((math.cos(a), math.sin(a), 0))
            y = d.cross(x)
            for i in range(-32, 33):
                for j in range(-40, 41):
                    p = HEAD + Vector((0, 0, 0.14)) + x * i * 0.005 + y * j * 0.005 + d
                    crossed = drawn = False
                    first = None
                    while True:
                        hit, n, _, _ = tree.ray_cast(p, -d, 3)
                        if hit is None:
                            break
                        crossed = True
                        first = first or hit
                        if n.dot(d) > 0:
                            drawn = True
                            break
                        p = hit - d * 1e-5
                    seen += crossed
                    if crossed and not drawn:
                        holes[(el, az)] = holes.get((el, az), 0) + 1
                        spot = (round(math.degrees(math.atan2(first.x, 0.005 - first.y)) / 20) * 20, round(first.z, 2))
                        spots[spot] = spots.get(spot, 0) + 1
    print("FIT see-through sight lines:", sum(holes.values()), "of", seen, dict(sorted(holes.items(), key=lambda t: -t[1])[:8]))
    print("FIT   first surface there (azimuth, height):", sorted(spots.items(), key=lambda t: -t[1])[:14])
    # The clothing test over the player's real clips, if ingame_photos.gd has written the head's motion
    motion = os.path.join(OUT, "motion.json")
    if os.path.exists(motion):
        import json

        to_b = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))  # Godot axes to Blender's
        data = json.load(open(motion))

        def mat(m):
            return to_b @ Matrix((m[0:4], m[4:8], m[8:12], (0, 0, 0, 1))) @ to_b.inverted()

        # Joints keep the GLB's order; match them to Blender's bones by bind position
        names = {}
        for g in body.vertex_groups:
            at = arm.data.bones[g.name].head_local
            d = [(mat(b).translation - at).length for b in data["binds"]]
            names[g.index] = d.index(min(d))
            assert min(d) < 1e-3, (g.name, min(d))
        clips = {}
        for clip, i, hm, joints in data["frames"]:
            js = [mat(m) for m in joints]
            posed = []
            for v in me.vertices:
                p = Vector((0, 0, 0))
                for g in v.groups:
                    p += (js[names[g.group]] @ v.co) * g.weight
                posed.append(p)
            hmat = mat(hm)
            ht = BVHTree.FromPolygons([hmat @ Vector(c) for c in hv], hf)
            hits = {a for a, _ in ht.overlap(BVHTree.FromPolygons(posed, bf))}
            clips.setdefault(clip, []).append(len(hits))
            if i in (4, 5):
                zone = {}
                for a in hits:
                    c = sum((Vector(hv[k]) for k in hf[a]), Vector()) / 3
                    az = abs(math.degrees(math.atan2(c.x, -c.y - 0.0124)))
                    k = "front" if az < 60 else "side" if az < 110 else "back"
                    zone[k] = zone.get(k, 0) + 1
                print("FIT   zones", clip, i, zone)
        for clip, r in clips.items():
            print("FIT clip", clip, "helm triangles touching clothing, per sampled frame:", r)
