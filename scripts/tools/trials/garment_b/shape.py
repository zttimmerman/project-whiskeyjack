"""Garment trial, route B: Keeper Idrenna's over-robe, shaped live in Blender and kept here as the code that rebuilds it.

Everything is shaped on her first idle frame (the pose she stands in all day), in Blender axes, metres, facing -Y. The
live session and the headless build run this same file on the same input, so the two can be compared vertex by vertex.

    robe = shape.build(scene, body)      body: {part: (posed vertices, triangles)}, bodice: the tunic's cut torso
"""
import math

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

PREFIX = "GB_"
WAIST = (0.004, 0.056)  # the middle of her waist, x and y
WAIST_Z = 1.055
WAIST_R = (0.168, 0.137)

SKIRT_COLUMNS, SKIRT_ROWS = 66, 14
HEM_Z = 0.30
HEM_CENTRE = (0.0, 0.0)
HEM_R = (0.31, 0.285)
FOLDS = 11
FOLD_DEPTH = 0.044
SKIRT_FRAMES = 60


def wave(a, seed):
    """An uneven ripple round the garment: a few fixed sines, so nothing is random and nothing repeats."""
    return (math.sin(2 * a + seed) + 0.7 * math.sin(3 * a + 2.1 * seed) + 0.5 * math.sin(5 * a + 0.7 * seed)) / 2.2


def grid(rows, columns):
    """Quads of a closed tube, row by row, facing out when the columns run from the front towards her left (+x)."""
    faces = []
    for r in range(rows - 1):
        for c in range(columns):
            n = (c + 1) % columns
            faces.append((r * columns + c, (r + 1) * columns + c, (r + 1) * columns + n, r * columns + n))
    return faces


def around(c, columns):
    """The direction of a column: 0 is the front (-y), a quarter turn is her left (+x)."""
    a = 2 * math.pi * c / columns
    return a, math.sin(a), -math.cos(a)


def new_object(scene, name, verts, faces):
    old = bpy.data.objects.get(PREFIX + name)
    if old:
        bpy.data.meshes.remove(old.data)
    me = bpy.data.meshes.new(PREFIX + name)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(map(int, f)) for f in faces])
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()
    o = bpy.data.objects.new(PREFIX + name, me)
    scene.collection.objects.link(o)
    return o


def positions(o, depsgraph=None):
    me = o.evaluated_get(depsgraph).data if depsgraph else o.data
    v = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get("co", v)
    return v.reshape(-1, 3).astype(float)


def skirt_rest():
    """The cut of the skirt before it hangs: a cone with gathers that start at the belt and deepen to the hem."""
    verts = []
    for r in range(SKIRT_ROWS):
        t = r / (SKIRT_ROWS - 1)
        flare = t ** 0.8
        for c in range(SKIRT_COLUMNS):
            a, dx, dy = around(c, SKIRT_COLUMNS)
            fold = math.sin(FOLDS * a + 1.1 * wave(a, 1.3)) * (0.75 + 0.45 * wave(a, 0.4))
            out = FOLD_DEPTH * fold * min(1, t * 3 + 0.12) + (0.012 * t)
            rx = WAIST_R[0] + (HEM_R[0] - WAIST_R[0]) * flare + out
            ry = WAIST_R[1] + (HEM_R[1] - WAIST_R[1]) * flare + out
            cx = WAIST[0] + (HEM_CENTRE[0] - WAIST[0]) * t
            cy = WAIST[1] + (HEM_CENTRE[1] - WAIST[1]) * t
            z = WAIST_Z + (HEM_Z - WAIST_Z) * t + 0.030 * t * wave(a, 2.6)
            verts.append((cx + dx * rx, cy + dy * ry, z))
    return np.array(verts), grid(SKIRT_ROWS, SKIRT_COLUMNS)


def collider(scene, name, meshes, distance):
    verts, faces, start = [], [], 0
    for v, t in meshes:
        verts.append(v)
        faces.append(np.asarray(t) + start)
        start += len(v)
    o = new_object(scene, name, np.vstack(verts), np.vstack(faces))
    o.modifiers.new("Collision", "COLLISION")
    o.collision.thickness_outer = distance
    o.collision.cloth_friction = 12
    o.hide_render = True
    return o


