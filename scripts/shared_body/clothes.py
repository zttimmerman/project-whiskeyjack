"""Shared body: the clothing kit. The pieces a garment is put together from, fitted to whoever wears it: a part above a
cord, a skirt in simulated folds, a wrapped front, a shoulder layer under a hood, a cord, and what they hide.

A garment is a short module (robe.py) with a pattern in plain numbers, a `dress` that puts pieces together and a `paint`.
cloth.py has the steps underneath and knows nothing of bodies' names; this file knows the two bodies, their builds and the
settings a brief may give (names and limits: catalog.py, SETTINGS).

**A setting at 0 changes no number at all, not even its last digit,** because the cloth simulation jumps with the smallest
change. So settings are added (`x + setting * change`), never multiplied in, and what's read off a pose is rounded (`step`).

Two kinds of numbers:
- The pattern (`Cut`): from the brief alone. The folds are simulated from it, so no clip can change them.
- The wearer (`Wearer`): from their body in the pose they stand in all day: where the shoulders are, which way the neck
  leans, where the hood ends.
"""
from types import SimpleNamespace

import bpy
import catalog
import cloth
import faces
import meshkit as mk
import numpy as np
from cloth import TURN, polar, smooth, wave
from mathutils import Vector

# ---------- the pattern ----------

COLS, LAP = 72, 5  # columns once round, and how many more a wrapped front lies over itself
EDGE = np.radians(-14)  # where the under layer starts; the top layer ends LAP columns past it
SPACE = 0.24  # metres of cloth per radian, for the painter
FREE = TURN * (COLS + LAP - 1) / COLS * SPACE  # a wrapped front's free edge, in the painter's metres
WAIST_RISE = {"female": 0.0, "male": 0.03}  # patterns are drawn on the woman; his waist is this much higher
KNEE, ANKLE = 0.55, 0.12  # where the shortest and the longest hem hang
FULLER = 0.5  # `width` at 1 adds this share of how far the skirt spreads below the waist
MORE_FOLDS, DEEPER = 4, 0.020
CREASE = 0.08  # metres a skirt may turn between two rows in any frame before its weights are eased (Idrenna's: 0.05)
# A skirt that isn't `loose` follows the wearer's own hips: this far off them at the tie, and FLARE more at the hem
OFF_HIPS, FLARE, WIDER = 0.006, 0.045, 0.030  # metres; WIDER is what `width` adds to the flare
HIPS = 0.25  # metres below the tie where a skirt that stands off reads as a bulge
OFF_HIPS_MOST = 0.055  # and how far it may
# Over any of these the build fails. The bib's turned sides lie 0.6 cm behind it, so they may touch the tunic
THROUGH_MOST = {"leg_through_cm": (0.0, "a leg comes {} cm through it"), "tunic_through_cm": (0.5, "the tunic comes {} cm through it"),
                "trousers_through_tunic_cm": (0.0, "the trousers come {} cm through the tunic beside it"),
                "cuts_itself_cm": (0.0, "it cuts through itself for {} cm")}
FLARED = 1.6  # it opens lower down, and so does the room a heel needs at the hem: neither fills it out at the hips
ROOM_BY = 0.20  # how far down an apron makes all the room the legs need: close to the hips, their crease comes through sooner
UNDER_TAIL = 0.015  # metres the trousers give way under the tail of a tunic that's pressed onto them
FLATTER = 0.35  # the share of its folds' depth it loses where it's drawn in furthest
HEM_GROWS = 0.5  # a heavy person's hem spreads this much of what their hips do


def step(x, to=0.005):
    """Rounded, so a hair's difference in a pose changes nothing."""
    return round(round(x / to) * to, 3)


def grown(table, build, kind):
    """A table of ovals (height, half width, half depth, middle y) for a lean or heavy wearer: as their body grows
    (faces.build), with a belly in front, and the hem a little less."""
    if not build:
        return table
    out = []
    for h, wide, deep, y in table:
        waist = np.exp(-(((h - faces.WAIST) / faces.WAIST_SPREAD) ** 2) / 2)
        share = build * (faces.AROUND * np.interp(h, (0.27, 0.86), (HEM_GROWS, 1)) + faces.AT_WAIST * waist)
        belly = max(build, 0) * waist * faces.BELLY
        out.append((h, wide * (1 + share), deep * (1 + share) + belly / 2, y - belly / 2))
    return tuple(out)


def raised(table, rise, waist):
    """The same table on a body whose waist is `rise` higher; the floor stays."""
    return tuple((h + rise * h / waist, *rest) for h, *rest in table) if rise else table


