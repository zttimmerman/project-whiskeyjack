"""Shared body: a working apron over a tunic: a panel tied at the waist and open behind, with or without a bib on a neck
loop, the ties in a bow at the back. Shaped live on the miller (docs/backlog/clothing-kit.md); every setting at 0 is his, on a
heavy man (`build` 1). On either body, any build.

Settings in the brief (limits: catalog.py): length, width (how far round it wraps, and how full), folds, wear, flour, bib,
and the dyes cloth and cord (the ties and the loop).
"""
import cloth
import clothes
import numpy as np
from cloth import TURN, smooth, wave
from clothes import COLS
from mathutils import Vector

SEED = 11
WAIST, HEM = 1.045, 0.555
SKIRT, BIB, TIES = 0, 1, 2  # piece numbers for the painter
ANGLES = (np.arange(COLS) - COLS // 2) * TURN / COLS  # 0 in front; the grid goes all round, the cloth doesn't
WRAPS, WRAPS_MORE = 95, 20  # degrees to each side, and what `width` adds
SPACE = 0.21  # metres of cloth per radian, for the painter

# The panel before it hangs, and what it falls over: (height, half width, half depth, middle y)
SKIRT_CUT = ((WAIST, 0.150, 0.122, 0.066), (0.845, 0.168, 0.150, 0.050), (HEM, 0.190, 0.160, 0.040))
FORM = ((1.065, 0.143, 0.115, 0.068), (0.90, 0.165, 0.140, 0.060), (0.78, 0.178, 0.152, 0.050), (0.50, 0.180, 0.155, 0.045),
        (0.10, 0.165, 0.160, 0.040))
PATTERN = {"waist": WAIST, "hem": HEM, "shortest": 0.72, "longest": 0.34, "rows": 14, "folds": 8, "fold_deep": 0.058,
           "cloth": SKIRT_CUT, "form": FORM}
SHALLOWER = 0.012  # metres the folds lose on somebody less heavy than he is, or they stand round a slim leg like a hoop
THIGH, SHIN, FULL, HOLD = (1.0, 0.80), (0.25, 0.25), 0.5, 0.4  # as robe.py's, but it keeps to its own leg
SLIM_BELOW = 0.08
APART = 1.6
THIGH_SLIM = 0.2  # the front of the loose trousers under it, which nobody sees: it would lift the apron off the knees
VALLEY = 0.018  # metres a fold may go in
BESIDE = 0.8  # the share of a fold's depth that goes, right beside a free side
THIGH_INNER = 0.3  # the share left of the thighs' inner side
KNEE = 0.55  # a hem above this takes nothing from the shins

BIB_TOP, BIB_ROWS, BIB_COLS = 1.32, 9, 17  # its top for clothes.SHOULDERS
BIB_WIDE = np.radians((44, 84))  # half of it, at the top and the waist
BIB_TOP_HALF = 0.115  # and at least this many metres to each side at the top
TAPE, THICK = 0.025, 0.004
STRAP_OFF = 0.007  # off the cloth, so it clears the collar's trim
KNOT = 2  # columns off the middle of the back

# Where flour lands: piece, middle (metres round, above the waist), half size, how thick
FLOUR = ((BIB, (0.015, 0.19), (0.11, 0.075), 0.90), (BIB, (-0.05, 0.075), (0.14, 0.055), 0.80), (SKIRT, (0.03, -0.12), (0.15, 0.09), 0.80),
         (SKIRT, (-0.07, -0.21), (0.12, 0.08), 0.75))
WIPES = ((0.165, -0.13), (-0.175, -0.115))  # and where he wipes his hands: metres round, above the waist
WHITE = np.array([0.59, 0.565, 0.51])  # flour in this light; whiter glows by a torch
GRIME = np.array([0.15, 0.12, 0.095])


def Cut(spec, kind, build):
    cut = clothes.Cut(PATTERN, spec, kind, build)
    cut.fold_deep -= SHALLOWER * (1 - build)
    return cut


def panel(spec):
    """Which of the grid's columns are cloth."""
    return np.abs(ANGLES) < np.radians(WRAPS + WRAPS_MORE * spec.get("width", 0) + 1)


# ---------- the panel ----------


def fall(cut, on):
    """The panel where it rests, hung from the waist with its sides free: (rows, COLS, 3), plain where there's no cloth."""
    a, s = ANGLES, np.linspace(0, 1, cut.rows + 1)[:, None]
    p = clothes.ovals(cut.cloth, a[None], cut.waist * (1 - s) + (cut.hem + 0.010 * wave(a, 2.6))[None] * s)
    fold = np.sin(cut.folds * a + 1.3 * wave(a, 1.3) + 0.6) * (0.8 + 0.5 * wave(a, 0.4))
    out = cut.fold_deep * fold[None] * np.minimum(1, s * 2.2 + 0.10) * on
    p[..., 0] += out * np.sin(a)
    p[..., 1] -= out * np.cos(a)
    round_ = np.arange(48) * TURN / 48
    z = np.linspace(cut.form[0][0], cut.form[-1][0], 24)[:, None] * np.ones((1, 48))
    p[:, on] = cloth.hang(p[:, on], clothes.ovals(cut.form, round_[None], z), frames=70, bend=1.0, mass=0.7, close=False)
    return p


def gathered(under, on):
    """What the tie and the legs do to the panel (clothes.hung, `shape`): small gathers, a slack roll under the tie, folds that
    rest on the thighs, and the free sides curling back."""
    out = np.stack([np.sin(ANGLES), -np.cos(ANGLES), 0 * ANGLES], axis=-1)
    first, last = np.nonzero(on)[0][[0, -1]]

    def shape(p, s):
        in_ = np.minimum(cloth.stands_out(p) + VALLEY, 0) * smooth(s, 0.1, 0.4)  # a deep fold would need as much room before the knee
        p = p - out * (in_ * on)[..., None]
        # No big fold beside a free side: up at the tie it laps over itself when the thigh lifts, and lower down it hides the border
        beside = 1 - smooth(np.minimum(np.arange(COLS) - first, last - np.arange(COLS)), 5, 9)
        p = p - out * (cloth.stands_out(p) * beside * (1 - (1 - BESIDE) * smooth(s, 0.05, 0.3)) * on)[..., None]
        p = p + cloth.normals(cloth.round_blur(p, 2)) * (
            0.0045 * np.sin(27 * ANGLES + 2.2 * wave(ANGLES, 0.9)) * (1 - smooth(s, 0.05, 0.42)) * smooth(s, -0.05, 0.05))[..., None]
        p = p + cloth.normals(cloth.round_blur(p, 2)) * (
            0.010 * np.exp(-(((s - 0.09) / 0.06) ** 2)) * (1 + 0.6 * np.sin(13 * ANGLES + 0.5)))[..., None]
        for _ in range(3):  # only what's inside a leg moves, and the cloth right beside it
            need = cloth.through(under.bvh, p, np.broadcast_to(out, p.shape), smooth(s, 0.03, 0.25) * on, 0.012)
            p = p + out * cloth.never_narrower(np.maximum(need, cloth.round_blur(need, 1.5)))[..., None] * on[:, None]
        down = s[:, 0]
        curl = (smooth(down, 0.1, 1.0) * (0.55 + 0.45 * np.sin(down * 7 + 1)))[:, None]
        for k, share in ((0, 1.0), (1, 0.45)):
            p[:, first + k] += curl * share * [[0.018, 0.010, 0]]
            p[:, last - k] += curl * share * [[-0.018, 0.010, 0]]
        return p

    return shape


def hemmed(p, w):
    """A grid with its free edges folded under, so linen looks as thick as it is: (grid, weights, 1 on the fold)."""
    across, down = np.gradient(p, axis=1), np.gradient(p, axis=0)
    n = np.cross(down, across)
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
    across /= np.linalg.norm(across, axis=-1, keepdims=True)
    down /= np.linalg.norm(down, axis=-1, keepdims=True)
    fold = np.zeros(np.add(p.shape[:2], (1, 2)))
    fold[-1], fold[:, 0], fold[:, -1] = 1, 1, 1
    p = np.concatenate([p, p[-1:] - n[-1:] * 0.006 - down[-1:] * 0.008])
    n, across = (np.concatenate([k, k[-1:]]) for k in (n, across))
    left, right = p[:, :1] - n[:, :1] * 0.006 + across[:, :1] * 0.008, p[:, -1:] - n[:, -1:] * 0.006 - across[:, -1:] * 0.008
    w = np.pad(w, ((0, 1), (1, 1), (0, 0)), "edge")
    return np.concatenate([left, p, right], axis=1), w, fold


# ---------- the body it lies on ----------


class Under:
    """The clothes under it in the fitting pose."""

    def __init__(self, who):
        self.who, body = who, who.body
        arms = body.bones("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky")
        self.trunk = [(who.tunic, arms), (who.trousers, [])]
        self.bvh = body.bvh(self.trunk, body.fit)
        self.worn = [(who.tunic, []), (who.head, [])]
        self.all = body.bvh(self.worn, body.fit)

    def centre(self, _z):
        return 0.0, 0.03

    def radii(self, angles, heights):
        return cloth.radii(self.bvh, self.centre, angles, heights)

    def seat(self, q, way, lift, everything=False):
        """The point on the clothes under `q`, seen along `way`, lifted off them; `q` itself where there's nothing."""
        way = np.array(way, float) / np.linalg.norm(way)
        hit = (self.all if everything else self.bvh).ray_cast(Vector(q + way * 0.12), Vector(-way), 0.3)[0]
        return (np.array(hit) if hit is not None else np.array(q, float)) + way * lift


def spanned(z, r):
    """Cloth stretched down a line spans its hollows: the hull of the radii `r` at the heights `z`."""
    kept = []
    for q in sorted(zip(z, r)):
        while len(kept) > 1 and (kept[-1][1] - kept[-2][1]) * (q[0] - kept[-2][0]) <= (q[1] - kept[-2][1]) * (kept[-1][0] - kept[-2][0]):
            kept.pop()
        kept.append(q)
    return np.interp(z, *zip(*kept))


def even(p, points):
    """A path resampled to evenly spaced points, its corners rounded."""
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    q = np.stack([np.interp(np.linspace(0, far[-1], points), far, p[:, i]) for i in range(3)], axis=1)
    for _ in range(3):
        q[1:-1] = q[1:-1] * 0.5 + (q[:-2] + q[2:]) * 0.25
    return q


# ---------- the bib ----------


def bib(under, waist, top):
    """(grid in the fitting pose from its top edge to the waist, share of the way across from -1 to 1)"""
    heights, angles = np.arange(top + 0.02, waist - 0.03, -0.01), np.radians(np.arange(-100, 101, 5))
    near = cloth.down_blur(under.radii(angles, heights), 1.0)
    near = np.stack([0.75 * spanned(heights, near[:, j]) + 0.25 * near[:, j] for j in range(len(angles))], axis=1)
    kernel = np.array([0.1, 0.2, 0.4, 0.2, 0.1])
    near = np.stack([np.convolve(np.pad(row, 2, "edge"), kernel, "valid") for row in near]) + 0.010
    t, x = np.linspace(0, 1, BIB_ROWS)[:, None], np.linspace(-1, 1, BIB_COLS)[None]
    corner = float(np.interp(BIB_WIDE[0], angles, near[2]))  # how far out it lies there: a slim chest takes more of a turn
    first = max(BIB_WIDE[0], min(BIB_TOP_HALF / corner, BIB_WIDE[1] * 0.75))
    a = x * (first + (BIB_WIDE[1] - first) * smooth(t, 0.15, 1.0) ** 1.2)
    z = top + (waist - top) * t - 0.012 * (1 - x**2) * (1 - t) ** 3  # its top edge sags between the straps
    i, j = (np.clip(k, 0, n - 1.001) for k, n in (((heights[0] - z) / 0.01, len(heights)), ((a - angles[0]) / np.radians(5), len(angles))))
    i0, j0 = i.astype(int), j.astype(int)
    u, v = i - i0, j - j0
    r = (near[i0, j0] * (1 - u) + near[i0 + 1, j0] * u) * (1 - v) + (near[i0, j0 + 1] * (1 - u) + near[i0 + 1, j0 + 1] * u) * v
    side = np.abs(x)
    # Pulled down from its two corners, creased between them, and slack where the belly lifts it over the tie
    pulled = sum(np.exp(-(((side - (1 - t * k)) / 0.13) ** 2)) for k in (0.45, 0.95)) * np.sin(np.pi * np.clip(t * 1.25, 0, 1))
    crease = np.sin(TURN * (1.15 * side + 0.75 * t + 0.10 * np.sin(3 * x + 1)))
    slack = np.exp(-(((t - 0.80) / 0.13) ** 2)) * (1 + 0.9 * np.sin(9 * a + 0.8) + 0.4 * np.sin(17 * a))
    r = r + 0.010 * pulled + 0.011 * crease * smooth(t, 0.10, 0.35) * (1 - smooth(t, 0.80, 1.0)) * smooth(side, 0.08, 0.35)
    r = r + 0.009 * slack + 0.004 * np.sin(27 * a + 1) * smooth(t, 0.78, 0.98) - 0.007 * smooth(side, 0.75, 1.0) * smooth(t, 0, 0.1)
    p = np.stack([r * np.sin(a), 0.03 - r * np.cos(a), z], axis=-1)
    p[-1, :, 2] -= 0.012  # its last row goes under the tie
    return p


def loop(under, on_bib):
    """The strap round the neck, sewn onto the bib's corners and seated on each shoulder: (path, which way it faces).
    `on_bib` is where it starts at the left corner and the right, two points up the bib each."""
    neck = under.who.neck
    half = [((x, y + neck[1], z + neck[2]), way) for (x, y, z), way in zip(OVER_SHOULDER, FACES)]
    path, out = [], []
    for side, sewn in zip((1, -1), on_bib):
        turn, front = np.array([side, 1, 1]), np.array((0.25, -1, 0.1)) / np.linalg.norm((0.25, -1, 0.1))
        path.append([q + front * turn * 0.004 for q in sewn])
        path[-1] += [under.seat(np.array(q) * turn, np.array(way) * turn, STRAP_OFF, True) for q, way in half]
        out.append([front * turn] * 2 + [np.array(way) * turn / np.linalg.norm(way) for _, way in half])
    path, out = (even(np.array(k[0] + k[1][-2::-1]), 29) for k in (path, out))
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    on = np.array([under.seat(q, way, STRAP_OFF, True) for q, way in zip(path, out)])
    lost = np.linalg.norm(on - path, axis=1) > 0.03
    on[lost] = path[lost]
    on[[0, 1, -2, -1]] = path[[0, 1, -2, -1]]  # those lie on the bib
    path = on.copy()
    for _ in range(3):
        path[1:-1] = path[1:-1] * 0.5 + (path[:-2] + path[2:]) * 0.25
    return path + out * np.maximum(((on - path) * out).sum(axis=1), 0)[:, None], out


# From the neck's joint, on the left: beside the collar, over the shoulder, down behind, the nape
OVER_SHOULDER = ((0.114, -0.058, -0.048), (0.115, -0.013, -0.013), (0.111, 0.037, 0.004), (0.088, 0.090, 0.004),
                 (0.042, 0.119, -0.003), (0.0, 0.127, -0.008))
FACES = ((0.2, -0.8, 0.8), (0.15, -0.3, 1), (0.1, 0.0, 1), (0.1, 0.5, 1), (0.1, 1, 0.7), (0, 1, 0.6))


# ---------- the ties ----------


def tie(under, ring, waist):
    """The tape round the waist over the panel's top edge `ring`, from the knot and back to it: (path, which way it faces)."""
    a = ANGLES
    r = np.linalg.norm(ring[:, :2] - [0, 0.03], axis=1)
    r = np.maximum(cloth.round_blur(r[None], 1.2)[0], r) + 0.009 + 0.002 * np.sin(19 * a)
    z = waist - 0.006 * np.cos(a) + 0.004 * np.sin(3 * a + 1) + 0.002 * np.sin(11 * a)
    order = np.r_[np.arange(KNOT, COLS, 2), KNOT + COLS] % COLS
    return cloth.polar(under.centre, a, z, r)[order], np.stack([np.sin(a), -np.cos(a), 0 * a], axis=-1)[order]


# The bow, from the knot: (metres aside, up, out from the back)
BOWS = (((0, 0, 0.010), (0.030, 0.012, 0.020), (0.062, 0.006, 0.026), (0.078, -0.014, 0.022), (0.060, -0.026, 0.014), (0.028, -0.012, 0.010),
         (0, -0.002, 0.010)),
        ((0, 0, 0.012), (-0.026, 0.010, 0.022), (-0.050, -0.002, 0.028), (-0.060, -0.022, 0.022), (-0.044, -0.032, 0.014),
         (-0.020, -0.014, 0.010), (0, -0.002, 0.012)))
ENDS = (((0.004, 0, 0.012), (0.016, -0.05, 0.016), (0.030, -0.12, 0.012), (0.030, -0.19, 0.012), (0.040, -0.245, 0.014)),
        ((-0.004, 0, 0.012), (-0.018, -0.04, 0.018), (-0.022, -0.10, 0.012), (-0.036, -0.165, 0.014)))
WRAP = ((0, 0.017, 0.006), (0, 0.012, 0.022), (0, -0.002, 0.026), (0, -0.014, 0.021), (0, -0.018, 0.006))


def bow(sheet, under, middle, out, w):
    """Two drooped loops and two ends from the knot at `middle`, which moves with the weights `w`."""
    body, up = under.who.body, np.array([0, 0, 1.0])
    side = np.cross(up, out)

    def path(points, n):
        p = np.array([middle + side * x + up * y + out * z for x, y, z in points])
        p = even(p, n) if n else p
        for q in p:  # clear of the clothes behind it
            hit = under.bvh.ray_cast(Vector(q + out * 0.15), Vector(-out), 0.3)[0]
            q += out * max(0.0, (np.array(hit) - q) @ out + 0.006 if hit is not None else 0.0)
        return p

    for points in BOWS:
        p = path(points, 11)
        cloth.tape(sheet, body, p, np.repeat([up * 0.9 + out * 0.3], len(p), 0), [w] * len(p), 0.020, 0.004, TIES + 0.45)
    for i, points in enumerate(ENDS):
        p = path(points, 9)
        far = (p - middle) @ out
        p += out * (np.maximum.accumulate(far) - far)[:, None]  # it hangs clear of what stands out above it
        t = np.linspace(0, 1, len(p))
        own = cloth.nearest(body, under.trunk, p)
        cloth.move_weights(body.names, own, body.bones("spine", "clavicle"), "pelvis")
        own = cloth.spread(np.repeat(own[:, None], 3, axis=1), 6)[:, 1]
        share = smooth(t, 0.1, 0.7)[:, None]
        turned = out + side * 0.5 * np.sin(t * 5 + i)[:, None]
        cloth.tape(sheet, body, p, turned, np.array(w) * (1 - share) + own * share, np.r_[np.full(len(p) - 1, 0.019), 0.024], 0.004,
                   TIES + 0.40)
    p = path(WRAP, 0)
    faces = np.array([up * 0.8 + out * 0.4, up * 0.4 + out, out, out - up * 0.4, out * 0.4 - up * 0.8])
    cloth.tape(sheet, body, p, faces, [w] * len(p), 0.024, 0.008, TIES + 0.55)


# ---------- the garment ----------


def dress(parts, names, poses, kind, spec, build):
    """The apron over the assembled parts. It takes nothing away: what it covers goes when the build drops hidden faces."""
    cut, on, wraps = Cut(spec, kind, build), panel(spec), np.radians(WRAPS + WRAPS_MORE * spec.get("width", 0))
    clothes.slim_legs(parts, kind, THIGH_SLIM, cut.hem - SLIM_BELOW, THIGH_INNER)
    if not cut.loose:
        clothes.tuck(parts, kind, cut.waist, wraps)
    who = clothes.Wearer(parts, names, poses, kind, build)
    under, body = Under(who), who.body
    sheet = cloth.Sheet(body)
    trunk = cloth.bridge(under.radii(ANGLES, np.array([0.02, 0, -0.02]) + cut.waist), 1.6)[1] + 0.006
    ring = cloth.polar(under.centre, ANGLES, np.full(COLS, cut.waist), trunk)
    shin = tuple(x * smooth(KNEE - cut.hem, 0.0, 0.2) for x in SHIN)
    fit, bind, w, depth, sheet.measured = clothes.hung(who, cut, ring[None], ANGLES, THIGH, shin, FULL, HOLD, fall(cut, on),
                                                     gathered(under, on), on, APART)
    lift = np.clip(0.42 + 13 * cloth.stands_out(fit) * smooth(depth, 0.0, 0.2), 0.05, 0.88)
    drop = cloth.ragged(np.random.default_rng(SEED), COLS, 0.006, 3, (0.010, 0.022))
    bind[-1, :, 2] -= drop * cut.wear
    v = np.where(depth > 0, cut.waist - (cut.waist - cut.hem) * depth, cut.waist)
    _sew(sheet, bind[:, on], w[:, on], np.broadcast_to(ANGLES * SPACE, v.shape)[:, on], v[:, on], SKIRT, lift[:, on])
    q = _sew_bib(sheet, under, cut) if spec.get("bib", True) else None
    path, out = tie(under, fit[0], cut.waist)
    held = cloth.nearest(body, [(who.tunic, [])], path)
    cloth.move_weights(body.names, held, body.bones("upperarm", "lowerarm", "hand", "clavicle", "neck", "Head"), "spine_03")
    cloth.tape(sheet, body, path, out, held, TAPE + 0.003 * np.sin(np.arange(len(path)) * 1.8), THICK, TIES + 0.40)
    bow(sheet, under, path[0], out[0], held[0])
    if q and not cut.loose:
        clothes.belt_off(who)
    sheet.measured |= under_it(who, [(bind, w, (np.arange(len(bind)) > 0)[:, None] * on)]  # its first row is under the tie
                               + ([(*q, np.ones(q[0].shape[:2]))] if q else []), cut.waist, wraps)
    return sheet


def under_it(who, grids, waist, wraps):
    """What comes through the panel and the bib, `grids` of (rest pose, weights, where it counts): the tunic through them, and
    the trousers through the tunic beside them."""
    arms = who.body.bones("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky")
    found = [clothes.comes_through(who.body, [(who.tunic, arms)], *grid[:2], [0, 0.03], grid[2]) for grid in grids]
    return {"tunic_through_cm": {clip: max(f[clip] for f in found) for clip in who.body.clips},
            "trousers_through_tunic_cm": clothes.tail_through(who, waist, wraps - 0.25)}


def _sew(sheet, p, w, u, v, code, lift):
    """Put a hemmed grid (rest pose) on the sheet."""
    p, w, fold = hemmed(p, w)
    u, v, lift = (np.pad(k, ((0, 1), (1, 1)), "edge") for k in (u, v, lift))
    u[:, 0], u[:, -1] = u[:, 0] + 0.008, u[:, -1] - 0.008
    v[-1] += 0.008
    sheet.grid(p, w, u, v, code + np.where(fold > 0, 0.0, lift))


def _sew_bib(sheet, under, cut):
    """The bib and its loop, put on the sheet. Returns the hemmed bib in the rest pose, and its weights."""
    who, body = under.who, under.who.body
    p = bib(under, cut.waist, BIB_TOP + who.shoulders)
    w = cloth.nearest(body, [(who.tunic, [])], p)
    cloth.move_weights(body.names, w, body.bones("upperarm", "lowerarm", "hand", "clavicle", "neck", "Head"), "spine_03")
    w = cloth.strongest(cloth.spread(np.concatenate([w, w[:, ::-1]], axis=1), 2)[:, :BIB_COLS])  # mirrored, as `spread` goes round
    out = np.linalg.norm(p[..., :2] - [0, 0.03], axis=-1)
    lift = np.clip(0.42 + 16 * (out - cloth.round_blur(np.concatenate([out, out[:, ::-1]], axis=1), 2.5)[:, :BIB_COLS]), 0.05, 0.88)
    across = np.broadcast_to(np.linspace(-1, 1, BIB_COLS), out.shape)
    bind = cloth.unposed(p, w, body.fit)
    _sew(sheet, bind, w, across * np.linspace(0.12, 0.26, BIB_ROWS)[:, None], p[..., 2], BIB, lift)
    path, faces = loop(under, [((p[1, j] + p[1, k]) / 2, p[0, j]) for j, k in ((-2, -3), (1, 2))])
    cloth.tape(sheet, body, path, faces, cloth.nearest(body, under.worn, path), 0.024, 0.004, TIES + 0.40)
    return hemmed(bind, w)[:2]


# ---------- paint ----------


def flour(spec, cut, noise, u, v, piece, lift):
    """How white each point is, 0 to 1: dusted where he leans on sacks, streaked where he wipes his hands, and more on the
    folds that stand out than between them."""
    amount = spec.get("flour", 0)
    if not amount:
        return np.zeros(len(u))
    d = np.zeros(len(u))
    for on, (x, y), (wide, high), thick in FLOUR:
        d = np.maximum(d, (piece == on) * thick * np.exp(-((((u - x) / wide) ** 2 + ((v - cut.waist - y) / high) ** 2) * 0.7)))
    ragged = (noise[:, 1] - 0.5) * 1.3 + (noise[:, 0] - 0.5) * 1.2 + (noise[:, 2] - 0.5) * 0.7
    dust = smooth(d + ragged, 0.38, 0.72) * 0.60 + smooth(d + ragged, 0.80, 1.05) * 0.27  # patches with an edge: a soft one shines like satin
    specks = smooth(noise[:, 2] + 0.18 * d, 0.70, 0.76) * smooth(d, 0.05, 0.30) * 0.5
    for x, y in WIPES:  # four fingers, dragged down
        along, across = -(v - cut.waist - y), (u - x) * (1 - 2.2 * (v - cut.waist - y)) - 0.22 * (v - cut.waist - y)
        finger = 1 - smooth(np.abs((across / 0.023) % 1 - 0.5) + (noise[:, 1] - 0.5) * 1.1, 0.24, 0.46)
        ends = smooth(along, -0.065, -0.045) * (1 - smooth(along + (noise[:, 0] - 0.5) * 0.12, 0.02, 0.10)) * (np.abs(across) < 0.046)
        dust = np.maximum(dust, (piece == SKIRT) * finger * ends * 0.68)
    return amount * np.clip(np.maximum(dust, specks) * (0.75 + 0.45 * lift), 0, 0.90)


def paint(spec, noise, coords, dyes, kind, build):
    """Linen: shaded folds, stitched hems, the grime of work by `wear`, and flour."""
    cut = Cut(spec, kind, build)
    u, v = coords[:, 0], coords[:, 1]
    piece = np.clip(np.floor(coords[:, 2] + 1e-4), 0, 2).astype(int)
    lift = np.clip(coords[:, 2] - piece, 0, 0.9)
    on_ties = piece == TIES
    main, cord = (clothes.dye(spec, k, dyes) for k in ("cloth", "cord"))
    out = cloth.linen(main, noise, u, v) * (0.54 + 0.98 * lift)[:, None]
    above = v - cut.waist
    out *= (1 - 0.45 * np.exp(-((above / 0.022) ** 2)) * ~on_ties)[:, None]  # the tie's shadow, above and below it
    # Hems: a turned edge and its line of stitches
    edge = np.minimum(np.where(piece == SKIRT, v - cut.hem, 1), np.radians(WRAPS + WRAPS_MORE * spec.get("width", 0)) * SPACE - np.abs(u))
    edge = np.where(piece == SKIRT, edge, 1)
    out[(edge < 0.020) & (edge > 0.016)] *= 0.72
    out[cloth.stitches(u + v, edge - 0.024, 0.016, half=0.002)] *= 0.62
    # Grime: rubbed in over the belly and down the front, and soaked up from the hem
    rubbed = smooth(noise[:, 0] + (noise[:, 1] - 0.5) * 0.4, 0.46, 0.70) * 0.45
    low = (1 - smooth(v - cut.hem + (noise[:, 0] - 0.5) * 0.25, 0, 0.16)) * (piece == SKIRT) * 0.65
    spots = smooth(noise[:, 1], 0.63, 0.67) * 0.35
    dirt = (np.maximum(np.maximum(rubbed, low), spots) * cut.wear * ~on_ties)[:, None]
    out = out * (1 - dirt) + GRIME * (0.8 + 0.4 * noise[:, 2:3]) * dirt * (0.6 + 0.8 * lift)[:, None]
    fray = (piece == SKIRT) & (v < cut.hem + 0.012) & (np.sin(u * 900 + noise[:, 1] * 9) > 0.2)
    out[fray] *= 1 + 0.5 * cut.wear
    white = flour(spec, cut, noise, u, v, piece, lift)[:, None]
    out = out * (1 - white) + WHITE * (0.72 + 0.50 * lift + 0.20 * (noise[:, 2] - 0.5))[:, None] * white
    # A folded tape: flat, with a line of stitches down each edge and a crease here and there
    ties = cloth.linen(cord * 0.88, noise, u, v) * (1 - 0.30 * smooth(np.abs(u), 0.0095, 0.0115))[:, None]
    ties[cloth.stitches(v, np.abs(u) - 0.0075, 0.012, half=0.0009)] *= 0.86
    ties *= (1 - 0.22 * np.exp(-((((v / 0.071 + noise[:, 0]) % 1 - 0.5) / 0.06) ** 2)))[:, None]
    out[on_ties] = (ties * (0.75 + 0.6 * lift)[:, None])[on_ties]
    return np.clip(out, 0.02, 1)
