"""The hero's gear: build his body, or one piece he can put on, on the shared skeleton. scripts/pipeline.py runs this as the
clean stage of a brief with `source: gear`:

    blender -b --factory-startup -P scripts/gear/build_gear.py -- --params <json> --poses <json> --output <glb> --report <json>

It uses the shared body's own steps (scripts/shared_body/). What's different is that nothing is fitted to the clothes it
happens to be worn with, only to the body and to shared lines:

- the neck: a flat neckline lies just off his neck and moves with it. A standing collar has no room there, so a slimmer neck
  that keeps inside the pack's own collar and hood stands in for his (gear_catalog.STAND_INS)
- the belt line: a chest piece lies inside the belt, and moves with it there
- the waistband: his own waist is inside the trousers' top
- the knee: trousers follow his leg from the knee down to one clean hem, which every pair of boots covers
- the elbow: his upper arms end as the sleeves' own shape, so sleeve, cuff and bare arm agree

Beside the report it leaves parts.blend, the finished piece with its layers still apart, for check_gear.py.
"""
import argparse
import json
import sys
import traceback
from dataclasses import dataclass
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "scripts" / "shared_body"), str(ROOT / "scripts")]
import bakekit as bk  # noqa: E402
import build  # noqa: E402
import catalog  # noqa: E402
import cloth  # noqa: E402
import gear_catalog as G  # noqa: E402
import hair  # noqa: E402
import measure  # noqa: E402
import meshkit as mk  # noqa: E402
import paint  # noqa: E402
import skin  # noqa: E402

BELT_PIECES = (1408, 112)  # triangles of the tunic's belt and its buckle in the pack
# The skin an open collar shows: this far round the neck's middle, and down to a line that's low in front and high behind
NECK_RADIUS, NECK_AXIS, NECK_LINE = 0.125, (0.0, 0.03), ((-0.09, 0.06), (1.455, 1.53))
CHIN, JAW = 1.565, 1.605  # above the first it's his head; a neckline lies off the neck up to the second
ARM_BLEND = (0.30, 0.45)  # his upper arm takes the sleeves' shape from here to here (metres from the middle)
ARM_END = 0.485  # past the red shade the pack paints where a sleeve would end
NECKLINE = (1.35, 1.46)  # a chest piece moves with his neck and stays off it above the second height, near the neck only:
NECK_NEAR = (0.08, 0.18)  # wholly this close to the neck's middle, not at all this far (metres)
NECK_OFF = 0.007  # how far off the skin it stays
WAISTBAND = (1.06, 1.20)  # his waist is inside the trousers' top below the first, his own past the second
SHIN, WRIST, SHOULDER = 0.47, 0.79, 0.19
FINGERS = 0.0015  # metres off the pack's own bare fingers, after reducing
BELT_THICK, BELT_EDGE, BELT_FADE = 0.008, 0.008, 0.12  # a chest piece keeps this far under the belt's face (its edges are round), and moves as it likes again this far past it
BELT_FLARE = 1.2  # and it may widen by this much for each metre above or below the belt
# The body, this much thinner, stands in for whatever is worn when a piece's hidden faces are dropped. His shoulders are wider
# than the clothes, and his hands and feet too thin to make thinner, so there's none of it there: it hid parts that show
CORE, CORE_SHOULDER, CORE_HAND, CORE_FOOT = 0.03, (0.13, 0.30), 0.72, 0.12  # metres from the middle, and up from the floor


def only(o, keep):
    mk.keep_faces(o, keep)
    return o


def centres(o):
    return mk.positions(o)[mk.triangles(o)].mean(axis=1)


@dataclass
class Lines:
    """The body as pieces are fitted to it. An `_at` is mk.nearest_weights of a surface; the rest are surfaces to cast at."""
    neck_at: object
    neck: object
    leg_at: object
    leg: object
    leg_points: np.ndarray
    arm: object
    waistband: object  # the trousers his own waist is inside
    belt: object = None  # BeltLine


# ---------- the body ----------