class Cut:
    """A skirt's numbers once the brief's settings are in. `pattern` holds the garment's own: waist, hem, rows, folds,
    fold_deep, cloth and form (tables of ovals), patches {spot: ((metres round from the wrapped edge, height), half size,
    tilt, lightness)}, and `shortest` and `longest`, where the hem hangs then, if those aren't the knee and the ankle."""

    def __init__(self, pattern, spec, kind, build):
        length, width, folds = (spec.get(k, 0) for k in ("length", "width", "folds"))
        rise, at = WAIST_RISE[kind], pattern["waist"]
        self.waist = at + rise
        # Metres the hem is higher than the pattern's
        shortest, longest = pattern.get("shortest", KNEE), pattern.get("longest", ANKLE)
        self.shorter = -length * (shortest - pattern["hem"] if length < 0 else pattern["hem"] - longest)
        self.hem = pattern["hem"] + self.shorter
        whole = pattern["waist"] - pattern["hem"]
        self.rows = max(8, round(pattern["rows"] * (whole - self.shorter) / whole))
        self.folds, self.fold_deep = pattern["folds"] + round(MORE_FOLDS * folds), pattern["fold_deep"] + DEEPER * folds
        _, wide, deep, _ = max(pattern["cloth"])
        table = pattern["cloth"]
        if width:
            table = tuple((h, x + width * FULLER * (x - wide), d + width * FULLER * (d - deep), y) for h, x, d, y in table)
        self.cloth = raised(grown(table, build, kind), rise, at)
        self.form = raised(grown(pattern["form"], build, kind), rise, at)
        self.wear, self.loose = spec.get("wear", 0.5), spec.get("loose", False)
        self.flare = FLARE + WIDER * width
        self.patches = [self._patch(pattern, spot, i) for i, spot in enumerate(spec.get("patches") or [])]

    def _patch(self, pattern, spot, i):
        (u, v), half, tilt, light = pattern["patches"][spot]
        down = (pattern["waist"] - v) / (pattern["waist"] - pattern["hem"])
        v = v + self.shorter * down + (self.waist - pattern["waist"]) * (1 - down)
        return SimpleNamespace(at=(u, v), half=half, tilt=tilt, light=light, dye=("mantle", "cloth")[i % 2])


# ---------- the wearer ----------

# The locked skeletons' joints in the rest pose
JOINTS = {
    "female": {"spine_03": (0, 0.0017, 1.2906), "neck_01": (0, 0.0406, 1.4849), "upperarm_l": (0.1516, 0.0543, 1.4181)},
    "male": {"spine_03": (0, -0.0069, 1.3109), "neck_01": (0, 0.0414, 1.5205), "upperarm_l": (0.1919, 0.0654, 1.4555)},
}
WORN = {
    "female": {"tunic": "f_loose_tunic", "trousers": "f_loose_trousers", "boots": "f_boots", "hood": "f_hood", "head": "f_head"},
    "male": {"tunic": "peasant_tunic", "trousers": "peasant_trousers", "boots": "peasant_boots", "hood": "ranger_hood", "head": "head"},
}
ARMS = ("f_wool_sleeves", "wool_sleeves", "f_sleeves", "ranger_sleeves")  # the outermost sleeve they may wear, first
SHOULDERS = 1.39  # the height patterns are drawn for: the shoulder joints of Idrenna's stoop


class Wearer:
    """The assembled person a garment is fitted to, and what a pattern needs to know of how they stand."""

    def __init__(self, parts, names, poses, kind, build):
        self.kind, self.build, self.parts = kind, build, parts
        self.body = cloth.Body(parts, names, poses)
        worn = WORN[kind]
        self.tunic, self.trousers, self.boots, self.head = (worn[k] for k in ("tunic", "trousers", "boots", "head"))
        self.hood = worn["hood"] if worn["hood"] in parts else None
        self.arms = next((n for n in ARMS if n in parts), None)  # a shoulder layer needs one
        self.rise = WAIST_RISE[kind]
        spine, neck, left = (np.array(JOINTS[kind][n]) for n in ("spine_03", "neck_01", "upperarm_l"))
        right = left * [-1, 1, 1]
        self.neck = self.joint("neck_01", neck)
        self.shoulders = step((self.joint("upperarm_l", left)[2] + self.joint("upperarm_r", right)[2]) / 2 - SHOULDERS)
        hands = [self.joint("hand_" + s, faces.ARMS[kind][2] * [m, 1, 1])[2] for s, m in (("l", 1), ("r", -1))]
        self.arms_folded = sum(hands) / 2 > 1.0 + self.rise  # in the pose they stand in all day
        self.axis = neck_axis(self.joint("spine_03", spine)[:2], self.neck[:2])

    def joint(self, bone, rest):
        m = self.body.fit[self.body.names.index(bone)]
        return m[:, :3] @ rest + m[:, 3]

    @property
    def far_arms(self):
        """The arm below the elbow, which nothing on the shoulders lies over."""
        return self.body.bones("lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky")


# ---------- above the cord ----------


def bodice(who, cut, a0, rows, top):
    """A garment from the cord up, laid over the tunic. `top` is its upper edge, a height per angle for SHOULDERS."""
    body, rise = who.body, who.rise
    arms = body.bones("upperarm", "lowerarm", "hand")
    trunk = body.bvh([(who.tunic, arms)], body.fit)
    v, _, w = body.soup([(who.tunic, [])], body.fit)
    v = v[w[:, arms].sum(axis=1) < 0.3]
    hs = np.arange(0.92 + rise, 1.46 + who.shoulders, 0.03)
    near = [v[np.abs(v[:, 2] - h) < 0.03, 1] for h in hs]
    mid = cloth.down_blur(np.array([(y.min() + y.max()) / 2 for y in near]), 1.5)

    def centre(z):
        return (0.0, float(np.interp(z, np.r_[0.55, hs], np.r_[0.03, mid])))

    fine = np.arange(1.40 + who.shoulders, 0.88 + rise, -0.01)
    trunk_r = cloth.bridge(cloth.radii(trunk, centre, a0, fine), 1.6, 1.0)
    s = np.linspace(0, 1, rows + 1)[:, None]
    z = (top + who.shoulders) * (1 - s) + cut.waist * s
    slack = 0.004 + 0.012 * np.exp(-(((z - (cut.waist + 0.055)) / 0.035) ** 2))  # it bags a little over the cord
    slack = np.where(s == 1, -0.004, slack)
    r = np.stack([np.interp(-z[:, j], -fine, trunk_r[:, j]) for j in range(len(a0))], axis=1) + slack
    r = r + 0.0035 * np.cos(a0 * 24 + 1.0) * np.exp(-(((z - cut.waist) / 0.05) ** 2))  # pinched by the cord
    return polar(centre, np.broadcast_to(a0, r.shape), z, r)