def hang(scene, o, pinned, frames, against, stiffness=30, bend=4.0, mass=0.6):
    """Let a piece hang with Blender's cloth simulation, against `against` only, and keep where it comes to rest."""
    pins = o.vertex_groups.new(name="pin")
    for i, w in enumerate(pinned):
        if w > 0:
            pins.add([i], float(w), "REPLACE")
    hold = bpy.data.collections.get(PREFIX + "hold") or bpy.data.collections.new(PREFIX + "hold")
    for x in list(hold.objects):
        hold.objects.unlink(x)
    hold.objects.link(against)
    cloth = o.modifiers.new("Cloth", "CLOTH")
    s = cloth.settings
    s.quality, s.mass, s.air_damping = 10, mass, 4
    s.tension_stiffness = s.compression_stiffness = stiffness
    s.shear_stiffness, s.bending_stiffness = stiffness / 3, bend
    s.vertex_group_mass = "pin"
    c = cloth.collision_settings
    c.collection, c.collision_quality, c.distance_min = hold, 4, 0.006
    c.use_self_collision = False
    cloth.point_cache.frame_start, cloth.point_cache.frame_end = 1, frames
    for f in range(1, frames + 1):
        scene.frame_set(f)
    v = positions(o, bpy.context.evaluated_depsgraph_get())
    o.modifiers.clear()
    o.vertex_groups.clear()
    o.data.vertices.foreach_set("co", v.astype(np.float32).ravel())
    o.data.update()
    scene.frame_set(1)
    return v


def skirt(scene, body):
    v, f = skirt_rest()
    o = new_object(scene, "skirt", v, f)
    legs = collider(scene, "legs", [body[n] for n in ("f_loose_trousers", "f_boots", "f_loose_tunic")], 0.012)
    pinned = np.repeat([1.0, 1.0] + [0.0] * (SKIRT_ROWS - 2), SKIRT_COLUMNS)
    hang(scene, o, pinned, SKIRT_FRAMES, legs)
    bpy.data.meshes.remove(legs.data)
    return o


# ---------- bodice: the tunic's own torso, recut without sleeves and thickened ----------

ARMHOLE = ((0.186, 0.0, 1.42), (1.0, 0.0, 0.10))  # a point and a direction, on her left, in the rest pose
BODICE_BOTTOM = 1.03
BODICE_EASE = 0.007


def clip(v, t, extra, point, normal):
    """Cut triangles by a plane and keep the side the normal points away from. `extra` is interpolated like `v`."""
    point, normal = np.array(point), np.array(normal, float)
    side = (v - point) @ normal
    v, extra, faces, cuts = list(v), list(extra), [], {}

    def crossing(a, b):
        key = (min(a, b), max(a, b))
        if key not in cuts:
            i, j = key
            s = side[i] / (side[i] - side[j])
            cuts[key] = len(v)
            v.append(v[i] * (1 - s) + v[j] * s)
            extra.append(extra[i] * (1 - s) + extra[j] * s)
        return cuts[key]

    for tri in t:
        ring = []
        for k in range(3):
            a, b = int(tri[k]), int(tri[(k + 1) % 3])
            if side[a] <= 0:
                ring.append(a)
            if (side[a] <= 0) != (side[b] <= 0):
                ring.append(crossing(a, b))
        faces += [(ring[0], ring[k], ring[k + 1]) for k in range(1, len(ring) - 1)]
    return compact(np.array(v), np.array(faces), np.array(extra))


def compact(v, t, extra):
    used = np.unique(t)
    index = np.full(len(v), -1)
    index[used] = np.arange(len(used))
    return v[used], index[t], extra[used]


def largest_piece(v, t, extra):
    group = list(range(len(v)))

    def root(i):
        while group[i] != i:
            group[i] = group[group[i]]
            i = group[i]
        return i

    for a, b, c in t:
        group[root(a)] = root(b)
        group[root(b)] = root(c)
    piece = np.array([root(a) for a in t[:, 0]])
    ids, sizes = np.unique(piece, return_counts=True)
    return compact(v, t[piece == ids[np.argmax(sizes)]], extra)


def normals(v, t):
    n = np.zeros_like(v)
    face = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    for k in range(3):
        np.add.at(n, t[:, k], face)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def border(t):
    """Directed edges with a face on one side only."""
    seen = {(int(a), int(b)) for tri in t for a, b in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0]))}
    return sorted((a, b) for a, b in seen if (b, a) not in seen)


def relax(v, t, times, amount=0.5, hold=()):
    e = np.unique(np.sort(np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), axis=1), axis=0)
    count = np.zeros(len(v))
    np.add.at(count, e[:, 0], 1)
    np.add.at(count, e[:, 1], 1)
    free = np.full(len(v), amount)
    free[list(hold)] = 0
    for _ in range(times):
        mean = np.zeros_like(v)
        np.add.at(mean, e[:, 0], v[e[:, 1]])
        np.add.at(mean, e[:, 1], v[e[:, 0]])
        v = v + (mean / count[:, None] - v) * free[:, None]
    return v


