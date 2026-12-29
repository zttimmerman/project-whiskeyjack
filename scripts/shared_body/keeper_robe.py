"""Shared body: Keeper Idrenna's over-robe. A long wrapped wool robe, tied with cord, under a stitched shoulder layer.

Only this garment's own numbers and choices are here; the cloth steps are cloth.py's. The skirt's folds come from
SKIRT_CUT and FORM alone (cloth.hang), so they stay as they are when a clip changes; only the room for her legs is worked
out again. Chosen by the user on 2026-12-29 (docs/backlog/keeper-robe.md).
"""
import bpy
import cloth
import meshkit as mk
import numpy as np
from cloth import TURN, polar, smooth, wave
from mathutils import Vector

SEED = 7
COLS, LAP = 72, 5  # columns once round, and how many more the front lies over itself
EDGE = np.radians(-14)  # where the under layer starts; the top layer ends LAP columns past it
WAIST, HEM = 1.005, 0.27
CHEST_ROWS, SKIRT_ROWS = 6, 17

# The skirt before it hangs: (height, half width, half depth, middle y), and its folds
SKIRT_CUT = ((WAIST, 0.150, 0.122, 0.070), (0.80, 0.186, 0.164, 0.050), (0.55, 0.214, 0.198, 0.035), (HEM, 0.232, 0.222, 0.035))
FOLDS, FOLD_DEEP = 11, 0.036
FORM = ((1.03, 0.142, 0.114, 0.070), (0.90, 0.172, 0.140, 0.066), (0.78, 0.180, 0.152, 0.050), (0.50, 0.170, 0.160, 0.035),
        (0.10, 0.165, 0.160, 0.030))
THIGH, SHIN, FULL = (0.95, 0.85), (0.25, 0.30), 0.5  # the legs' share of the hem, front and back; and the shins' of that

HOLD = 0.05  # how strongly the skirt keeps to those shares instead of hanging plumb in the walk

CAPE_COLS, CAPE_ROWS, CAPE_NECK = 54, 10, 1.54
CAPE_AXIS = (-0.005, -0.015)
CAPE_HOLD = 0.03
CAPE_SIDES = 0.03  # metres shorter over the arms, which would come out through it when they hang in the walk
BEHIND_EARS = -0.09  # y, in the idle pose: hair in front of this stays
HOOD_GAP, HOOD_SLOPE = 0.010, 10.0  # under the hood's edge, and how fast the shoulder layer may spread below it
CORD, CORD_SIDES = 0.0085, 5
CORD_SPACE = 0.24  # metres of cloth per radian, for the painter
LEG_SLIM = 0.72  # the robe hides the loose trousers' width
ROBE, CAPE, ROPE = 0, 1, 2  # piece numbers for the painter

# Patches: middle (metres round from the wrapped edge, height), half size, tilt, dye, lightness
PATCHES = (
    ((0.62, 0.66), (0.062, 0.075), 0.12, "peat", 1.25),
    ((1.17, 0.47), (0.050, 0.055), -0.20, "oak", 1.18),
)


def ovals(table, a, z):
    """(rows, columns, 3): a tube of the ovals in `table`, read at heights `z` (rows, columns)."""
    h, wide, deep, y = np.array(sorted(table)).T
    rx, ry, cy = (np.interp(z, h, k) for k in (wide, deep, y))
    return np.stack([rx * np.sin(a), cy - ry * np.cos(a), z], axis=-1)


def skirt(a0):
    """The skirt where it rests: gathered at the belt, its folds deepening to an uneven hem."""
    s = np.linspace(0, 1, SKIRT_ROWS + 1)[:, None]
    hem = HEM + 0.016 * wave(a0, 2.6)
    p = ovals(SKIRT_CUT, a0[None], WAIST * (1 - s) + hem[None] * s)
    fold = np.sin(FOLDS * a0 + 1.1 * wave(a0, 1.3)) * (0.75 + 0.45 * wave(a0, 0.4))
    out = FOLD_DEEP * fold[None] * np.minimum(1, s * 2.6 + 0.08)
    p[..., 0] += out * np.sin(a0)
    p[..., 1] -= out * np.cos(a0)
    a = np.arange(48) * TURN / 48
    z = np.linspace(FORM[0][0], FORM[-1][0], 24)[:, None] * np.ones((1, 48))
    return cloth.hang(p, ovals(FORM, a[None], z))