# ---------- a skirt ----------


def ovals(table, a, z):
    """(rows, columns, 3): a tube of the ovals in `table`, read at heights `z` (rows, columns)."""
    h, wide, deep, y = np.array(sorted(table)).T
    rx, ry, cy = (np.interp(z, h, k) for k in (wide, deep, y))
    return np.stack([rx * np.sin(a), cy - ry * np.cos(a), z], axis=-1)


def skirt(cut, a0):
    """A skirt where it rests: gathered at the belt, its folds deepening to an uneven hem."""
    s = np.linspace(0, 1, cut.rows + 1)[:, None]
    hem = cut.hem + 0.016 * wave(a0, 2.6)
    p = ovals(cut.cloth, a0[None], cut.waist * (1 - s) + hem[None] * s)
    fold = np.sin(cut.folds * a0 + 1.1 * wave(a0, 1.3)) * (0.75 + 0.45 * wave(a0, 0.4))
    out = cut.fold_deep * fold[None] * np.minimum(1, s * 2.6 + 0.08)
    p[..., 0] += out * np.sin(a0)
    p[..., 1] -= out * np.cos(a0)
    a = np.arange(48) * TURN / 48
    z = np.linspace(cut.form[0][0], cut.form[-1][0], 24)[:, None] * np.ones((1, 48))
    return cloth.hang(p, ovals(cut.form, a[None], z))


def hips(who, p, pieces):
    """What a skirt `p` (rows, columns, 3) hangs from: (how far out the clothes under it reach at each point, straight across
    hollows and never less than higher up, and the axis that's seen from)."""
    v, _, _ = who.body.soup(pieces, who.body.fit)
    z = p[..., 2].mean(axis=1)
    around = v[(v[:, 2] < z[0]) & (v[:, 2] > z[0] - HIPS)]
    centre = np.array([0.0, step((around[:, 1].min() + around[:, 1].max()) / 2)])
    out = np.zeros(p.shape[:2])
    for i, row in enumerate(p):
        near = v[np.abs(v[:, 2] - z[i]) < 0.03]
        if len(near) > 8:
            out[i] = cloth.hull_reach(near[:, :2], centre, np.arctan2(row[:, 0], centre[1] - row[:, 1]))
    return cloth.never_narrower(out), centre


def unfolded(r, on=None):
    """The radii (rows, columns) without their folds. With `on`, only those columns are cloth."""
    if on is None:
        return cloth.round_blur(r, 3)
    share = np.broadcast_to(on.astype(float), r.shape)
    return cloth.round_blur(r * share, 3) / np.maximum(cloth.round_blur(share, 3), 1e-9)


def stand_off(p, body, centre, on=None):
    """How far a skirt stands off the hips, in metres, its folds left out: {"hips": the most within HIPS of the tie, "hem"}."""
    off = unfolded(np.linalg.norm(p[..., :2] - centre, axis=-1), on) - body
    off = off[:, slice(None) if on is None else on].max(axis=1)
    z = p[..., 2].mean(axis=1)
    return {"hips": float(off[z > z[0] - HIPS].max()), "hem": float(off[-1])}


def opened(p, on):
    """The skirt with no fold lapped over itself: the simulation leaves some, and drawing it in or shaping it laps more. Seen
    from the middle of each row, which is where make_room pushes from, so that can't lap them again."""
    middle, p = p[..., :2].mean(axis=1, keepdims=True), p.copy()
    if on is None:
        return cloth.laid_open(p, middle, close=True)
    p[:, on] = cloth.no_shelf(cloth.laid_open(p[:, on], middle))
    return p


def drawn_in(p, body, centre, flare, on=None):
    """The skirt `p`, where it stands further off the hips than it should, drawn in to them with its folds. The pattern is one
    shape that only grows and shrinks a little with a wearer, and falls from a lean waist like a bell."""
    s = np.linspace(0, 1, len(p))[:, None]
    away = p[..., :2] - centre
    r = np.linalg.norm(away, axis=-1)
    even = unfolded(r, on)
    much = np.maximum(even - (body + OFF_HIPS + flare * s**FLARED), 0) * smooth(s, 0, 0.08)
    new = even - much + (r - even) * (1 - FLATTER * smooth(much, 0, 0.08))
    return np.concatenate([centre + away * (new / r)[..., None], p[..., 2:]], axis=-1)


def fit_errors(measured, parts):
    """Garments that stand too far off the hips, in words: `measured` is what the build says of each, `parts` the brief's."""
    loose = {p["part"] for p in parts if p.get("loose")}
    found = {n: m["stands_off_cm"]["hips"] for n, m in measured.items() if "stands_off_cm" in m and n not in loose}
    errors = [f"{n} stands {cm} cm off the hips, over {100 * OFF_HIPS_MOST:.1f}: it hangs like a bell"
              for n, cm in found.items() if cm > 100 * OFF_HIPS_MOST]
    for n, m in measured.items():
        for what, (most, said) in THROUGH_MOST.items():
            errors += [f"{n}: {said.format(cm)} in {clip}" for clip, cm in m.get(what, {}).items() if cm > most]
    return errors