def tree(v, t):
    return BVHTree.FromPolygons([tuple(map(float, x)) for x in v], [tuple(map(int, f)) for f in t])


def smoothstep(x, low, high):
    s = np.clip((x - low) / (high - low), 0, 1)
    return s * s * (3 - 2 * s)


def bodice(tunic, pose):
    """`tunic` is (rest vertices, triangles, weights); `pose` turns rest vertices and weights into the idle frame."""
    v, t, w = largest_piece(*tunic)
    for sign in (1, -1):
        (x, y, z), (nx, ny, nz) = ARMHOLE
        v, t, w = clip(v, t, w, (sign * x, y, z), (sign * nx, ny, nz))
    v, t, w = clip(v, t, w, (0, 0, BODICE_BOTTOM), (0, 0, -1))
    v, t, w = largest_piece(v, t, w)
    edge = {i for e in border(t) for i in e}
    p = relax(pose(v, w), t, 6, hold=edge)
    n = relax(normals(p, t), t, 3)
    p = p + n / np.linalg.norm(n, axis=1, keepdims=True) * BODICE_EASE
    # Gathered by the cord, and bloused over it
    dx, dy = p[:, 0] - WAIST[0], p[:, 1] - WAIST[1]
    a = np.arctan2(dx / WAIST_R[0], -dy / WAIST_R[1])
    pull = 1 - smoothstep(p[:, 2], 1.055, 1.115)
    belt = np.c_[WAIST[0] + np.sin(a) * (WAIST_R[0] + 0.004), WAIST[1] - np.cos(a) * (WAIST_R[1] + 0.004)]
    bulge = np.exp(-(((p[:, 2] - 1.115) / 0.032) ** 2)) * (0.016 + 0.008 * np.array([wave(x, 0.9) for x in a]))
    p[:, 0] += bulge * np.sin(a)
    p[:, 1] -= bulge * np.cos(a)
    p[:, :2] = p[:, :2] * (1 - pull)[:, None] + belt * pull[:, None]
    p[:, 2] -= 0.25 * bulge
    return p, t, w


# ---------- mantle: a short shoulder layer that closes the back of her neck ----------

MANTLE_COLUMNS, MANTLE_ROWS = 50, 8
NECK_BACK, NECK_FRONT = (0.0, 0.088, 1.500), (0.0, -0.125, 1.415)
NECK_HALF = 0.105
NECK_EASE = 0.012
MANTLE_EASE = 0.016
MANTLE_BACK, MANTLE_FRONT = 0.265, 0.128
NECK_SIDE = 0.035  # the ring rises over the slope of her shoulders


def over(points):
    """A taut thread from the first of (reach, height) points over the rest: the upper convex hull, first to last."""
    hull = []
    for p in points:
        while len(hull) > 1:
            (ax, az), (bx, bz) = hull[-2], hull[-1]
            if (bx - ax) * (p[1] - az) - (bz - az) * (p[0] - ax) < 0:
                break
            hull.pop()
        hull.append(p)
    return np.array(hull)