def nude(src):
    """({part: object}: his head with the neck, the rest of his body, and the arms from the elbow (the sleeves' own shape);
    the Lines pieces are fitted to)."""
    whole = src.take("head")
    whole.name = "whole"
    sleeves, trousers = src.take("ranger_sleeves"), src.take("ranger_trousers")
    elbows(whole, sleeves)
    leg_at, leg, leg_points = mk.nearest_weights(whole, src.names), mk.tree(whole), mk.positions(whole)
    in_waistband(whole, trousers, src.names)
    v = centres(whole)
    top = (v[:, 2] > CHIN) | ((v[:, 2] > np.interp(v[:, 1], *NECK_LINE)) & (np.hypot(v[:, 0], v[:, 1] - NECK_AXIS[1]) < NECK_RADIUS))
    # before the cut, so that a neckline finds skin on both sides of it
    neck = only(mk.copy(whole, "neck"), v[:, 2] < JAW)
    neck_at, neck_skin = mk.nearest_weights(neck, src.names), mk.tree(neck)
    parts = {"head": only(mk.copy(whole, "head"), top), "bare_body": only(mk.copy(whole, "bare_body"), ~top & (np.abs(v[:, 0]) < ARM_END))}
    trousers.hide_render, trousers.name = True, "waistband"
    for o in (whole, sleeves, neck):
        bpy.data.objects.remove(o)
    for name in ("bare_arms", "hair_parted", "eyes"):
        parts[name] = src.take(name)
    parts["bare_arms"] = only(parts["bare_arms"], np.abs(centres(parts["bare_arms"])[:, 0]) > ARM_END - 0.02)
    return parts, Lines(neck_at, neck_skin, leg_at, leg, leg_points, mk.tree(parts["bare_arms"]), trousers)


def in_waistband(o, trousers, names):
    mk.tuck(o, trousers, names, lambda p: p[2] if p[2] > 0.95 and abs(p[0]) < 0.25 else 9, *WAISTBAND)


def elbows(o, sleeves):
    v, bvh = mk.positions(o), mk.tree(sleeves)
    for i, p in enumerate(v):
        share = float(cloth.smooth(abs(p[0]), *ARM_BLEND)) if p[2] > 1.2 else 0
        if share:
            v[i] = p + (np.array(bvh.find_nearest(Vector(p))[0]) - p) * share
    mk.set_positions(o, v)


def off_neck(o, lines, names):
    """Lay a neckline round his neck, which stays as it is: the cloth near it moves as the skin under it does."""
    v, w, nearest, neck = mk.positions(o), mk.weights(o, names), lines.neck_at, lines.neck
    for i, p in enumerate(v):
        away = np.hypot(p[0], p[1] - NECK_AXIS[1])
        share = float(cloth.smooth(p[2], *NECKLINE)) * (1 - float(cloth.smooth(away, *NECK_NEAR)))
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
        column = (z > COLUMN[0]) & (np.hypot(at[:, 0], at[:, 1] - NECK_AXIS[1]) < COLUMN[1])
        return np.where(z > CHIN, "head", np.where(column, "neck", "throat"))
    if name == "bare_arms":  # the fingers a fingerless glove leaves bare; the rest of the hand is the glove's own shape
        bare = [fingers.find_nearest(Vector(p))[3] < FINGERS for p in at]
        return np.where(bare, "fingers", np.where(x > WRIST, "hands", "forearms"))
    return np.select([(x > SHOULDER) & (z > 1.25), z > 1.0, z > SHIN], ["upper_arms", "torso", "legs"], "feet")


def collar_neck(src, head):
    """His head and neck with the neck kept inside the pack's standing collar and hood, exactly as the one-mesh hero's is."""
    slim, vest, hood = mk.copy(head, "collar_neck"), src.take("ranger_vest"), src.take("ranger_collar")
    lowered(hood, src.names)
    for collar in (vest, hood):
        mk.tuck_neck(slim, collar, src.names, build.NECK_FULL, build.NECK_NONE)
    return slim


def moved_faces(a, b, names):
    """The faces with a corner that differs between two copies of a mesh, in place or in weight."""
    differs = (np.abs(mk.positions(a) - mk.positions(b)).max(axis=1) > 1e-6) | (np.abs(mk.weights(a, names) - mk.weights(b, names)).max(axis=1) > 1e-6)
    return differs[mk.triangles(a)].any(axis=1)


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