def chest(body, a0):
    """The robe above the cord, laid over her tunic. Returns (its grid, the axis it stands round)."""
    arms = body.bones("upperarm", "lowerarm", "hand")
    trunk = body.bvh([("f_loose_tunic", arms)], body.fit)
    v, _, w = body.soup([("f_loose_tunic", [])], body.fit)
    v = v[w[:, arms].sum(axis=1) < 0.3]
    hs = np.arange(0.92, 1.46, 0.03)
    near = [v[np.abs(v[:, 2] - h) < 0.03, 1] for h in hs]
    mid = cloth.down_blur(np.array([(y.min() + y.max()) / 2 for y in near]), 1.5)

    def centre(z):
        return (0.0, float(np.interp(z, np.r_[0.55, hs], np.r_[0.03, mid])))

    side = np.abs(np.sin(a0))
    # Lower under the arms and at the back, but the shoulder layer's edge has to cover it everywhere
    top = 1.375 - np.maximum(0.065 * smooth(side, 0.55, 0.95), 0.050 * smooth(-np.cos(a0), 0.0, 0.5))
    fine = np.arange(1.40, 0.88, -0.01)
    trunk_r = cloth.bridge(cloth.radii(trunk, centre, a0, fine), 1.6, 1.0)
    s = np.linspace(0, 1, CHEST_ROWS + 1)[:, None]
    z = top * (1 - s) + WAIST * s
    slack = 0.004 + 0.012 * np.exp(-(((z - (WAIST + 0.055)) / 0.035) ** 2))  # it bags a little over the cord
    slack = np.where(s == 1, -0.004, slack)
    r = np.stack([np.interp(-z[:, j], -fine, trunk_r[:, j]) for j in range(COLS)], axis=1) + slack
    r = r + 0.0035 * np.cos(a0 * 24 + 1.0) * np.exp(-(((z - WAIST) / 0.05) ** 2))  # pinched by the cord
    return polar(centre, np.broadcast_to(a0, r.shape), z, r), centre


def robe(body):
    """(grid in the fitting pose, grid in the rest pose, weights, share of the way from cord to hem, measurements)"""
    a0 = EDGE + np.arange(COLS) * TURN / COLS
    top, _ = chest(body, a0)
    low = skirt(a0)
    s = np.linspace(0, 1, SKIRT_ROWS + 1)[:, None]
    low = low + (top[-1] - low[0])[None] * (1 - smooth(s, 0, 0.35))[..., None]
    fit = np.concatenate([top[:-1], low])
    depth = np.broadcast_to(np.r_[np.zeros(CHEST_ROWS), s[:, 0]][:, None], fit.shape[:2])
    for (u, v), half, *_ in PATCHES:
        fit = cloth.iron(fit, CHEST_ROWS + (WAIST - v) / (WAIST - HEM) * SKIRT_ROWS, u / CORD_SPACE / TURN * COLS,
                         half[1] / (WAIST - HEM) * SKIRT_ROWS, half[0] / CORD_SPACE / TURN * COLS)
    middle = fit[..., :2].mean(axis=1, keepdims=True)
    away = fit[..., :2] - middle
    a = np.arctan2(away[..., 0], -away[..., 1])
    w = cloth.nearest(body, [("f_loose_tunic", [])], fit)
    cloth.move_weights(body.names, w, body.bones("upperarm", "lowerarm", "hand", "clavicle", "neck", "Head"), "spine_03")
    r = np.linalg.norm(away, axis=-1)
    radial = np.concatenate([away / r[..., None], np.zeros((*r.shape, 1))], axis=-1)
    under = [("f_loose_trousers", []), ("f_boots", []), ("f_loose_tunic", body.bones("upperarm", "lowerarm", "hand", "clavicle"))]
    k, room = CHEST_ROWS, smooth(depth, 0.05, 0.40)
    legs = cloth.leg_weights(body.names, a, depth, THIGH, SHIN, FULL)
    bones = ("pelvis", "thigh_l", "thigh_r", "calf_l", "calf_r")
    goal = cloth.plumb(body, fit[k:], under, radial[k:], room[k:])
    legs[k:] = cloth.follow(body, fit[k:], legs[k:], goal, bones, under, radial[k:], room[k:], HOLD, rounds=7, even=6)
    t = smooth(depth, 0.0, 0.16)[..., None]
    w = cloth.strongest(cloth.spread(w, 2) * (1 - t) + legs * t)
    bind = cloth.unposed(fit, w, body.fit)
    bind[k:] = cloth.make_room(body, bind[k:], w[k:], under, radial[k:], cloth.round_blur(r[k:], 5), room[k:])
    fit = cloth.posed(bind, w, body.fit)
    return fit, bind, w, depth, cloth.skirt_report(body, fit[k:], bind[k:], w[k:], under[:2], radial[k:], room[k:])