def mantle_rest(under, beneath):
    """Each column is a thread laid from her neck over whatever is highest below it, then hanging. `under` is the collar
    it starts from, `beneath` everything it lies on."""
    collar, ground = tree(*under), tree(*beneath)
    back, front = np.array(NECK_BACK), np.array(NECK_FRONT)
    mid, half = (back + front) / 2, (front - back) / 2
    columns = []
    for c in range(MANTLE_COLUMNS):
        a, dx, dy = around(c, MANTLE_COLUMNS)
        spoke = np.array([dx * NECK_HALF, 0, NECK_SIDE * dx * dx]) - dy * half
        reach = np.linalg.norm(spoke)
        hit = collar.ray_cast(Vector(mid + spoke * 2), Vector(-spoke / reach), reach)[0]
        if hit is not None:
            reach = max(reach, float(np.linalg.norm(np.array(hit) - mid)) + NECK_EASE)
        start = mid + spoke / np.linalg.norm(spoke) * reach
        profile = [(0.0, start[2])]
        for r in np.arange(0.01, 0.36, 0.008):
            top = ground.ray_cast(Vector((start[0] + dx * r, start[1] + dy * r, 1.6)), Vector((0, 0, -1)), 0.5)[0]
            if top is not None:
                profile.append((r + MANTLE_EASE, top.z + MANTLE_EASE))
        profile.append((max(r for r, _ in profile) + 0.012, 0.9))
        line = over(profile)
        along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
        facing = 0.5 + 0.5 * math.cos(a)  # 1 at the front, 0 at the back
        length = MANTLE_BACK + (MANTLE_FRONT - MANTLE_BACK) * facing ** 1.5 + 0.02 * abs(dx) + 0.010 * wave(a, 1.9)
        s = np.linspace(0, length, MANTLE_ROWS)
        columns.append([(start, np.array([dx, dy, 0])), np.interp(s, along, line[:, 0]), np.interp(s, along, line[:, 1])])
    reach, height = np.array([c[1] for c in columns]), np.array([c[2] for c in columns])
    for _ in range(3):  # the threads are one cloth: even them out sideways, never inwards
        reach = np.maximum(reach, (np.roll(reach, 1, 0) + 2 * reach + np.roll(reach, -1, 0)) / 4)
        height = np.maximum(height, (np.roll(height, 1, 0) + 2 * height + np.roll(height, -1, 0)) / 4)
    verts = []
    for r in range(MANTLE_ROWS):
        for c, ((start, away), _, _) in enumerate(columns):
            a = around(c, MANTLE_COLUMNS)[0]
            fold = 0.012 * max(0, r / (MANTLE_ROWS - 1) - 0.3) * (1 + math.sin(9 * a + wave(a, 0.8)))
            verts.append([start[0], start[1], 0] + away * (reach[c, r] + fold) + np.array([0, 0, height[c, r]]))
    return np.array(verts), grid(MANTLE_ROWS, MANTLE_COLUMNS)


def mantle(scene, body, under):
    chest = collider(scene, "chest", [body[n] for n in ("f_loose_tunic", "f_sleeves", "f_hands")] + [under], 0.010)
    chest.data.calc_loop_triangles()
    v, f = mantle_rest(under, (positions(chest), [t.vertices[:] for t in chest.data.loop_triangles]))
    o = new_object(scene, "mantle", v, f)
    bpy.data.meshes.remove(chest.data)
    return o


# ---------- edges, cord and the whole robe ----------


