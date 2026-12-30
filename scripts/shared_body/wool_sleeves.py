"""Shared body: loose wool sleeves over the packs' skin-tight ones, which read as bare, muscular arms.

A plain tube round each arm's bones in the rest pose, a little wider than the arm under it and the same all the way to a
hemmed cuff, with soft rings where the wool bunches. It takes the tight sleeve's weights, and what it covers of that sleeve
is dropped: the glove below the cuff stays. Fits either body.
"""
import cloth
import faces
import meshkit as mk
import numpy as np
from cloth import TURN, smooth

COLS, ROWS = 11, 21
FROM, TO = 0.13, 0.96  # along the arm: 0 the shoulder joint, 1 the wrist; the tops go under a robe or shoulder layer
WIDE = ((0.13, 0.042), (0.22, 0.045), (0.30, 0.046), (0.52, 0.048), (0.74, 0.043), (0.96, 0.041))  # along, radius
BUNCH = 0.0035  # how far the rings stand out
KEEP_FROM = 0.90  # the tight sleeve is kept from here on
CUFF = 0.022  # the hem's depth


def rings(t, a):
    """Soft folds running half round the arm: closest together at the elbow and above the cuff."""
    near = 0.35 + np.exp(-(((t - 0.49) / 0.10) ** 2)) + 0.8 * np.exp(-(((t - 0.80) / 0.08) ** 2))
    return near * np.sin(t * 52 + 1.3 * np.sin(a + t * 9) + 0.8 * np.sin(2 * a + 1.0))


def dress(parts, names, poses, body, _spec, build):
    """Both sleeves as one part, over the tight ones in `parts`."""
    tight = next(n for n in ("f_sleeves", "ranger_sleeves") if n in parts)
    under = cloth.Body({tight: parts[tight]}, names, poses)
    sheet = cloth.Sheet(under)
    arms = faces.ARMS[body]
    shoulder, elbow, wrist = arms
    t = np.linspace(FROM, TO, ROWS)
    a = np.arange(COLS) * TURN / COLS
    x = shoulder[0] + (wrist[0] - shoulder[0]) * t
    r = np.interp(t, *np.array(WIDE).T)[:, None] + BUNCH * rings(t[:, None], a[None])
    for side in (1, -1):
        middle = np.stack([np.interp(x, [shoulder[0], elbow[0], wrist[0]], [p[k] for p in arms]) for k in (1, 2)], axis=1)
        ring = np.stack([np.cos(a), np.sin(a)], axis=1)
        p = np.zeros((ROWS + 1, COLS, 3))
        p[:-1, :, 0] = side * x[:, None]
        p[:-1, :, 1:] = middle[:, None] + ring[None] * r[..., None]
        p[-1] = p[-2] - np.stack([np.full(COLS, side * 0.012), *(ring * 0.011).T], axis=1)  # the cuff turned in
        if build:  # the arm inside is thicker or thinner
            p = p + faces.build(p.reshape(-1, 3), build, body).reshape(p.shape)
        w = cloth.strongest(cloth.spread(cloth.nearest(under, [(tight, [])], p, under.rest), 2))
        length = (x[-1] - np.r_[x, x[-1] - 0.012])[:, None]  # metres above the cuff
        shade = np.r_[0.5 + 0.35 * rings(t[:, None], a[None]) / 1.6, np.zeros((1, COLS))]
        u = np.broadcast_to(a * 0.05 + (side > 0) * 0.5, p.shape[:2])
        if side > 0:  # wound the other way, so it faces out
            p, w, shade = p[:, ::-1], w[:, ::-1], shade[:, ::-1]
        sheet.grid(p, w, u, np.broadcast_to(length, p.shape[:2]), np.clip(shade, 0, 0.9), close=True)
    sheet.measured = {"widest_cm": round(float(r.max()) * 200, 1)}
    v = np.abs(mk.positions(parts[tight])[:, 0])
    keep = shoulder[0] + (wrist[0] - shoulder[0]) * KEEP_FROM
    mk.keep_faces(parts[tight], [v[list(p.vertices)].min() > keep for p in parts[tight].data.polygons])
    return sheet


def paint(spec, noise, coords, dyes, _body, _build):
    """Wool in the brief's `cloth` dye, lit on the rings, with a stitched cuff."""
    above, shade = coords[:, 1], np.clip(coords[:, 2], 0, 0.9)
    out = cloth.wool(dyes[spec.get("cloth", "peat")], noise) * (0.72 + 0.62 * shade)[:, None]
    out[above < CUFF] *= 0.75
    sewn = cloth.stitches(coords[:, 0], above - CUFF, 0.016, 0.0028)
    out[sewn] = np.array(dyes[spec["leather"]]) * 1.3 if "leather" in spec else out[sewn] * 1.7
    return np.clip(out * (0.75 + 0.25 * smooth(above, 0, 0.012))[:, None], 0.02, 1)