def hung(who, cut, top, a0, thigh, shin, full, hold, low=None, shape=None, panel=None, apart=1.0, legs_from=None):
    """`top` (a grid ending at the belt) and the skirt below it as one piece, weighted and clear of the legs in every frame.
    `thigh`, `shin` and `full` are cloth.leg_weights'; `hold` is how strongly it keeps to them (cloth.follow).

    Without `low`, a grid that has already hung, it's a `skirt`. `shape(fit, depth)` may still change it before it's weighted.
    `panel` says which columns are cloth, when it doesn't go all round: only those are kept off the legs. `apart` above 1 makes
    each side follow its own leg sooner (cloth.leg_weights, `side_blend`).

    `legs_from` is the height from which the garment drops the legs it hides: they still guide the weights, but it makes no room
    for what won't be there.

    Returns (grid in the fitting pose, grid in the rest pose, weights, share of the way from belt to hem, measurements)."""
    body, k = who.body, len(top) - 1
    low = skirt(cut, a0) if low is None else low
    s = np.linspace(0, 1, cut.rows + 1)[:, None]
    low = low + (top[-1] - low[0])[None] * (1 - smooth(s, 0, 0.35))[..., None]
    under = [(who.trousers, []), (who.boots, []), (who.tunic, body.bones("upperarm", "lowerarm", "hand", "clavicle"))]
    from_hips, centre = hips(who, low, under)
    if not cut.loose:
        low = opened(drawn_in(low, from_hips, centre, cut.flare, panel), panel)  # or `shape` misses how deep its folds go
    fit = np.concatenate([top[:-1], low])
    depth = np.broadcast_to(np.r_[np.zeros(k), s[:, 0]][:, None], fit.shape[:2])
    for p in cut.patches:  # cloth under a patch lies flat
        fit = cloth.iron(fit, k + (cut.waist - p.at[1]) / (cut.waist - cut.hem) * cut.rows, p.at[0] / SPACE / TURN * COLS,
                         p.half[1] / (cut.waist - cut.hem) * cut.rows, p.half[0] / SPACE / TURN * COLS)
    fit = shape(fit, depth) if shape else fit
    middle = fit[..., :2].mean(axis=1, keepdims=True)
    if not cut.loose:
        fit[k:] = opened(fit[k:], panel)
        from_hips, centre = hips(who, fit[k:], under)  # where its columns are now
    away = fit[..., :2] - middle
    a = np.arctan2(away[..., 0], -away[..., 1])
    w = cloth.nearest(body, [(who.tunic, [])], fit)
    cloth.move_weights(body.names, w, body.bones("upperarm", "lowerarm", "hand", "clavicle", "neck", "Head"), "spine_03")
    r = np.linalg.norm(away, axis=-1)
    radial = np.concatenate([away / r[..., None], np.zeros((*r.shape, 1))], axis=-1)
    room = smooth(depth, 0.05, 0.40 if cut.loose or panel is None else ROOM_BY)
    if panel is not None:
        room = room * panel
    # The shins take less of a hem that ends nearer the knee
    shin = tuple(x - x * min(cut.shorter / (KNEE - cut.hem + cut.shorter), 1) for x in shin)
    legs = cloth.leg_weights(body.names, a, depth, thigh, shin, full, apart)
    bones = ("pelvis", "thigh_l", "thigh_r", "calf_l", "calf_r")
    goal = cloth.plumb(body, fit[k:], under, radial[k:], room[k:])
    legs[k:] = cloth.follow(body, fit[k:], legs[k:], goal, bones, under, radial[k:], room[k:], hold, rounds=7, even=6)
    t = smooth(depth, 0.0, 0.16)[..., None]
    trunk = cloth.spread(w, 2) * (1 - t)
    w = cloth.strongest(trunk + legs * t)
    if cloth.sharpest(body, fit, w) > CREASE:
        cloth.lesser_shin(body.names, legs, smooth(np.cos(a), 0.0, 0.6))
        w = cloth.strongest(trunk + legs * t)
    bind = cloth.unposed(fit, w, body.fit)
    if legs_from is not None:
        v, t, tw = body.data[who.trousers]
        body.data[who.trousers] = (v, t[v[t][..., 2].max(axis=1) < legs_from], tw)
    bind[k:] = cloth.make_room(body, bind[k:], w[k:], under, radial[k:], cloth.round_blur(r[k:], 5), room[k:],
                               above=cut.loose and panel is None, flared=1.0 if cut.loose else FLARED, settle=not cut.loose)
    fit = cloth.posed(bind, w, body.fit)
    report = cloth.skirt_report(body, fit[k:], bind[k:], w[k:], under[:2], radial[k:], room[k:])
    cloth_ = slice(None) if panel is None else panel
    report["cuts_itself_cm"] = worst(body, lambda mats: cloth.cuts_itself(cloth.posed(bind[k:], w[k:], mats)[:, cloth_]))
    off = stand_off(fit[k:], from_hips, centre, panel)
    return fit, bind, w, depth, report | {"stands_off_cm": {n: round(100 * x, 1) for n, x in off.items()}}


REACH_TAIL = 0.03  # metres: further out than this it's the leg's other side


def worst(body, measure):
    """The most `measure(frame's matrices)` says in each clip, metres in and cm out."""
    found, k = {}, 0
    for clip, count in body.clips.items():
        found[clip] = round(100 * float(max(measure(mats) for mats in body.frames[k:k + count])), 1)
        k += count
    return found