def turned_edge(v, f, columns, middle, thick=0.010, deep=0.035):
    """A tube's last row turned in and up, so a thick wool edge shows instead of a sheet of paper."""
    last, above = v[-columns:], v[-2 * columns:-columns]
    way = np.array(middle)[None, :] - last[:, :2]
    way = way / np.linalg.norm(way, axis=1, keepdims=True) * thick
    under = last + np.c_[way, np.full(columns, 0.002)]
    up = above - last
    inside = under + up / np.linalg.norm(up, axis=1, keepdims=True) * deep + np.c_[way * 0.2, np.zeros(columns)]
    v = np.vstack([v, under, inside])
    return v, grid(len(v) // columns, columns)


def fringe(v, f, columns, edge_row):
    """Torn threads: a few uneven teeth of cloth hanging off the hem."""
    v, f, at = list(v), list(f), edge_row * columns
    for c in range(columns):
        a = around(c, columns)[0]
        long = 0.003 + 0.034 * max(0, 0.45 * math.sin(23 * a + 1.7 * math.sin(7 * a)) + 0.55 * wave(3 * a, 3.7)) ** 0.8
        p, q = v[at + c], v[at + (c + 1) % columns]
        lean = 0.5 + 0.3 * math.sin(17 * a)
        v.append(p * (1 - lean) + q * lean - np.array([0, 0, long]))
        f.append((at + c, len(v) - 1, at + (c + 1) % columns))
    return np.array(v), f


CORD_R = 0.0085
CORD_SIDES, CORD_STEPS = 5, 30
KNOT = 0.62  # where it's tied: this far round from the front towards her left


def rope(path, radius, closed=False):
    """A tube along a path, `radius` one number or one per point."""
    path = np.asarray(path, float)
    n = len(path)
    radius = np.broadcast_to(radius, n)
    ahead = np.roll(path, -1, 0) - np.roll(path, 1, 0) if closed else np.gradient(path, axis=0)
    ahead /= np.linalg.norm(ahead, axis=1, keepdims=True)
    side = np.cross(ahead, [0.05, 0.1, 1.0] if abs(ahead[0][2]) < 0.8 else [1.0, 0.2, 0.0])
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    up = np.cross(side, ahead)
    v = [path[i] + radius[i] * (side[i] * math.cos(b) + up[i] * math.sin(b))
         for i in range(n) for b in 2 * np.pi * np.arange(CORD_SIDES) / CORD_SIDES]
    f = []
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        for k in range(CORD_SIDES):
            m = (k + 1) % CORD_SIDES
            f.append((i * CORD_SIDES + k, i * CORD_SIDES + m, j * CORD_SIDES + m, j * CORD_SIDES + k))
    if not closed:
        f += [tuple(range(CORD_SIDES))[::-1], tuple((n - 1) * CORD_SIDES + k for k in range(CORD_SIDES))]
    return np.array(v), f


def merge(pieces):
    verts, faces, start = [], [], 0
    for v, f in pieces:
        verts.append(v)
        faces += [tuple(int(i) + start for i in x) for x in f]
        start += len(v)
    return np.vstack(verts), faces


def triangles_of(f):
    return np.array([(x[0], x[k], x[k + 1]) for x in f for k in range(1, len(x) - 1)])


def cord(cloth):
    """Twice round her waist, one knot off centre, two tails down the front of the skirt."""
    skin = tree(*cloth)

    def rest_on(a, z, lift):
        away = Vector((math.sin(a), -math.cos(a), 0))
        centre = Vector((WAIST[0], WAIST[1], z))
        hit = skin.ray_cast(centre + away * 0.5, -away, 0.5)[0]
        return np.array(hit) + np.array(away) * lift

    def loop(height, dip, phase):
        r = [np.linalg.norm((rest_on(2 * math.pi * i / CORD_STEPS, height, CORD_R * 0.7) - [*WAIST, height])[:2]) for i in range(CORD_STEPS)]
        r = np.maximum(r, (np.roll(r, 1) + np.roll(r, -1)) / 2)
        out = []
        for i in range(CORD_STEPS):
            a = 2 * math.pi * i / CORD_STEPS
            out.append((WAIST[0] + math.sin(a) * r[i], WAIST[1] - math.cos(a) * r[i], height + dip * math.cos(a - phase)))
        return rope(out, CORD_R, closed=True)

    pieces = [loop(1.058, -0.008, 0.4), loop(1.038, -0.010, 0.7)]
    knot = rest_on(KNOT, 1.043, CORD_R * 1.9)
    across = np.array([math.cos(KNOT), math.sin(KNOT), 0])
    bend = [knot + across * 0.019 * math.cos(b) + np.array([0, 0, 0.015 * math.sin(b)]) for b in np.linspace(0, 2 * np.pi, 7)[:-1]]
    pieces.append(rope(bend, CORD_R * 1.25, closed=True))
    for turn, bottom, swing in ((-0.05, 0.70, 0.5), (0.07, 0.77, -0.4)):
        heights = np.linspace(1.03, bottom, 8)
        line = [rest_on(KNOT + turn * (0.4 + i / 7) + 0.012 * math.sin(i + swing), z, CORD_R * 1.05) for i, z in enumerate(heights)]
        size = np.full(8, CORD_R * 0.9)
        size[-2], size[-1] = CORD_R * 1.8, CORD_R * 1.5
        pieces.append(rope(line, size))
    return merge(pieces)


def armholes(v, t, w):
    """The bodice's cut edges round the arms, turned in."""
    n = normals(v, t)
    v, w, faces, new = list(v), list(w), [tuple(x) for x in t], {}
    for a, b in border(t):
        if min(v[a][2], v[b][2]) < 1.12 or max(abs(v[a][0]), abs(v[b][0])) < 0.13:
            continue  # the bottom, and the neck
        for i in (a, b):
            if i not in new:
                new[i] = len(v)
                v.append(v[i] - n[i] * 0.016)
                w.append(w[i])
        faces.append((b, a, new[a], new[b]))
    return np.array(v), faces, np.array(w)


def build(scene, body, tunic, pose):
    """{piece: object} in her idle pose, and the bodice's own weights (they come with the tunic it's cut from)."""
    bv, bt, bw = bodice(tunic, pose)
    top = mantle(scene, body, (bv, bt))
    v, f = turned_edge(positions(top), None, MANTLE_COLUMNS, NECK_BACK[:2])
    top = new_object(scene, "mantle", v, f)
    low = skirt(scene, body)
    sv = positions(low)
    sv, sf = turned_edge(sv, None, SKIRT_COLUMNS, HEM_CENTRE)
    sv, sf = fringe(sv, sf, SKIRT_COLUMNS, SKIRT_ROWS - 1)
    skin = np.vstack([bv, sv]), np.vstack([bt, triangles_of(sf) + len(bv)])
    tie = new_object(scene, "cord", *cord(skin))
    bv, bf, bw = armholes(bv, bt, bw)
    return {"skirt": new_object(scene, "skirt", sv, sf), "bodice": new_object(scene, "bodice", bv, bf), "mantle": top, "cord": tie}, bw