def lap_out(col):
    """How far the top layer of the wrapped front stands off the plain grid, at a column counted past one turn."""
    return 0.013 * smooth(col, COLS - 9, COLS - 1)


def lap_front(p, w, depth):
    """The grid once round becomes a wrapped front: LAP more columns lie on top of the first ones."""
    n = cloth.normals(p)
    cols = np.arange(COLS + LAP)
    out = lap_out(cols)[None, :] * np.ones((len(p), 1))
    out *= 0.15 + 0.85 * smooth(np.arange(len(p)), 1, 5)[:, None]  # flat under the shoulder layer
    out[:, :LAP] -= 0.002
    q = np.concatenate([p, p[:, :LAP]], axis=1) + np.concatenate([n, n[:, :LAP]], axis=1) * out[..., None]
    return q, np.concatenate([w, w[:, :LAP]], axis=1)


def under_hood(hood, axis, a, heights, least):
    """(heights, angles): how far out the shoulder layer may lie so the hood's edge rests on it instead of cutting in.
    Below the edge it always gets `least`, which clears her shoulders."""
    out = np.full((len(heights), len(a)), 9.0)
    for j, b in enumerate(a):
        way, edge = Vector((np.sin(b), -np.cos(b), 0)), None
        for i, z in enumerate(heights):  # from the top down
            hit, _, _, reach = hood.ray_cast(Vector((*axis, z)), way, 0.35)
            if hit is not None:
                out[i, j], edge = reach - HOOD_GAP, (z, reach - HOOD_GAP)
            elif edge:
                out[i, j] = max(edge[1] + HOOD_SLOPE * (edge[0] - z), least[i, j])
    return out


def ease(g):
    """Iron the creases out of a grid, all but its top and bottom rows."""
    beside = (np.roll(g, 1, axis=1) + np.roll(g, -1, axis=1)) / 2
    out = g.copy()
    out[1:-1] = g[1:-1] * 0.4 + (g[:-2] + g[2:]) * 0.15 + beside[1:-1] * 0.3
    return out


def lay_cape(body, mats, arms):
    """The shoulder layer laid over one pose: from her neck, inside the hood, over the shoulders and upper arms.
    (grid, angles, metres above its edge, how much room is left under the hood)"""
    a = np.pi + np.arange(CAPE_COLS) * TURN / CAPE_COLS  # its seam is down her back

    def centre(_z):
        return CAPE_AXIS

    fine = np.arange(CAPE_NECK, 1.14, -0.006)
    skin = cloth.radii(body.bvh([("f_loose_tunic", []), arms], mats), centre, a, fine)
    r = cloth.never_narrower(cloth.bridge(np.maximum(skin, 0.06), 1.3, 1.2)) + 0.012
    limit = under_hood(body.bvh([("f_hood", [])], mats), CAPE_AXIS, a, fine, cloth.never_narrower(skin) + 0.008)
    front, back = np.maximum(np.cos(a), 0), np.maximum(-np.cos(a), 0)
    end = 1.245 + 0.105 * front**0.6 - 0.045 * back**3 + 0.010 * np.sin(3 * a + 1.1) + CAPE_SIDES * np.abs(np.sin(a)) ** 2
    begin = CAPE_NECK - 0.13 * smooth(np.cos(a), 0.45, 0.9)  # in front it starts under the hood's rim
    z_out, r_out, up = (np.zeros((CAPE_ROWS, CAPE_COLS)) for _ in range(3))
    for j in range(CAPE_COLS):
        keep = (fine >= end[j] - 0.003) & (fine <= begin[j])
        zz, rr = fine[keep], np.minimum(r, limit)[keep, j]
        far = np.concatenate([[0], np.cumsum(np.hypot(np.diff(zz), np.diff(rr)))])
        s = np.linspace(0, far[-1], CAPE_ROWS)
        z_out[:, j], r_out[:, j] = np.interp(s, far, zz), np.interp(s, far, rr)
        up[:, j] = far[-1] - s
    s = np.linspace(0, 1, CAPE_ROWS)[:, None]
    r_out += 0.012 * (0.5 + 0.5 * np.sin(9 * a + wave(a, 0.8)))[None] * smooth(s, 0.35, 1.0)
    for _ in range(4):
        r_out, z_out = ease(r_out), ease(z_out)
        most = np.stack([np.interp(-z_out[:, j], -fine, limit[:, j]) for j in range(CAPE_COLS)], axis=1)
        r_out = np.minimum(r_out, most)
    return polar(centre, np.broadcast_to(a, z_out.shape), z_out, r_out), a, up, most - r_out


