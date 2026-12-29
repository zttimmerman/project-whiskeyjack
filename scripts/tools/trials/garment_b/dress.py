"""Garment trial, route B: puts the over-robe on Keeper Idrenna inside the shared-body build (scripts/shared_body/build.py).

`dress(parts, src, poses)` replaces the placeholder parts gb_robe, gb_mantle and gb_cord with the garment (shape.py,
weights.py), drops what it covers, and paints it. Set GARMENT_B_DUMP=<file.npz> to also save the shape in her idle pose,
to compare with the live one.
"""
import math
import os

import bpy
import numpy as np

import build
import catalog
import measure
import meshkit as mk
import paint
from garment_b import shape, weights

ROBE, MANTLE, CORD = "gb_robe", "gb_mantle", "gb_cord"
TUNIC_KEPT = 0.115  # metres from the middle, in the rest pose: only the tunic's sleeves still show
TUNIC_TUCK = (0.180, 0.215, 0.008)  # up to here it's pressed under the robe, past there it's free
BOOT_KEPT = 0.42  # the boots' tops are always under the robe
ISLAND = 1.5  # keeps UV pieces apart
ABOVE_ZERO = 10.0

ROBE_DYE = np.array([0.275, 0.213, 0.163])  # Barrow Oak, as old brown wool
MANTLE_DYE = np.array([0.178, 0.156, 0.142])  # Peat Black
CORD_DYE = np.array([0.40, 0.335, 0.25])  # Barrow Oak, bleached hemp
MUD = np.array([0.128, 0.106, 0.085])
# (round from the front in radians, height, half width, half height, tilt, dye)
PATCHES = (
    (-0.52, 0.565, 0.055, 0.065, 0.10, np.array([0.205, 0.175, 0.150])),
    (2.55, 0.74, 0.062, 0.050, -0.14, np.array([0.325, 0.265, 0.200])),
)


def fold_depth(v, rows, columns):
    """How far each point of a tube stands out from (+) or in from (-) its neighbours round the garment, in metres."""
    r = np.linalg.norm(v[:rows * columns, :2] - v[:rows * columns, :2].mean(axis=0), axis=1).reshape(rows, columns)
    near = sum(np.roll(r, k, axis=1) for k in range(-3, 4)) / 7
    stands = r - near
    for _ in range(4):  # a fold runs the length of the cloth, so its light does too
        up, down = np.vstack([stands[:1], stands[:-1]]), np.vstack([stands[1:], stands[-1:]])
        stands = (up + 2 * stands + down) / 4
    out = np.zeros(len(v))
    out[:rows * columns] = stands.ravel()
    return out


def corners(o, faces, uv, info, closed=None):
    """Write the 'src' UVs and the paint's own data. `uv(face)` gives (n, 2), `info` (vertices, 3) or the same per face."""
    me = o.data
    spots, values = np.zeros((len(me.loops), 2)), np.zeros((len(me.loops), 3))
    for p, f in zip(me.polygons, faces):
        loops = list(p.loop_indices)
        spots[loops], values[loops] = uv(f), info(f) if callable(info) else info[list(f)]
        if closed:  # an angle that runs past the back seam keeps counting
            values[loops, 0] = values[loops[0], 0] + (values[loops, 0] - values[loops[0], 0] + math.pi) % (2 * math.pi) - math.pi
    me.uv_layers.new(name="src").data.foreach_set("uv", spots.ravel())
    # Moved up, because the bake cuts anything below zero
    me.attributes.new("quilt", "FLOAT_VECTOR", "CORNER").data.foreach_set("vector", (values + ABOVE_ZERO).ravel())


def angles(v, middle=shape.WAIST):
    return np.arctan2(v[:, 0] - middle[0], -(v[:, 1] - middle[1]))


def unrolled(a, height, radius, island):
    def uv(f):
        first = a[f[0]]
        near = [first + (a[i] - first + math.pi) % (2 * math.pi) - math.pi for i in f]
        return [(x * radius, height[i] + island(f)) for x, i in zip(near, f)]
    return uv


def finish(name, old, v, faces, w, names, uv, info, closed=False):
    """Replace the placeholder part with a piece of the garment, in the rest pose."""
    bpy.data.objects.remove(old)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, x)) for x in v], [], [tuple(map(int, f)) for f in faces])
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    corners(o, faces, uv, info, closed)
    mk.set_weights(o, names, w)
    me.update()
    return o