def comes_through(body, pieces, bind, w, middle, on):
    """How deep `pieces` come through a grid (rest pose) in each clip, cm: straight out from `middle`, only where it's `on`."""
    on = cloth.finer(on * np.ones(bind.shape[:2])) > 0.99  # a belt comes through between the grid's points

    def measure(mats):
        p = cloth.finer(cloth.posed(bind, w, mats))
        out = p[..., :2] - middle
        out = np.concatenate([out / np.linalg.norm(out, axis=-1, keepdims=True), np.zeros((*p.shape[:2], 1))], axis=-1)
        return cloth.through(body.bvh(pieces, mats), p, out, on, 0.0).max()
    return worst(body, measure)


def tail_through(who, waist, beside):
    """How deep the trousers come through the tunic's tail below `waist`, where nothing covers it: more than `beside` radians
    round from the front. In each clip, cm."""
    body = who.body
    v, t, w = body.data[who.tunic]
    at = body.soup([(who.tunic, [])], body.fit)[0][t].mean(axis=1)
    arms = body.bones("upperarm", "lowerarm", "hand", "clavicle")
    outside = np.hypot(at[:, 0], at[:, 1] - 0.03) > 0.08  # not the turned hem between the legs
    uncovered = (at[:, 2] < waist - 0.03) & (np.abs(np.arctan2(at[:, 0], -(at[:, 1] - 0.03))) > beside)
    tail = t[outside & uncovered & (w[t][:, :, arms].sum(axis=2).max(axis=1) < 0.5)]
    if not len(tail):
        return {clip: 0.0 for clip in body.clips}

    def measure(mats):
        q = body.soup([(who.tunic, [])], mats)[0][tail]
        p, n = q.mean(axis=1), np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
        out = p[:, :2] - [0, 0.03]
        n *= np.sign((n[:, :2] * out).sum(axis=1))[:, None] / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        facing = np.hypot(n[:, 0], n[:, 1]) > 0.5  # not the turned hem
        legs = body.bvh([(who.trousers, [])], mats)
        return cloth.through(legs, p[facing][None], n[facing][None], np.ones((1, facing.sum())), 0.0, REACH_TAIL).max()
    return worst(body, measure)


def lap_out(col):
    """How far the top layer of a wrapped front stands off the plain grid, at a column counted past one turn."""
    return 0.013 * smooth(col, COLS - 9, COLS - 1)


def lap_front(p, w):
    """A grid once round becomes a wrapped front: LAP more columns lie on top of the first ones."""
    n = cloth.normals(p)
    cols = np.arange(COLS + LAP)
    out = lap_out(cols)[None, :] * np.ones((len(p), 1))
    out *= 0.15 + 0.85 * smooth(np.arange(len(p)), 1, 5)[:, None]  # flat under the shoulder layer
    out[:, :LAP] -= 0.002
    q = np.concatenate([p, p[:, :LAP]], axis=1) + np.concatenate([n, n[:, :LAP]], axis=1) * out[..., None]
    return q, np.concatenate([w, w[:, :LAP]], axis=1)


def lap_room(col):
    """What a cord over the front must clear: the lap, eased off past its free edge."""
    c = col % COLS
    return float(max(lap_out(c), 0.013 * (1 - smooth(c, LAP - 1, LAP + 3))))


# ---------- a shoulder layer ----------

LAYER_COLS, LAYER_ROWS = 54, 10
LAYER_HOLD = 0.03
SIDES = 0.03  # metres shorter over the arms, which would come out through it when they hang in the walk
HOOD_GAP, HOOD_SLOPE = 0.010, 10.0  # under the hood's edge, and how fast the layer may spread below it
UP_INSIDE, OVER_RIM = 0.072, 0.022  # how far it goes up inside the hood behind, and past the hood's edge in front
COLLAR_SPREAD = 3.5  # and how fast it may spread below the neck without a hood
INSIDE, COLLAR_OFF = 0.020, 0.010  # the axis is in the neck when the skin is this far off all round; and the layer off that skin
OPEN_ABOVE, OPEN_DIP = 0.015, 0.05  # without a hood: its opening above the neck's joint, and lower in front
BEHIND_EARS = 0.075  # hair further forward than this much in front of the axis stays


def neck_axis(spine, neck):
    """(x, y) the shoulder layer is laid round: a third of the way from the top of the back to the neck's joint, so it stays
    over the shoulders on somebody who stoops, and in the neck of somebody who doesn't."""
    return tuple(step((2 * s + n) / 3) for s, n in zip(spine, neck))


def opening(back, front):
    """(its upper edge, how much lower that is in front), from the heights where the hood ends behind and in front: the
    layer starts inside the hood all round, so nothing shows between the two."""
    top = step(back + UP_INSIDE)
    return top, round(top - step(front + OVER_RIM), 3)


def round_neck(limit, neck):
    """How far out the layer may lie inside the hood (rows, columns). Where the axis runs inside the neck, `neck` being how
    far its skin is, the layer stands round it as a collar; it would cut through it otherwise."""
    inside = neck.min(axis=1, keepdims=True) > INSIDE
    return np.where(inside, neck + COLLAR_OFF, limit)