def cape(body):
    """(grid in the fitting pose, weights, angles, metres above its edge)"""
    names = body.names
    low = body.bones("lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky")
    arms = ("f_wool_sleeves" if "f_wool_sleeves" in body.data else "f_sleeves", low)
    p, a, up, spare = lay_cape(body, body.fit, arms)
    w = cloth.nearest(body, [("f_loose_tunic", []), arms], p)
    cloth.move_weights(names, w, low + body.bones("neck", "Head"), "spine_03")
    w = cloth.spread(w, 5)
    # Her arms hang in the walk and are folded in the idle, so it's laid again on every pose, seen from her chest
    chest, goal = names.index("spine_03"), []
    for mats in body.frames:
        back = cloth.after(body.fit[chest], cloth.inverse(mats[chest]))
        seen = np.array([cloth.after(back, m) for m in mats])
        goal.append(mk.deform(lay_cape(body, seen, arms)[0].reshape(-1, 3), np.ones((p[..., 0].size, 1)),
                              cloth.inverse(back)[None]).reshape(p.shape))
    bones = ("spine_03", "clavicle_l", "clavicle_r", "upperarm_l", "upperarm_r")
    w = cloth.closest(body, p, w, goal, bones, CAPE_HOLD)
    near_hood = (1 - smooth(spare, 0.0, 0.03))[..., None]  # what lies against the hood moves with it
    w = w * (1 - near_hood) + cloth.nearest(body, [("f_hood", [])], p) * near_hood
    return p, cloth.strongest(cloth.spread(w, 1)), a, up


def lap_room(col):
    """What a cord over the front must clear: the lap, eased off past its free edge."""
    c = col % COLS
    return float(max(lap_out(c), 0.013 * (1 - smooth(c, LAP - 1, LAP + 3))))