def dress(parts, src, poses):
    if ROBE not in parts:
        return
    register()
    names, idle = src.names, poses["idle"][0]
    rest = {n: (mk.positions(o), mk.triangles(o), mk.weights(o, names)) for n, o in parts.items() if not n.startswith("gb_")}
    body = {n: (mk.deform(v, w, idle), t) for n, (v, t, w) in rest.items()}
    made, cloth_weights = shape.build(bpy.context.scene, body, rest["f_loose_tunic"], lambda v, w: mk.deform(v, w, idle))
    pieces = {k: (shape.positions(o), [tuple(p.vertices) for p in o.data.polygons]) for k, o in made.items()}
    for o in made.values():
        bpy.data.meshes.remove(o.data)
    if os.environ.get("GARMENT_B_DUMP"):
        np.savez(os.environ["GARMENT_B_DUMP"], **{k: v for k, (v, _) in pieces.items()})
    count = len(body["f_loose_tunic"][0])
    under = (np.vstack([body["f_loose_tunic"][0], body["f_sleeves"][0]]),
             np.vstack([body["f_loose_tunic"][1], body["f_sleeves"][1] + count]),
             np.vstack([rest["f_loose_tunic"][2], rest["f_sleeves"][2]]))
    w = weights.weigh(pieces, cloth_weights, under, names)
    back = {k: weights.unpose(v, w[k], idle) for k, (v, _) in pieces.items()}
    parts[ROBE] = robe(parts[ROBE], pieces, back, w, names)
    parts[MANTLE] = mantle(parts[MANTLE], pieces["mantle"], back["mantle"], w["mantle"], names)
    parts[CORD] = cord(parts[CORD], pieces["cord"], back["cord"], w["cord"], names)
    drop_covered(parts)
    mk.tuck(parts["f_loose_tunic"], parts[ROBE], names, lambda p: abs(p[0]), *TUNIC_TUCK)


def robe(old, pieces, back, w, names):
    """Skirt and bodice as one part."""
    (sv, sf), (bv, bf) = pieces["skirt"], pieces["bodice"]
    outer, tube = shape.SKIRT_ROWS * shape.SKIRT_COLUMNS, (shape.SKIRT_ROWS + 2) * shape.SKIRT_COLUMNS
    # By column, not by direction: a deep fold's sides point straight at her and would get no room in the texture
    index = np.arange(len(sv))
    sa = 2 * np.pi * ((index % shape.SKIRT_COLUMNS) + 0.5 * (index >= tube)) / shape.SKIRT_COLUMNS
    ba = angles(bv)
    height = sv[:, 2].copy()
    skirt_uv = unrolled(sa, height, 0.26, lambda f: 0 if max(f) < outer else -ISLAND if max(f) < tube else -2 * ISLAND)
    bodice_uv = unrolled(ba, bv[:, 2], 0.16, lambda f: ISLAND)
    count, faces = len(sv), [tuple(f) for f in sf] + [tuple(i + len(sv) for i in f) for f in bf]
    depth = np.r_[fold_depth(sv, shape.SKIRT_ROWS, shape.SKIRT_COLUMNS), np.zeros(len(bv))]
    depth[outer:tube] = -0.02  # the turned-in edge is in shadow
    info = np.c_[np.r_[sa, ba], np.r_[sv[:, 2], bv[:, 2]], depth]

    def uv(f):
        return skirt_uv(f) if f[0] < count else bodice_uv(tuple(i - count for i in f))

    return finish(ROBE, old, np.vstack([back["skirt"], back["bodice"]]), faces, np.vstack([w["skirt"], w["bodice"]]), names, uv, info, True)


def mantle(old, piece, back, w, names):
    v, faces = piece
    rows, columns = shape.MANTLE_ROWS, shape.MANTLE_COLUMNS
    row = np.arange(len(v)) // columns
    a = 2 * np.pi * (np.arange(len(v)) % columns) / columns
    reach = 0.12 + 0.034 * row
    # Down the piece: 0 at her neck, 1 at its edge, -1 inside
    info = np.c_[a, v[:, 2], np.where(row >= rows, -1, row / (rows - 1))]

    def uv(f):
        far = ISLAND if max(row[list(f)]) >= rows else 0
        return [(math.sin(a[i]) * reach[i] + far, -math.cos(a[i]) * reach[i]) for i in f]

    return finish(MANTLE, old, back, faces, w, names, uv, info, True)


def cord(old, piece, back, w, names):
    v, faces = piece
    n = shape.CORD_SIDES
    ring, k = np.arange(len(v)) // n, np.arange(len(v)) % n

    def place(f):  # (ring, place round it), counting on where a face closes a loop or a turn
        first, closes = ring[f[0]], len(f) == 4 and max(k[list(f)]) == n - 1
        return [(ring[i] if 0 <= ring[i] - first < 2 else first + 1, n if closes and k[i] == 0 else k[i]) for i in f]

    def uv(f):
        return [(r * 0.025, turn * 0.011) for r, turn in place(f)]

    def twist(f):  # the strands run along it
        return [(r, turn / n, 0) for r, turn in place(f)]

    return finish(CORD, old, back, faces, w, names, uv, twist)


def drop_covered(parts):
    """What the robe always hides: the trousers, the tunic but for its sleeves, and the boots' tops."""
    mk.keep_faces(parts["f_loose_trousers"], [False] * len(parts["f_loose_trousers"].data.polygons))
    o = parts["f_loose_tunic"]
    v = mk.positions(o)
    mk.keep_faces(o, [min(abs(v[i][0]) for i in p.vertices) > TUNIC_KEPT for p in o.data.polygons])
    mk.cut(parts["f_boots"], [((0, 0, BOOT_KEPT), (0, 0, 1))])