class Layer:
    """A shoulder layer: from the neck, inside the hood if there is one, over the shoulders and upper arms."""

    def __init__(self, who, edge):
        """`edge(a)`: the height of its lower edge at each angle, for SHOULDERS."""
        self.who, self.edge = who, edge
        self.a = np.pi + np.arange(LAYER_COLS) * TURN / LAYER_COLS  # its seam is down the back
        self.top, self.dip = self._opening()

    def _opening(self):
        if not self.who.hood:
            return step(self.who.neck[2] + OPEN_ABOVE), OPEN_DIP
        hood = self.who.body.bvh([(self.who.hood, [])], self.who.body.fit)
        heights = np.arange(self.who.neck[2] - 0.12, self.who.neck[2] + 0.12, 0.002)

        def ends(b):
            way = Vector((np.sin(b), -np.cos(b), 0))
            return next(z for z in heights if hood.ray_cast(Vector((*self.who.axis, z)), way, 0.35)[0] is not None)

        back, front = ends(np.pi), ends(0)
        print("the hood ends at", round(back, 4), "behind and", round(front, 4), "in front")
        return opening(back, front)

    def _under_hood(self, mats, heights, least, neck):
        """(heights, angles): how far out it may lie so the hood's edge rests on it instead of cutting in. Below the edge it
        always gets `least`, which clears the shoulders."""
        out = np.full((len(heights), len(self.a)), 9.0)
        hood = self.who.body.bvh([(self.who.hood, [])], mats)
        reach = np.full(out.shape, np.nan)
        for j, b in enumerate(self.a):
            way = Vector((np.sin(b), -np.cos(b), 0))
            for i, z in enumerate(heights):
                hit, _, _, far = hood.ray_cast(Vector((*self.who.axis, z)), way, 0.35)
                if hit is not None:
                    reach[i, j] = far - HOOD_GAP
        reach = np.where(np.isnan(reach), np.nan, round_neck(reach, neck))
        least = np.maximum(least, round_neck(least, neck))
        for j in range(len(self.a)):
            edge = None
            for i, z in enumerate(heights):  # from the top down
                if not np.isnan(reach[i, j]):
                    out[i, j], edge = reach[i, j], (z, reach[i, j])
                elif edge:
                    out[i, j] = max(edge[1] + HOOD_SLOPE * (edge[0] - z), least[i, j])
        return out

    def lay(self, mats):
        """Laid over one pose: (grid, metres above its edge, how much room is left under the hood)."""
        who, a = self.who, self.a

        def centre(_z):
            return who.axis

        fine = np.arange(self.top, 1.14 + who.shoulders, -0.006)
        under = who.body.bvh([(who.tunic, []), (who.arms, who.far_arms)], mats)
        skin = cloth.radii(under, centre, a, fine)
        r = cloth.never_narrower(cloth.bridge(np.maximum(skin, 0.06), 1.3, 1.2)) + 0.012
        neck = cloth.never_narrower(cloth.radii(who.body.bvh([(who.head, [])], mats), centre, a, fine))
        if not who.hood:  # closed round the neck, not standing off where the tunic's own collar was
            limit = neck + COLLAR_OFF + COLLAR_SPREAD * (self.top - fine)[:, None]
        else:
            limit = self._under_hood(mats, fine, cloth.never_narrower(skin) + 0.008, neck)
        end = self.edge(a) + who.shoulders
        begin = self.top - self.dip * smooth(np.cos(a), 0.45, 0.9)  # in front it starts under the hood's rim
        z_out, r_out, up = (np.zeros((LAYER_ROWS, LAYER_COLS)) for _ in range(3))
        for j in range(LAYER_COLS):
            keep = (fine >= end[j] - 0.003) & (fine <= begin[j])
            zz, rr = fine[keep], np.minimum(r, limit)[keep, j]
            far = np.concatenate([[0], np.cumsum(np.hypot(np.diff(zz), np.diff(rr)))])
            s = np.linspace(0, far[-1], LAYER_ROWS)
            z_out[:, j], r_out[:, j] = np.interp(s, far, zz), np.interp(s, far, rr)
            up[:, j] = far[-1] - s
        s = np.linspace(0, 1, LAYER_ROWS)[:, None]
        r_out += 0.012 * (0.5 + 0.5 * np.sin(9 * a + wave(a, 0.8)))[None] * smooth(s, 0.35, 1.0)
        for _ in range(4):
            r_out, z_out = _ease(r_out), _ease(z_out)
            most = np.stack([np.interp(-z_out[:, j], -fine, limit[:, j]) for j in range(LAYER_COLS)], axis=1)
            r_out = np.minimum(r_out, most)
        return polar(centre, np.broadcast_to(a, z_out.shape), z_out, r_out), up, most - r_out

    def fitted(self):
        """(grid in the fitting pose, weights, metres above its edge)"""
        body, names, low = self.who.body, self.who.body.names, self.who.far_arms
        p, up, spare = self.lay(body.fit)
        w = cloth.nearest(body, [(self.who.tunic, []), (self.who.arms, low)], p)
        cloth.move_weights(names, w, low + body.bones("neck", "Head"), "spine_03")
        w = cloth.spread(w, 5)
        # Arms hang in one clip and may be folded in another, so it's laid again on every pose, seen from the chest
        chest, goal = names.index("spine_03"), []
        for mats in body.frames:
            back = cloth.after(body.fit[chest], cloth.inverse(mats[chest]))
            seen = np.array([cloth.after(back, m) for m in mats])
            goal.append(mk.deform(self.lay(seen)[0].reshape(-1, 3), np.ones((p[..., 0].size, 1)),
                                  cloth.inverse(back)[None]).reshape(p.shape))
        bones = ("spine_03", "clavicle_l", "clavicle_r", "upperarm_l", "upperarm_r")
        w = cloth.closest(body, p, w, goal, bones, LAYER_HOLD)
        if self.who.hood:
            near_hood = (1 - smooth(spare, 0.0, 0.03))[..., None]  # what lies against the hood moves with it
            w = w * (1 - near_hood) + cloth.nearest(body, [(self.who.hood, [])], p) * near_hood
        return p, cloth.strongest(cloth.spread(w, 1)), up

    def sew(self, sheet, code):
        """Put it on the sheet as piece `code`, its edge folded under so it looks thick, and take away the hair it hides."""
        p, w, up = self.fitted()
        a, body = self.a, self.who.body
        if self.who.hood:
            self._clear_hair(p)
        inward = -np.stack([np.sin(a), -np.cos(a), -0.5 + 0 * a], axis=-1)[None]
        edge = np.concatenate([p, p[-1:] + inward * 0.013])
        edge_w = np.concatenate([w, w[-1:]])
        shade = np.clip(0.42 + 14 * cloth.stands_out(p), 0.05, 0.88)
        uu = np.broadcast_to(np.arange(LAYER_COLS) * TURN / LAYER_COLS * 0.2, edge.shape[:2])
        sheet.grid(cloth.unposed(edge, edge_w, body.fit), edge_w, uu, np.concatenate([up, up[-1:] - 0.012]),
                   code + np.concatenate([shade, shade[-1:] * 0]), close=True)

    def _clear_hair(self, p):
        """Hair behind the ears keeps inside the layer: what would show between it and the hood goes."""
        rows, cols = p.shape[:2]
        quads = [(i * cols + j, (i + 1) * cols + j, (i + 1) * cols + (j + 1) % cols, i * cols + (j + 1) % cols)
                 for i in range(rows - 1) for j in range(cols)]
        layer, axis, parts = cloth.bvh_of(p.reshape(-1, 3), quads), self.who.axis, self.who.parts
        behind = round(axis[1] - BEHIND_EARS, 3)
        for name in [n for n in parts if "hair_" in n]:
            v, _, w = self.who.body.data[name]
            outside = np.zeros(len(v), bool)
            for i, q in enumerate(mk.deform(v, w, self.who.body.fit)):
                away = np.array([q[0] - axis[0], q[1] - axis[1], 0])
                reach = np.linalg.norm(away)
                if q[2] < self.top and q[1] > behind and reach > 0.02:
                    hit = layer.ray_cast(Vector((*axis, q[2])), Vector(away / reach), 0.4)[3]
                    outside[i] = hit is not None and hit < reach + 0.004
            mk.keep_faces(parts[name], [not outside[list(f.vertices)].any() for f in parts[name].data.polygons])