CHEST_BUCKLE = 200  # faces: the straps painted on the vest have one modelled buckle, in pieces smaller than this
SLEEVE_RIM, TAB_TOP = 0.345, 1.54  # the tunic's short sleeves end just past this, where their tabs grow out; the tabs reach above the second
CUFF_INNER = 0.24  # the tunic's cuffs start here, well under its short sleeves
CUFF_TUCK = (0.27, 0.32)
KNEE, HEM = (0.66, 0.54), 0.432  # trousers take the leg's own shape between these heights, and end at the last
LEG_EASE = ((0.45, 0.53), (0.005, 0.013))  # by height, how far off the leg they hang there: tight where boots go over them
COLUMN = (1.5, 0.085)  # `neck` is above this height and this near its middle: all of it a standing collar leaves; the rest is `throat`
BOOT_TOP, BOOT_OFF = (0.385, 0.425), 0.007  # a low boot closes in between these heights, to this far off the leg
SMOOTHINGS = 6
SECOND_NECK = 200  # triangles of the body's budget kept for its stand-in neck, which is copied after reducing


def gear(src, slot, wanted, lines):
    """{part: object} of one piece, fitted to the shared lines. Nothing here looks at another piece."""
    parts = {}
    for part in wanted:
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
        drop_tabs(parts["peasant_tunic"])
    if "peasant_cuffs" in parts:
        cuffs = parts["peasant_cuffs"]
        only(cuffs, np.abs(centres(cuffs)[:, 0]) > CUFF_INNER)
        even_weights(cuffs, src.names)
    if "ranger_collar" in parts:
        lowered(parts["ranger_collar"], src.names)
    if "ranger_vest" in parts:
        mk.drop_small_pieces(parts["ranger_vest"], CHEST_BUCKLE)
    if slot == "legs":
        for o in parts.values():
            follow_leg(o, lines.leg_at)
    if "peasant_boots" in parts:
        close_tops(parts["peasant_boots"], lines)
    return parts


def lowered(hood, names):
    """The hood cut down to a collar that rests on the shoulders, as on the one-mesh hero (build.assemble)."""
    mk.cut(hood, [build.COLLAR_CUT])
    mk.move_weight(hood, names, "Head", "neck_01", build.COLLAR_FROM_HEAD / 2)
    mk.move_weight(hood, names, "Head", "spine_03", build.COLLAR_FROM_HEAD / (2 - build.COLLAR_FROM_HEAD))


def drop_tabs(o):
    """Take off the tabs over the tunic's sleeves: strips that stand off the cloth and swing out when he rolls. Each grows out
    of a sleeve's rim, so with the rims left out it's a loose piece. The rim's own corners go to whichever is nearer."""
    x, edges = np.abs(mk.positions(o)[:, 0]), [e.vertices[:] for e in o.data.edges]
    beside = [[] for _ in x]
    for a, b in edges:
        beside[a].append(b)
        beside[b].append(a)
    label = np.full(len(x), -1)
    for start in np.flatnonzero(x < SLEEVE_RIM):
        if label[start] < 0:
            label[start], queue = start, [start]
            while queue:
                for k in beside[queue.pop()]:
                    if label[k] < 0 and x[k] < SLEEVE_RIM:
                        label[k] = start
                        queue.append(k)
    # A sleeve's folded-in lining is loose there too, but only the tabs reach this high
    found, high = label >= 0, mk.positions(o)[:, 2] > TAB_TOP
    strips = set(label[found & high]) - {np.bincount(label[found]).argmax()}
    tab = np.where(found, np.isin(label, list(strips)), -1).astype(int)
    while (tab < 0).any():
        near = {i: 0 if any(tab[k] == 0 for k in beside[i]) else 1 for i in np.flatnonzero(tab < 0) if any(tab[k] >= 0 for k in beside[i])}
        if not near:
            break
        for i, which in near.items():
            tab[i] = which
    gone = (tab == 1)[mk.triangles(o)].any(axis=1)
    only(o, ~gone)
    return int(gone.sum())