# ---------- paint ----------


def wool(dye, noise):
    """Heavy, uneven cloth: broad wear, fine nap, and a weave that only shows close up."""
    broad = 1 + np.clip((noise[:, 0] - 0.5) * 0.9, -0.2, 0.2)
    nap = 1 + (noise[:, 1] - 0.5) * 0.35 + (noise[:, 2] - 0.5) * 0.30
    return dye[None, :] * (broad * nap)[:, None]


def paint_robe(noise, info):
    a, z, depth = info.T
    px = wool(ROBE_DYE, noise)
    for at, height, half_w, half_h, tilt, dye in PATCHES:
        x = ((a - at + np.pi) % (2 * np.pi) - np.pi) * 0.26
        y = z - height
        x, y = x * math.cos(tilt) + y * math.sin(tilt), y * math.cos(tilt) - x * math.sin(tilt)
        x, y = x + 0.006 * np.sin(y * 70), y + 0.005 * np.sin(x * 80)
        inside = np.maximum(np.abs(x) - half_w, np.abs(y) - half_h)  # metres outside its edge
        on = inside < 0
        px[on] = wool(dye, noise[on])
        px *= (1 - 0.45 * np.clip(1 - np.abs(inside) / 0.005, 0, 1))[:, None]
        stitch = (np.abs(inside + 0.010) < 0.0028) & (np.sin((x + y) * 330) > 0.0)
        px[stitch] = CORD_DYE * 0.85
    px *= np.clip(1 + depth * 15, 0.62, 1.22)[:, None]  # light on the folds, dark between them
    seam = np.clip(1 - np.abs((a + 0.10) * 0.26 + 0.004 * np.sin(z * 30)) / 0.006, 0, 1) * (z < 1.03)
    px *= (1 - 0.45 * seam)[:, None]  # where the front laps over
    px *= (1 - 0.40 * np.exp(-((z - 1.045) / 0.030) ** 2))[:, None]  # under the cord
    px *= (1 - 0.40 * paint.smooth(z, 1.22, 1.36))[:, None]  # under the shoulder layer
    top = 0.44 + 0.07 * np.sin(3 * a + 0.8) + 0.05 * np.sin(7 * a) + 0.22 * (noise[:, 0] - 0.5) + 0.10 * (noise[:, 1] - 0.5)
    mud = (1 - paint.smooth(z, top - 0.16, top)) * 0.88
    return px * (1 - mud[:, None]) + MUD * (0.8 + 0.5 * noise[:, 2:3]) * mud[:, None]


def paint_mantle(noise, info):
    a, _, down = info.T
    px = wool(MANTLE_DYE, noise)
    px *= np.where(down < 0, 0.5, 0.80 + 0.32 * paint.smooth(down, 0.0, 0.6))[:, None]
    hem = np.clip(1 - np.abs(down - 0.90) / 0.02, 0, 1) * (np.sin(a * 85) > -0.2)
    return px * (1 - 0.35 * hem[:, None])


def paint_cord(noise, info):
    along, turn, _ = info.T
    strand = 0.72 + 0.38 * np.abs(np.sin(np.pi * (along * 1.5 + turn * 2)))
    return CORD_DYE[None, :] * (strand * (0.8 + 0.4 * noise[:, 1]))[:, None]


PAINTERS = {ROBE: paint_robe, MANTLE: paint_mantle, CORD: paint_cord}


def register():
    """Teach the shared build about the garment's parts, without changing how any other part is handled."""
    measure.LAYERS.update({ROBE: measure.OUTER, MANTLE: measure.TOP, CORD: measure.TOP})
    build.VISIBILITY_FRAMES["walk"] = [1, 3, 5, 7, 9, 11]

    def hide_others(parts, names, poses):
        stand_ins = {o.name: mk.copy(o, o.name + "_cover") for o in parts if o.name in PAINTERS}
        counts = hide([stand_ins.get(o.name, o) for o in parts], names, poses)
        for o in stand_ins.values():
            counts.pop(o.name)
            bpy.data.objects.remove(o)
        return counts

    everyone, coordinates, hide = paint.paint, paint.quilt_coordinates, build.hide_covered

    def painted(name, spec, px, noise, where, quilt):
        if name in PAINTERS:
            return PAINTERS[name](noise, quilt - ABOVE_ZERO)
        out = everyone(name, spec, px, noise, where, quilt)
        if name == "f_loose_tunic":  # what's left of it is under the arm, in the shoulder layer's shadow
            out = out * (0.55 + 0.45 * paint.smooth(np.abs(where[:, 0]), 0.20, 0.29))[:, None]
        return out

    paint.paint = painted
    # The garment is made at its final size. Taking faces out of it, or collapsing edges over its UV seams, leaves
    # specks of other parts' colours, so it only hides what's under it
    reduce = mk.decimate
    build.hide_covered = hide_others
    mk.decimate = lambda o, ratio: None if o.name in PAINTERS else reduce(o, ratio)
    paint.quilt_coordinates = lambda o: None if o.name in PAINTERS else coordinates(o)