def _ease(g):
    """Iron the creases out of a grid, all but its top and bottom rows."""
    beside = (np.roll(g, 1, axis=1) + np.roll(g, -1, axis=1)) / 2
    out = g.copy()
    out[1:-1] = g[1:-1] * 0.4 + (g[:-2] + g[2:]) * 0.15 + beside[1:-1] * 0.3
    return out


# ---------- a cord ----------

CORD, CORD_SIDES = 0.0085, 5
HANGS = 17  # rows of cloth to a cord end's full length


def cord(sheet, body, fit, w, row, code):
    """Two turns round the waist at `row`, a knot left of the middle, and two frayed ends hanging down the skirt."""
    n = cloth.normals(cloth.round_blur(fit, 1.5))
    knot = (np.radians(16) - EDGE) / TURN * COLS

    def on(k, c, lift):
        return cloth.at(fit, k, c) + cloth.at(n, k, c) * (lift + lap_room(c))

    for height, tilt in ((0.30, 0.30), (-0.40, -0.25)):
        cols = np.linspace(knot, knot + COLS, 33)
        rows = row + height + tilt * np.cos((cols - knot) / COLS * TURN)
        cloth.tube(sheet, body, [on(k, c, CORD * 0.8) for k, c in zip(rows, cols)], [cloth.at(w, k, c) for k, c in zip(rows, cols)],
                   np.full(len(cols), CORD), code + 0.3, CORD_SIDES, CORD)
    middle, out, up = on(row, knot, 0.014), cloth.at(n, row, knot), np.array([0, 0, 1.0])
    side = np.cross(up, out)
    kw = cloth.at(w, row, knot)
    loop = [middle + side * 0.019 * np.cos(t) + up * 0.017 * np.sin(t) * (1 + 0.3 * np.cos(t)) + out * 0.006 * np.sin(2 * t)
            for t in np.linspace(0, TURN, 11)]
    cloth.tube(sheet, body, loop, [kw] * len(loop), np.full(len(loop), 0.0105), code + 0.5, CORD_SIDES, CORD)
    cloth.tube(sheet, body, [middle + side * d for d in (-0.012, 0.0, 0.012)], [kw] * 3, [0.004, 0.015, 0.004], code + 0.5,
               CORD_SIDES, CORD)
    for length, start, lean in ((0.40, 0.25, 0.5), (0.30, -0.35, -0.9)):
        t = np.linspace(0, 1, 11)
        rows, cols = row + 0.3 + length * HANGS * t, knot + start + lean * t
        path = np.array([on(k, c, 0.011 + 0.004 * np.sin(s * 5)) for k, c, s in zip(rows, cols, t)])
        radius = np.full(len(t), CORD * 0.85)
        radius[-3:] = [CORD * 1.25, CORD * 0.8, CORD * 1.5]  # tied off, then frayed out
        cloth.tube(sheet, body, path, [cloth.at(w, k, c) for k, c in zip(rows, cols)], radius, code + 0.3, CORD_SIDES, CORD)


# ---------- what it hides ----------


