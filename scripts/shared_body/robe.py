"""Shared body: a long wrapped wool robe, tied with cord, under a stitched shoulder layer. First made for Keeper Idrenna
(the user's choice of 2026-12-29, docs/backlog/keeper-robe.md); every setting at 0 is hers. On either body, any build.

Settings in the brief (limits: catalog.py): length, width, folds, wear, patches, stitched, and the dyes cloth, mantle, cord.
"""
import cloth
import clothes
import numpy as np
from cloth import TURN, smooth
from clothes import COLS, LAP, SPACE

SEED = 7
WAIST, HEM = 1.005, 0.27
CHEST_ROWS, SKIRT_ROWS = 6, 17
CHEST_TOP = 1.375
LEG_SLIM, LEGS_SHOW = 0.72, 0.35  # and how far above the hem the trousers are kept
LEG_CLOSE, LEGS_CLOSE = 0.5, 0.25  # the same under a robe that hangs close: less leg to make room for
ROBE, CAPE, ROPE = 0, 1, 2  # piece numbers for the painter

# The skirt before it hangs: (height, half width, half depth, middle y), and what it falls over
SKIRT_CUT = ((WAIST, 0.150, 0.122, 0.070), (0.80, 0.186, 0.164, 0.050), (0.55, 0.214, 0.198, 0.035), (HEM, 0.232, 0.222, 0.035))
FORM = ((1.03, 0.142, 0.114, 0.070), (0.90, 0.172, 0.140, 0.066), (0.78, 0.180, 0.152, 0.050), (0.50, 0.170, 0.160, 0.035),
        (0.10, 0.165, 0.160, 0.030))
THIGH, SHIN, FULL = (0.95, 0.85), (0.25, 0.30), 0.5  # the legs' share of the hem, front and back; and the shins' of that
HOLD = 0.05  # how strongly the skirt keeps to those shares instead of hanging plumb in the walk

# Where a patch may be (catalog.PATCHES): middle (metres round from the wrapped edge, height), half size, tilt, lightness
PATCHES = {
    "back_left": ((0.62, 0.66), (0.062, 0.075), 0.12, 1.25),
    "right": ((1.17, 0.47), (0.050, 0.055), -0.20, 1.18),
    "left": ((0.35, 0.56), (0.055, 0.050), 0.16, 1.20),
    "back_right": ((0.96, 0.72), (0.052, 0.062), -0.10, 1.22),
    "front_left": ((0.21, 0.48), (0.045, 0.056), -0.14, 1.20),
    "front_right": ((1.37, 0.62), (0.048, 0.050), 0.18, 1.20),
}
PATTERN = {"waist": WAIST, "hem": HEM, "rows": SKIRT_ROWS, "folds": 11, "fold_deep": 0.036, "cloth": SKIRT_CUT, "form": FORM,
           "patches": PATCHES}


def Cut(spec, kind, build):
    return clothes.Cut(PATTERN, spec, kind, build)


def chest_top(a, folded):
    """Lower at the back, and under arms folded in front; the shoulder layer's edge has to cover it everywhere, also seen
    from a little below. Behind hanging arms a low armhole would show the robe's inside."""
    side = np.abs(np.sin(a))
    return CHEST_TOP - np.maximum((0.065 if folded else 0.0) * smooth(side, 0.55, 0.95), 0.050 * smooth(-np.cos(a), 0.0, 0.5))


def cape_edge(a):
    front, back = np.maximum(np.cos(a), 0), np.maximum(-np.cos(a), 0)
    return 1.245 + 0.105 * front**0.6 - 0.045 * back**3 + 0.010 * np.sin(3 * a + 1.1) + clothes.SIDES * np.abs(np.sin(a)) ** 2