def even_weights(o, names):
    """Spread each vertex's weights among its neighbours', so no edge takes a whole joint's turn."""
    w, n = mk.weights(o, names), len(o.data.vertices)
    e = np.array([x.vertices[:] for x in o.data.edges])
    count = np.bincount(e.ravel(), minlength=n)[:, None]
    for _ in range(SMOOTHINGS):
        around = np.zeros_like(w)
        np.add.at(around, e[:, 0], w[e[:, 1]])
        np.add.at(around, e[:, 1], w[e[:, 0]])
        w = (w + around / np.maximum(count, 1)) / 2
    mk.set_weights(o, names, w)


def follow_leg(o, leg):
    """From the knee down the trousers hang close to the leg, down to one level hem. They keep the artist's weights: with the
    skin's own, the cloth behind a bent knee turned inside out."""
    v = mk.positions(o)
    for i, p in enumerate(v):
        share = 1 - float(cloth.smooth(p[2], KNEE[1], KNEE[0]))
        if share <= 0:
            continue
        hit, normal = leg(p)[:2]
        v[i] = p + (hit + normal * np.interp(p[2], *LEG_EASE) - p) * share
    mk.set_positions(o, v)
    mk.cut(o, [((0, 0, HEM), (0, 0, -1))])


def draw_in(o, chosen, axis, core, off, share):
    """Move the `chosen` rim of a piece, level, until its inside stands `off` the `core` surface round `axis` (x, y)."""
    v = mk.positions(o)
    turn, away = np.arctan2(v[:, 0] - axis[0], v[:, 1] - axis[1]), np.hypot(v[:, 0] - axis[0], v[:, 1] - axis[1])
    out = v.copy()
    for i in np.flatnonzero(chosen):
        beside = chosen & (np.abs((turn - turn[i] + np.pi) % (2 * np.pi) - np.pi) < 0.25)
        way = np.array([np.sin(turn[i]), np.cos(turn[i]), 0])
        reach = core.ray_cast(Vector((*axis, v[i, 2])), Vector(way), 0.2)[3]
        if reach is not None:
            wanted = reach + off + away[i] - away[beside].min()
            out[i] = v[i] + way * (min(wanted, away[i] + 0.02) - away[i]) * share(v[i])
    mk.set_positions(o, out)


def close_tops(o, lines):
    """A low boot's top drawn in round the trousers, on each leg."""
    v, legs = mk.positions(o), lines.leg_points
    for side in (-1, 1):
        at = legs[(legs[:, 0] * side > 0) & (np.abs(legs[:, 2] - BOOT_TOP[1]) < 0.03)][:, :2]
        axis = (at.min(axis=0) + at.max(axis=0)) / 2
        chosen = (v[:, 0] * side > 0) & (v[:, 2] > BOOT_TOP[0])
        draw_in(o, chosen, axis, lines.leg, BOOT_OFF, lambda p: float(cloth.smooth(p[2], *BOOT_TOP)))


def off_arm(o, arm, clearance=0.009):
    """The cuffs' ends keep off his bare forearms."""
    v = mk.positions(o)
    for i, p in enumerate(v):
        hit, normal, _, away = arm.find_nearest(Vector(p))
        if hit is not None and away < 0.03 and (gap := (Vector(p) - hit).dot(normal)) < clearance:
            v[i] = p + np.array(normal) * (clearance - gap)
    mk.set_positions(o, v)


def seat(src, slot, parts, lines):
    """Onto the shared lines; again after reducing, which moves the surfaces a little. Returns how far the belt line moved each (cm)."""
    moved = {}
    if slot == "chest":
        for part in ("ranger_vest", "peasant_tunic"):
            if part in parts:
                moved[part] = lines.belt.seat(parts[part], src.names)
        if "peasant_tunic" in parts:
            off_neck(parts["peasant_tunic"], lines, src.names)
    build.seat_sleeves(parts, src.names)
    if "peasant_cuffs" in parts:
        mk.tuck(parts["peasant_cuffs"], parts["peasant_tunic"], src.names, lambda p: abs(p[0]), *CUFF_TUCK)
        off_arm(parts["peasant_cuffs"], lines.arm)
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