def slim_legs(parts, kind, share, front_to=None, inner=1.0):
    """Only a slim leg is left inside the boots' tops: a long skirt hides the loose trousers' width. With `front_to`, a height,
    only the front of the thighs above it gets slimmer: that's all an apron hides. `inner` is the share left of their inner
    side in front, and half of what's taken there goes behind too: the middle of a skirt hangs between the two legs, and
    it's the inside of the leading thigh that would come through it."""
    o = parts[WORN[kind]["trousers"]]
    v = mk.positions(o)
    for side in (1, -1):
        low = (v[:, 0] * side > 0) & (v[:, 2] < 0.85)
        for z in np.unique(np.round(v[low, 2], 2)):
            ring = low & (np.round(v[:, 2], 2) == z)
            near = v[low & (np.abs(v[:, 2] - z) < 0.03)][:, :2]
            c = (near.min(axis=0) + near.max(axis=0)) / 2
            if front_to is None:
                v[ring, :2] = c + (v[ring, :2] - c) * share
            else:
                ring &= v[:, 1] < c[1]
                hidden = float(smooth(z, front_to, front_to + 0.08))
                v[ring, 1] = c[1] + (v[ring, 1] - c[1]) * (1 - (1 - share) * hidden)
                within = low & (np.round(v[:, 2], 2) == z) & ((v[:, 0] - c[0]) * side < 0)
                takes = (1 - inner) * hidden * (1 - 0.5 * smooth(v[within, 1] - c[1], -0.01, 0.03)) * (1 - smooth(z, 0.77, 0.85))
                v[within, 0] = c[0] + (v[within, 0] - c[0]) * (1 - takes)
    mk.set_positions(o, v)


def tuck(parts, kind, waist, wraps):
    """Press the tunic's flared tail flat against the trousers where an apron tied over it at `waist` hides it: as far round as
    it `wraps` (radians to each side). Left alone it holds the apron out just below the tie, like a hoop."""
    o, legs = parts[WORN[kind]["tunic"]], mk.positions(parts[WORN[kind]["trousers"]])
    v = mk.positions(o)
    tail = np.nonzero((v[:, 2] < waist) & (np.abs(v[:, 0]) < 0.3))[0]
    for i in tail:
        near = legs[np.abs(legs[:, 2] - min(v[i, 2], legs[:, 2].max() - 0.03)) < 0.03][:, :2]
        centre = (near.min(axis=0) + near.max(axis=0)) / 2
        away = v[i, :2] - centre
        r, a = np.linalg.norm(away), np.arctan2(away[0], -away[1])
        over = max(r - (float(cloth.hull_reach(near, centre, a)) + 0.004), 0)
        v[i, :2] -= away / r * over * float(smooth(waist - v[i, 2], 0.0, 0.03) * (1 - smooth(abs(a), wraps - 0.35, wraps)))
    mk.set_positions(o, v)
    # What's under the tail gives way, or its big faces let the trousers through beside the apron
    o, low = parts[WORN[kind]["trousers"]], v[tail, 2].min() + 0.02
    ring = np.nonzero(legs[:, 2] > low)[0]
    middle = (legs[ring, :2].min(axis=0) + legs[ring, :2].max(axis=0)) / 2
    away = legs[ring, :2] - middle
    r = np.linalg.norm(away, axis=1, keepdims=True)
    legs[ring, :2] -= away / r * np.minimum(UNDER_TAIL * smooth(legs[ring, 2:], low, low + 0.03), r / 2)
    mk.set_positions(o, legs)


def belt_off(who):
    """Take the tunic's own belt off from under a bib and its ties, once they're fitted over it: it isn't level with them, and
    the bib's turned sides would sink into it."""
    o = who.parts[who.tunic]
    piece, at = np.array(mk.pieces(o)), mk.positions(o)[mk.triangles(o)]
    tall = {k: np.ptp(at[piece == k][..., 2]) for k in set(piece)}
    round_ = {k: np.ptp(at[piece == k][..., 0]) for k in set(piece)}
    mk.keep_faces(o, [not (tall[k] < 0.12 and round_[k] > 0.2) for k in piece])
    who.body.data[who.tunic] = (mk.positions(o), mk.triangles(o), mk.weights(o, who.body.names))


def slim_under(parts, kind, share, hem):
    """Under a long skirt that hangs close: the legs, boots too, `share` of their width a hand above the hem and higher, where
    nobody sees them. Each leg keeps its own middle."""
    for name in (WORN[kind]["trousers"], WORN[kind]["boots"]):
        o = parts[name]
        v = mk.positions(o)
        new = v.copy()
        for side in (1, -1):
            low = (v[:, 0] * side > 0) & (v[:, 2] < 0.85) & (v[:, 2] > hem)
            for z in np.unique(np.round(v[low, 2], 2)):
                ring = low & (np.round(v[:, 2], 2) == z)
                near = v[(v[:, 0] * side > 0) & (np.abs(v[:, 2] - z) < 0.03)][:, :2]
                c = (near.min(axis=0) + near.max(axis=0)) / 2
                takes = (1 - share) * float(smooth(z, hem, hem + 0.10) * (1 - smooth(z, 0.77, 0.85)))
                new[ring, :2] = c + (v[ring, :2] - c) * (1 - takes)
        mk.set_positions(o, new)


def cover(who, legs_from):
    """Drop what a robe hides in every clip: the tunic, and the trousers above `legs_from`."""
    o = who.parts[who.trousers]
    v = mk.positions(o)
    mk.keep_faces(o, [v[list(p.vertices), 2].max() < legs_from for p in o.data.polygons])
    bpy.data.objects.remove(who.parts.pop(who.tunic))


# ---------- paint ----------


def dye(spec, key, dyes):
    """The brief's dye for one of a garment's areas, or the one it has without."""
    return np.array(dyes[spec.get(key, catalog.GARMENT_DYES[key])])