def dress(parts, names, poses, kind, spec, build):
    """The robe over the assembled parts, less what it covers."""
    cut = Cut(spec, kind, build)
    legs_from = cut.hem + (LEGS_SHOW if cut.loose else LEGS_CLOSE)
    if cut.loose:
        clothes.slim_legs(parts, kind, LEG_SLIM)
    else:
        clothes.slim_under(parts, kind, LEG_CLOSE, cut.hem - 0.06)
    who = clothes.Wearer(parts, names, poses, kind, build)
    rng = np.random.default_rng(SEED)
    sheet = cloth.Sheet(who.body)
    a0 = clothes.EDGE + np.arange(COLS) * TURN / COLS
    top = clothes.bodice(who, cut, a0, CHEST_ROWS, chest_top(a0, who.arms_folded))
    fit, bind, w, depth, sheet.measured = clothes.hung(who, cut, top, a0, THIGH, SHIN, FULL, HOLD,
                                                     legs_from=None if cut.loose else legs_from)
    lift = np.clip(0.42 + 13 * cloth.stands_out(fit) * smooth(depth, 0.0, 0.3), 0.05, 0.88)
    full, full_w = clothes.lap_front(bind, w)
    full[-1, :, 2] -= cloth.ragged(rng, COLS + LAP) * cut.wear
    u = np.broadcast_to(np.arange(COLS + LAP) * TURN / COLS * SPACE, full.shape[:2])
    v = np.where(depth > 0, cut.waist - (cut.waist - cut.hem) * depth, fit[..., 2])  # along the cloth, not where it hangs
    sheet.grid(full, full_w, u, np.concatenate([v, v[:, :LAP]], axis=1), ROBE + np.concatenate([lift, lift[:, :LAP]], axis=1))
    clothes.Layer(who, cape_edge).sew(sheet, CAPE)
    clothes.cord(sheet, who.body, fit, w, CHEST_ROWS, ROPE)
    clothes.cover(who, legs_from)
    return sheet


def paint(spec, noise, coords, dyes, kind, build):
    """Wool: shaded folds, patches with big stitches, a seam down the front, and by `wear` a frayed hem with mud up from it."""
    cut = Cut(spec, kind, build)
    u, v = coords[:, 0], coords[:, 1]
    piece = np.clip(np.floor(coords[:, 2] + 1e-4), 0, 2).astype(int)
    lift = np.clip(coords[:, 2] - piece, 0, 0.9)
    on_robe, on_cape, on_rope = (piece == k for k in (ROBE, CAPE, ROPE))
    main, mantle, rope = (clothes.dye(spec, k, dyes) for k in ("cloth", "mantle", "cord"))
    out = np.zeros((len(u), 3))
    out[on_robe] = cloth.wool(main, noise[on_robe], 0.12) * (0.58 + 0.95 * lift[on_robe])[:, None]
    # Its own cloth, between the hood's and the robe's, so the hood's edge still shows across a room
    out[on_cape] = cloth.wool(mantle * 0.6 + main * 0.45, noise[on_cape]) * (0.70 + 0.70 * lift[on_cape])[:, None]
    out[on_rope] = cloth.wool(rope * 1.5, noise[on_rope]) * cloth.twist(u, v, clothes.CORD)[on_rope][:, None]
    for p in cut.patches:
        cloth.patch(out, noise, u, v, on_robe, p.light * (0.75 + 0.6 * lift), p.at, p.half, p.tilt,
                    {"mantle": mantle, "cloth": main}[p.dye], rope * 1.7)
    out = cloth.muddy(out, noise, v - cut.hem, on_robe, 0.15, 0.30, amount=cut.wear)
    fray = on_robe & (v < cut.hem + 0.03) & (np.sin(u * 900 + noise[:, 1] * 9) > 0.35)
    out[fray] *= 1 + 0.55 * cut.wear
    if cut.wear < 0.5:  # a hem that still holds
        out[on_robe & (np.abs(v - cut.hem - 0.026) < 0.0035)] *= 0.6
    # The wrapped front: a hemmed free edge, and the shadow it throws on the layer below
    free = clothes.FREE
    out[on_robe & (u > free - 0.030)] *= 0.82
    out[on_robe & (np.abs(u - (free - 0.030)) < 0.0035)] *= 0.5
    shadow = 1 - 0.45 * np.exp(-(((u - (free - TURN * SPACE)) / 0.018) ** 2))
    out[on_robe] *= shadow[on_robe, None]
    # The shoulder layer's edge: a turned hem with a line of stitches above it
    out[on_cape & (v < 0.024)] *= 0.78
    if spec.get("stitched", True):
        out[on_cape & cloth.stitches(u, v - 0.031, TURN * 0.2 / 57, share=0.48)] = rope * 1.5
    return np.clip(out, 0.02, 1)