def cord(sheet, body, fit, w):
    """Two turns round the waist, a knot left of her middle, and two frayed ends hanging down the skirt."""
    n = cloth.normals(cloth.round_blur(fit, 1.5))
    row = CHEST_ROWS
    knot = (np.radians(16) - EDGE) / TURN * COLS

    def on(k, c, lift):
        return cloth.at(fit, k, c) + cloth.at(n, k, c) * (lift + lap_room(c))

    for height, tilt in ((0.30, 0.30), (-0.40, -0.25)):
        cols = np.linspace(knot, knot + COLS, 33)
        rows = row + height + tilt * np.cos((cols - knot) / COLS * TURN)
        cloth.tube(sheet, body, [on(k, c, CORD * 0.8) for k, c in zip(rows, cols)], [cloth.at(w, k, c) for k, c in zip(rows, cols)],
                   np.full(len(cols), CORD), ROPE + 0.3, CORD_SIDES, CORD)
    middle, out, up = on(row, knot, 0.014), cloth.at(n, row, knot), np.array([0, 0, 1.0])
    side = np.cross(up, out)
    kw = cloth.at(w, row, knot)
    loop = [middle + side * 0.019 * np.cos(t) + up * 0.017 * np.sin(t) * (1 + 0.3 * np.cos(t)) + out * 0.006 * np.sin(2 * t)
            for t in np.linspace(0, TURN, 11)]
    cloth.tube(sheet, body, loop, [kw] * len(loop), np.full(len(loop), 0.0105), ROPE + 0.5, CORD_SIDES, CORD)
    cloth.tube(sheet, body, [middle + side * d for d in (-0.012, 0.0, 0.012)], [kw] * 3, [0.004, 0.015, 0.004], ROPE + 0.5,
               CORD_SIDES, CORD)
    for length, start, lean in ((0.40, 0.25, 0.5), (0.30, -0.35, -0.9)):
        t = np.linspace(0, 1, 11)
        rows, cols = row + 0.3 + length * SKIRT_ROWS * t, knot + start + lean * t
        path = np.array([on(k, c, 0.011 + 0.004 * np.sin(s * 5)) for k, c, s in zip(rows, cols, t)])
        radius = np.full(len(t), CORD * 0.85)
        radius[-3:] = [CORD * 1.25, CORD * 0.8, CORD * 1.5]  # tied off, then frayed out
        cloth.tube(sheet, body, path, [cloth.at(w, k, c) for k, c in zip(rows, cols)], radius, ROPE + 0.3, CORD_SIDES, CORD)


def dress(parts, names, poses, _body):
    """The robe over the assembled parts, less what it covers."""
    slim_legs(parts)
    body = cloth.Body(parts, names, poses)
    rng = np.random.default_rng(SEED)
    sheet = cloth.Sheet(body)
    fit, bind, w, depth, sheet.measured = robe(body)
    lift = np.clip(0.42 + 13 * cloth.stands_out(fit) * smooth(depth, 0.0, 0.3), 0.05, 0.88)
    full, full_w = lap_front(bind, w, depth)
    full[-1, :, 2] -= cloth.ragged(rng, COLS + LAP)
    u = np.broadcast_to(np.arange(COLS + LAP) * TURN / COLS * CORD_SPACE, full.shape[:2])
    v = np.where(depth > 0, WAIST - (WAIST - HEM) * depth, fit[..., 2])  # heights along the cloth, not where it hangs
    sheet.grid(full, full_w, u, np.concatenate([v, v[:, :LAP]], axis=1), ROBE + np.concatenate([lift, lift[:, :LAP]], axis=1))
    p, cape_w, a, up = cape(body)
    clear_neck(parts, body, p)
    inward = -np.stack([np.sin(a), -np.cos(a), -0.5 + 0 * a], axis=-1)[None]
    edge = np.concatenate([p, p[-1:] + inward * 0.013])  # the edge folds under, so it looks thick
    edge_w = np.concatenate([cape_w, cape_w[-1:]])
    shade = np.clip(0.42 + 14 * cloth.stands_out(p), 0.05, 0.88)
    uu = np.broadcast_to(np.arange(CAPE_COLS) * TURN / CAPE_COLS * 0.2, edge.shape[:2])
    sheet.grid(cloth.unposed(edge, edge_w, body.fit), edge_w, uu, np.concatenate([up, up[-1:] - 0.012]),
               CAPE + np.concatenate([shade, shade[-1:] * 0]), close=True)
    cord(sheet, body, fit, w)
    cover(parts)
    return sheet


def slim_legs(parts):
    """Only a slim leg is left inside the boots' tops: the robe hides the loose trousers' width."""
    o = parts["f_loose_trousers"]
    v = mk.positions(o)
    for side in (1, -1):
        low = (v[:, 0] * side > 0) & (v[:, 2] < 0.85)
        for z in np.unique(np.round(v[low, 2], 2)):
            ring = low & (np.round(v[:, 2], 2) == z)
            near = v[low & (np.abs(v[:, 2] - z) < 0.03)][:, :2]
            c = (near.min(axis=0) + near.max(axis=0)) / 2
            v[ring, :2] = c + (v[ring, :2] - c) * LEG_SLIM
    mk.set_positions(o, v)