def atlas(src, parts, recipe, size, path, px_per_m, face=None):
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
                    size * build.SUPERSAMPLE, face if "head" in parts else None, "male", "head" in parts and "shift" in parts["head"].data.attributes, first=0 if "head" in parts else 1)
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


def run(args, report):
    params = json.loads(args.params.read_text())
    face = {**params["face"], "grounded": True, "painted_hair": True}
    recipe = {p["part"]: p for p in params["parts"]}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    src = build.Sources(params)
    poses = mk.load_poses(args.poses, ROOT / params["bone_map"], src.names)
    frames = [poses[c][f] for c, fs in build.VISIBILITY_FRAMES.items() if c in poses for f in fs]
    report["texels_per_m"], albedo = {}, args.report.parent / "albedo.png"

    body, lines = nude(src)
    if params["slot"] == "body":
        build.shape_person(body, face, 0, "male")
        hair.prepare(body["hair_parted"], catalog.PARTS["hair_parted"]["grows"], "male", body["head"])
        drop_hidden([body["eyes"]], (*joined([body["head"]], src.names),), src.names, frames)
        atlas(src, body, recipe, params["texture_size"], albedo, report["texels_per_m"], face)
        build.reduce_to(list(body.values()), recipe, params["triangle_budget"] - SECOND_NECK)
        in_waistband(body["bare_body"], lines.waistband, src.names)
        build.firm_planes(body, "male", skin.between(*skin.FIRMER, face))
        regions, fingers, kept = {}, mk.tree(src.take("hands")), []
        slim = collar_neck(src, body["head"])
        for name, o in body.items():
            where = region_of(name, centres(o), fingers)
            if name == "head":  # the two necks end on the same edge of his head
                where[(where == "head") & moved_faces(o, slim, src.names)] = "neck"
                regions["collar_neck"] = [(slim, where == "neck")]
            for r in set(where.tolist()):
                regions.setdefault(r, []).append((o, where == r))
        names = {**{r: f"region_{r}" for r in G.REGIONS}, **{r: f"stand_in_{r}" for r in G.STAND_INS}}
        counts = export(src, {names[r]: regions[r] for r in names}, args.output, albedo)
        report["regions"] = {r: counts[names[r]] for r in names}
        for r, sources in regions.items():
            for i, (o, faces) in enumerate(sources):
                kept.append(only(mk.copy(o, f"skin_{r}_{i}"), faces))
    else:
        core = thin(body, src.names)
        belt = src.take("peasant_tunic")
        split_belt(belt, True)
        belt.name = "belt_line"
        lines.belt = BeltLine(belt, src.names)
        parts = gear(src, params["slot"], recipe, lines)
        report["belt_line_moved_cm"] = seat(src, params["slot"], parts, lines)
        drop_hidden(list(parts.values()), core, src.names, frames)
        atlas(src, parts, recipe, params["texture_size"], albedo, report["texels_per_m"])
        build.reduce_to(list(parts.values()), recipe, params["triangle_budget"])
        seat(src, params["slot"], parts, lines)
        kept = list(parts.values())
        counts = export(src, {params["asset_id"]: [(o, None) for o in kept]}, args.output, albedo)
        report["parts"] = {o.name: len(o.data.polygons) for o in kept}
        soft = measure.soft(kept)
        if soft:
            report["stretch_p99_worst_clip_by_part"] = {o.name: max(measure.stretch([o], src.names, poses).values()) for o in soft}
    report["triangle_count"] = sum(counts.values())
    report["textures"] = [{"name": "albedo", "size_after": [params["texture_size"]] * 2}]
    report["joint_gaps"] = src.gaps
    if report["triangle_count"] > params["triangle_budget"]:
        report["errors"].append(f"{report['triangle_count']} triangles, over the budget of {params['triangle_budget']}")
    for o in [o for o in bpy.data.objects if o not in kept]:
        bpy.data.objects.remove(o)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.report.parent / "parts.blend"), check_existing=False)


def joined(objects, names):
    v, t, w, start = [], [], [], 0
    for o in objects:
        v.append(mk.positions(o))
        t.append(mk.triangles(o) + start)
        w.append(mk.weights(o, names))
        start += len(v[-1])
    return np.vstack(v), np.vstack(t), np.vstack(w)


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