def clear_neck(parts, body, p):
    """Hair behind her ears keeps inside the shoulder layer: what would show between it and the hood goes."""
    rows, cols = p.shape[:2]
    quads = [(i * cols + j, (i + 1) * cols + j, (i + 1) * cols + (j + 1) % cols, i * cols + (j + 1) % cols)
             for i in range(rows - 1) for j in range(cols)]
    layer = cloth.bvh_of(p.reshape(-1, 3), quads)
    for name in [n for n in parts if "hair_" in n]:
        v, _, w = body.data[name]
        outside = np.zeros(len(v), bool)
        for i, q in enumerate(mk.deform(v, w, body.fit)):
            away = np.array([q[0] - CAPE_AXIS[0], q[1] - CAPE_AXIS[1], 0])
            reach = np.linalg.norm(away)
            if q[2] < CAPE_NECK and q[1] > BEHIND_EARS and reach > 0.02:
                hit = layer.ray_cast(Vector((*CAPE_AXIS, q[2])), Vector(away / reach), 0.4)[3]
                outside[i] = hit is not None and hit < reach + 0.004
        mk.keep_faces(parts[name], [not outside[list(f.vertices)].any() for f in parts[name].data.polygons])


def cover(parts):
    """Drop what the robe hides in every clip: the tunic, and the trousers above the boots."""
    o = parts["f_loose_trousers"]
    v = mk.positions(o)
    mk.keep_faces(o, [v[list(p.vertices), 2].max() < 0.62 for p in o.data.polygons])
    bpy.data.objects.remove(parts.pop("f_loose_tunic"))


# ---------- paint ----------

FREE = TURN * (COLS + LAP - 1) / COLS * CORD_SPACE  # the wrapped front's free edge, in the painter's metres


def paint(spec, noise, coords, dyes):
    """Worn wool: shaded folds, patches with big stitches, a seam down the front, mud up from the hem."""
    u, v = coords[:, 0], coords[:, 1]
    piece = np.clip(np.floor(coords[:, 2] + 1e-4), 0, 2).astype(int)
    lift = np.clip(coords[:, 2] - piece, 0, 0.9)
    on_robe, on_cape, on_rope = (piece == k for k in (ROBE, CAPE, ROPE))
    oak = np.array(dyes["oak"])
    main, mantle = np.array(dyes[spec.get("cloth", "oak")]), np.array(dyes[spec.get("mantle", "peat")])
    out = np.zeros((len(u), 3))
    out[on_robe] = cloth.wool(main, noise[on_robe], 0.12) * (0.58 + 0.95 * lift[on_robe])[:, None]
    # Its own cloth, between the hood's and the robe's, so the hood's edge still shows across a room
    out[on_cape] = cloth.wool(mantle * 0.6 + main * 0.45, noise[on_cape]) * (0.70 + 0.70 * lift[on_cape])[:, None]
    out[on_rope] = cloth.wool(oak * 1.5, noise[on_rope]) * cloth.twist(u, v, CORD)[on_rope][:, None]
    for middle, half, tilt, dye, light in PATCHES:
        cloth.patch(out, noise, u, v, on_robe, light * (0.75 + 0.6 * lift), middle, half, tilt, dyes[dye], oak * 1.7)
    out = cloth.muddy(out, noise, v - HEM, on_robe, 0.15, 0.30)
    fray = on_robe & (v < HEM + 0.03) & (np.sin(u * 900 + noise[:, 1] * 9) > 0.35)
    out[fray] *= 1.55
    # The wrapped front: a hemmed free edge, and the shadow it throws on the layer below
    out[on_robe & (u > FREE - 0.030)] *= 0.82
    out[on_robe & (np.abs(u - (FREE - 0.030)) < 0.0035)] *= 0.5
    shadow = 1 - 0.45 * np.exp(-(((u - (FREE - TURN * CORD_SPACE)) / 0.018) ** 2))
    out[on_robe] *= shadow[on_robe, None]
    # The shoulder layer's edge: a turned hem with a line of stitches above it
    out[on_cape & (v < 0.024)] *= 0.78
    out[on_cape & cloth.stitches(u, v - 0.031, TURN * 0.2 / 57, share=0.48)] = oak * 1.5
    return np.clip(out, 0.02, 1)
