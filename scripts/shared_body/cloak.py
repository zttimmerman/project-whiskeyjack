"""Shared body: a short shoulder cloak, pinned at the front and thrown open over the arms: it lies round the neck and over the
shoulders, its lower edge climbs from behind each arm to the pin, and the back hangs in folds behind the elbows. Shaped live
on the herb seller (docs/backlog/clothing-kit.md); every setting at 0 is hers. On either body, any build, over a loose tunic.

Settings in the brief (limits: catalog.py): length, width (how far the back reaches round), folds, wear, and the dyes cloth
and metal (the pin).

Everything over the shoulders is laid on the body, in every frame of every clip, and the weights are the ones that come
closest to all of those. Nothing is simulated: where it hangs free it's a panel in plain folds, pushed out behind the arms.
"""
import cloth
import clothes
import numpy as np
from cloth import TURN, smooth, wave
from clothes import step
from mathutils import Vector

SEED = 5
ROWS = 15
CLOTH, COLLAR, PIN = 0, 1, 2  # piece numbers for the painter

# Columns run from the pin round the left side, the back and the right side to the pin again, 0 in front. They stand close
# together where the edge drops from the arm to the hem, and closest behind, where the folds are.
OVERLAP = 0.05  # radians one front edge lies over the other
HALF = np.r_[np.linspace(-OVERLAP, 1.70, 13), np.linspace(1.80, 2.10, 6), np.linspace(2.17, np.pi, 14)]
ANGLES = np.r_[HALF, (TURN - HALF[:-1])[::-1]]
COLS = len(ANGLES)
ROUND = np.minimum(np.abs(ANGLES), np.abs(TURN - ANGLES))  # how far round from the front, on either side

BEHIND_NECK = 0.045  # metres the axis it's laid round stands behind the neck's joint
NECKLINE = (-0.017, 0.034)  # its upper edge in front, from the neck's joint, and how much higher that is behind
NECK_WIDE = 0.115  # no further out than this at the neckline
FRONT, OVER_ARM, ARM = -0.043, 0.030, 0.058  # the edge at the pin, for the shoulders' height, and how it falls to the arm
DROP, WRAPS = (1.80, 2.10), 0.16  # radians from the front between which it falls to the hem, and what `width` moves them
HEM, SHORTEST, LONGEST = 0.83, 1.00, 0.62  # below the seat; at the waist; mid-thigh: any lower, and a heel swings it out behind
CORNER = 0.035  # the hem climbs this much to its corners
SKIN_FROM = 0.115  # metres under the shoulders where the arms stop holding it out sideways
EASE = (2.4, 3.0)  # columns and rows a push eases off over
OFF = 0.011  # metres it lies off what's under it
NARROWER, WIDER = 0.24, 0.12  # share of its width the back loses below the shoulders, and what `width` gives back
FOLDS, MORE = 11, 4
FOLD_DEEP, DEEPER = 0.034, 0.014
PULLED = 0.009  # the creases that run up from the pin over the shoulders
BEHIND = 0.012  # metres it hangs clear of the arms and the seat
HOLD = 0.08  # how alike neighbouring points' weights are kept
BONES = ("pelvis", "spine_03", "clavicle_l", "clavicle_r", "upperarm_l", "upperarm_r")
ARMS = ("f_wool_sleeves", "wool_sleeves", "f_sleeves", "ranger_sleeves", "f_hands", "hands", "bare_arms", "peasant_cuffs")
THROUGH_MOST = 0.5  # cm an arm or the clothes under it may come through the cloth in any frame

RING, WIRE, NEEDLE = 0.024, 0.0050, 0.040  # the pin: half its width, how thick, half the needle's length
FADED = np.array([1.22, 1.17, 1.04])  # what sun and rain do to the shoulders
FRAYED = 0.030


class Cut:
    """The pattern's numbers with the brief's settings in. Added on, so 0 changes nothing."""

    def __init__(self, spec, kind):
        length, width, folds = (spec.get(k, 0) for k in ("length", "width", "folds"))
        self.rise = clothes.WAIST_RISE[kind]
        self.hem = HEM + self.rise + length * (HEM - SHORTEST if length < 0 else LONGEST - HEM)
        self.drop = tuple(x - WRAPS * width for x in DROP)
        self.narrower = NARROWER - WIDER * width
        self.folds, self.fold_deep = FOLDS + round(MORE * folds), FOLD_DEEP + DEEPER * folds
        self.wear = spec.get("wear", 0.5)

    @property
    def hangs(self):
        """0 where it lies over a shoulder or the chest, 1 where it hangs behind, for each column."""
        return smooth(ROUND, self.drop[0] - 0.05, self.drop[1] - 0.02)

    def edge(self, shoulders):
        """The height of its lower edge at each column, for shoulder joints at `shoulders`."""
        front = shoulders + FRONT - OVER_ARM * smooth(ROUND, 0.1, 0.8) - ARM * smooth(ROUND, 0.7, 1.45)
        hem = self.hem + CORNER * (1 - smooth(ROUND, 2.0, 2.75))
        return front + (np.minimum(hem, front) - front) * smooth(ROUND, *self.drop) + 0.010 * wave(ANGLES, 2.3)


# ---------- laying it on the body ----------


def smoothed(r, across, down=0.0):
    """Blurred round (columns wrap: the two fronts meet at the pin) and down."""
    out = cloth.round_blur(r, across)
    return cloth.down_blur(out, down) if down else out


class Fitted:
    """The cloak on one person."""

    def __init__(self, who, cut):
        self.who, self.cut, self.body = who, cut, who.body
        body = who.body
        arms = [(n, []) for n in ARMS if n in who.parts]
        low = who.far_arms
        self.over = [(who.tunic, []), *((n, low) for n, _ in arms)]  # what holds it out over the shoulders
        self.trunk = [(who.tunic, body.bones("upperarm", "lowerarm", "hand")), (who.trousers, [])]
        self.arms, self.clothes = arms, [(who.tunic, []), (who.trousers, []), (who.boots, [])]
        self.neck, self.shoulders = clothes.JOINTS[who.kind]["neck_01"], clothes.JOINTS[who.kind]["upperarm_l"]
        self.hangs = np.broadcast_to(cut.hangs, (ROWS, COLS))

    def square(self, mats):
        """The bone moves of a frame as seen with their chest square to the front and the axis at 0, 0: (moves, way back).
        Only turned about the upright, so what hangs still hangs straight down."""
        names, (x, y, z) = self.body.names, self.shoulders
        left, right = (mats[names.index("upperarm_" + s)] @ [x * m, y, z, 1] for s, m in (("l", 1), ("r", -1)))
        yaw = np.arctan2(left[1] - right[1], left[0] - right[0])
        turn = np.array([[np.cos(yaw), np.sin(yaw), 0], [-np.sin(yaw), np.cos(yaw), 0], [0, 0, 1]])
        neck = turn @ (mats[names.index("neck_01")] @ [*self.neck, 1])
        to = np.c_[turn, [-neck[0], -neck[1] - BEHIND_NECK, 0]]
        return np.array([cloth.after(to, m) for m in mats]), cloth.inverse(to)

    def heights(self, mats):
        """(the neck's joint, the shoulders') in a frame"""
        names, (x, y, z) = self.body.names, self.shoulders
        two = [(mats[names.index("upperarm_" + s)] @ [x * m, y, z, 1])[2] for s, m in (("l", 1), ("r", -1))]
        return step((mats[names.index("neck_01")] @ [*self.neck, 1])[2]), step(sum(two) / 2)

    def lay(self, mats):
        """Laid on one frame (`square`): (grid, metres down each column from the neckline)."""
        neck, shoulders = self.heights(mats)
        begin = neck + NECKLINE[0] + NECKLINE[1] * smooth(ROUND, 0.3, 2.6)
        end = self.cut.edge(shoulders)
        fine = np.arange(neck + 0.065, self.cut.hem - 0.06, -0.009)
        raw = self._reach(mats, fine, shoulders - SKIN_FROM)
        begin = self._neckline(raw, fine, begin)
        out = self._drape(raw, fine, begin)
        p, down = np.zeros((ROWS, COLS, 3)), np.zeros((ROWS, COLS))
        for j, a in enumerate(ANGLES):
            z = np.r_[begin[j], fine[(fine < begin[j]) & (fine > end[j])], end[j]]
            r = np.interp(-z, -fine, out[:, j])
            far = np.r_[0, np.cumsum(np.hypot(np.diff(z), np.diff(r)))]
            down[:, j] = np.linspace(0, far[-1], ROWS)
            z, r = np.interp(down[:, j], far, z), np.interp(down[:, j], far, r)
            p[:, j] = np.stack([r * np.sin(a), -r * np.cos(a), z], axis=-1)
        return self._behind(self._folded(p, down), mats), down

    def _reach(self, mats, fine, arms_to):
        """How far out the body reaches at each height and column: with the upper arms down to `arms_to`, below that without."""
        over, trunk = self.body.bvh(self.over, mats), self.body.bvh(self.trunk, mats)
        r = np.zeros((len(fine), COLS))
        for i, z in enumerate(fine):
            for j, a in enumerate(ANGLES):
                if z > arms_to or self.cut.hangs[j] > 0:
                    r[i, j] = cloth.last_hit(over if z > arms_to else trunk, (0, 0, z), (np.sin(a), -np.cos(a), 0), 0.45)
        return r

    def _neckline(self, raw, fine, begin):
        """Its upper edge raised to where the tunic's collar and the slope of the shoulders come out from under it."""
        wide = cloth.never_narrower(raw) > NECK_WIDE - 0.012
        slope = np.where(wide.any(axis=0), fine[wide.argmax(axis=0)], begin)
        return smoothed(np.maximum(begin, slope)[None], 1.5)[0]

    def _drape(self, raw, fine, begin):
        """Cloth over that: across hollows, never narrower further down, and close round the neck."""
        least = cloth.never_narrower(raw)
        beside = np.max([np.roll(least, k, axis=1) for k in range(-3, 4)], axis=0)
        least = np.where(ROUND < 0.35, beside, least)  # straight across the slit in the tunic's front
        r = np.maximum(least, 0.055)
        for _ in range(3):
            r = np.maximum(r, smoothed(r, 1.2, 1.7))
        r = cloth.never_narrower(smoothed(r, 1.0)) + OFF
        chest = 1 - smooth(ROUND, 0.25, 0.8)  # close to the chest under the pin, or it juts out there
        r = r * (1 - chest) + (cloth.never_narrower(smoothed(least, 2.0)) + OFF) * chest
        near = np.array([np.interp(-begin[j], -fine, least[:, j]) for j in range(COLS)])
        near = np.minimum(smoothed(np.maximum(near, smoothed(near[None], 1.5)[0])[None], 1.0)[0] + 0.012, NECK_WIDE)
        below = np.maximum(begin - fine[:, None], 0)
        r = np.minimum(r, near + (0.9 + smooth(ROUND, 0.3, 1.1)) * below)
        return np.where(below > 0.02, np.maximum(r, least + 0.008), r)

    def _folded(self, p, down):
        """The back drawn in below the shoulders and in folds that deepen to the hem; creases from the pin over the shoulders."""
        p = p.copy()
        p[..., 0] *= 1 - self.cut.narrower * smooth(down, 0.10, 0.40) * self.hangs
        phase = self.cut.folds * ANGLES + 1.5 * wave(ANGLES, 0.7)
        fold = (1.27 - 2 * np.abs(np.sin(phase / 2))) * (0.95 + 0.30 * wave(ANGLES, 1.9))
        out = self.cut.fold_deep * fold * smooth(down, 0.03, 0.45) * self.hangs
        pull = np.sin(17 * down + 4.2 * ROUND + 0.6 * np.sign(np.sin(ANGLES)))
        out = out + PULLED * pull * smooth(down, 0.03, 0.10) * smooth(ROUND, 0.12, 0.4) * (1 - smooth(ROUND, 1.3, 1.8))
        out = out + 0.007 * (1 - smooth(np.arange(COLS), 0, 3))  # one front over the other
        p[..., 0] += out * np.sin(ANGLES)
        p[..., 1] -= out * np.cos(ANGLES)
        return p

    def _behind(self, p, mats):
        """The hanging part pushed back clear of the arms and the seat, with the cloth round about."""
        way = np.broadcast_to([0.0, 1.0, 0.0], p.shape)
        need = through(self.body.bvh(self.trunk + self.arms, mats), p, way, self.hangs, BEHIND)
        return p + way * (cloth.spread_height(need) * self.hangs)[..., None]

    # ---------- weights ----------

    def fit(self):
        """(grid in the fitting pose, grid in the rest pose, weights, metres down from the neckline)"""
        body, names = self.body, self.body.names
        seen, back = self.square(body.fit)
        p, down = self.lay(seen)
        p = moved(p, back)
        w = cloth.nearest(body, self.over, p)
        cloth.move_weights(names, w, self.who.far_arms + body.bones("neck", "Head"), "spine_03")
        hang = (smooth(down, 0.15, 0.35) * self.hangs)[..., None]
        chest = np.eye(len(names))[names.index("spine_03")]
        w = cloth.spread(w, 5) * (1 - hang) + chest * hang
        goal = []
        for mats in body.frames:
            seen, back = self.square(mats)
            goal.append(moved(self.lay(seen)[0], back))
        w = cloth.closest(body, p, w, goal, BONES, HOLD)
        at_pin = (1 - smooth(ROUND, 0.10, 0.45))[None, :, None]
        w = cloth.strongest(w * (1 - at_pin) + chest * at_pin)
        bind = self._cleared(cloth.unposed(p, w, body.fit), w)
        return cloth.posed(bind, w, body.fit), bind, w, down

    def _cleared(self, bind, w):
        """Pushed out wherever a frame still brings an arm or the clothes through: back where it hangs, outwards where it lies."""
        body = self.body
        pieces = self.clothes + self.arms
        seen, back = self.square(body.fit)
        p = cloth.posed(bind, w, body.fit)
        flat = moved(p, cloth.inverse(back))
        out = np.stack([flat[..., 0], flat[..., 1], 0 * flat[..., 0]], axis=-1)
        out /= np.linalg.norm(out, axis=-1, keepdims=True)
        way = out * (1 - self.hangs[..., None]) + np.array([0, 1.0, 0]) * self.hangs[..., None]
        way = way / np.linalg.norm(way, axis=-1, keepdims=True) @ back[:, :3].T
        rest_way = np.einsum("...ij,...j->...i", np.linalg.inv(cloth._blend(w, body.fit)[0]), way)
        trees = [(m, body.bvh(pieces, m)) for m in body.frames]
        amount = np.ones(bind.shape[:2])
        height, worst = np.zeros(bind.shape[:2]), []
        for _ in range(8):
            need = np.zeros(height.shape)
            for mats, bvh in trees:
                d = np.einsum("...ij,...j->...i", cloth._blend(w, mats)[0], rest_way)
                scale = np.linalg.norm(d, axis=-1)
                now = cloth.posed(bind + rest_way * height[..., None], w, mats)
                need = np.maximum(need, through(bvh, now, d / scale[..., None], amount, 0.010) / scale)
            worst.append(round(float(need.max()), 3))
            if need.max() < 0.002:
                break
            height = np.maximum(height, eased(np.where(need > 0, height + need, 0)))
        print("cloak: worst push each round", worst, "highest", round(float(height.max()), 3))
        return bind + rest_way * height[..., None]

    # ---------- what the build checks ----------

    def through(self, bind, w):
        """How deep an arm, and the clothes under it, come through the cloth in each clip, in cm. Looked at between the grid's
        points too."""
        found = {}
        for what, pieces in (("arm_through_cloak_cm", self.arms), ("clothes_through_cloak_cm", self.clothes)):
            found[what], k = {}, 0
            for clip, count in self.body.clips.items():
                deepest = 0.0
                for mats in self.body.frames[k:k + count]:
                    p = between(cloth.posed(bind, w, mats))  # faces are flat between posed points, whatever the weights
                    deepest = max(deepest, sunk(self.body.bvh(pieces, mats), p, outward(p)))
                found[what][clip] = round(100 * deepest, 1)
                k += count
        return found


def moved(p, m):
    """A grid moved by one bone move (3, 4)."""
    return p @ m[:, :3].T + m[:, 3]


def between(g):
    """A grid with the points halfway between its rows and columns added."""
    for axis in (0, 1):
        g = np.moveaxis(g, axis, 0)
        out = np.zeros((2 * len(g) - 1, *g.shape[1:]))
        out[::2], out[1::2] = g, (g[:-1] + g[1:]) / 2
        g = np.moveaxis(out, 0, axis)
    return g


def through(bvh, p, way, amount, clear):
    """cloth.through, looked at halfway between the grid's points too: cloth bends round an arm, and its faces cut the corner."""
    ways = between(way)
    ways /= np.linalg.norm(ways, axis=-1, keepdims=True)
    fine = np.pad(cloth.through(bvh, between(p), ways, between(amount), clear), 1)
    return np.max([fine[1 + i: fine.shape[0] - 1 + i, 1 + j: fine.shape[1] - 1 + j] for i in (-1, 0, 1) for j in (-1, 0, 1)], axis=0)[::2, ::2]


def eased(h):
    """The heights with the cloth beside them drawn along, over less of it than cloth.spread_height takes: a push for one
    elbow mustn't widen the whole shoulder."""
    for axis, ease in ((1, EASE[0]), (0, EASE[1])):
        n = np.arange(h.shape[axis])
        fall = np.exp(-(((n[:, None] - n) / ease) ** 2) / 2)
        h = np.moveaxis((np.moveaxis(h, axis, -1)[..., None, :] * fall).max(axis=-1), -1, axis)
    return h


def tiles(rows, cols):
    """The triangles of an open grid."""
    n = np.arange(rows * cols).reshape(rows, cols)
    a, b, c, d = (k.ravel() for k in (n[:-1, :-1], n[1:, :-1], n[1:, 1:], n[:-1, 1:]))
    return np.concatenate([np.stack([a, b, c], axis=1), np.stack([a, c, d], axis=1)])


def outward(p):
    """An open grid's normals, facing out."""
    n = np.cross(np.gradient(p, axis=0), np.gradient(p, axis=1))
    return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)


def sunk(bvh, p, way, reach=0.10):
    """The deepest any point of a grid lies inside the body: how far out along `way` it has to go to get out. A point with
    the body beyond it, but not round it, isn't inside: an arm may swing past the cloth's edge."""
    deepest = 0.0
    for q, d in zip(p.reshape(-1, 3), way.reshape(-1, 3)):
        hit, normal, _, far = bvh.ray_cast(Vector(q), Vector(d), reach)
        if hit is not None and normal.dot(Vector(d)) > 0:
            deepest = max(deepest, far)
    return deepest


def through_errors(measured):
    """Cloaks that something comes through, in words: `measured` is what the build says of each garment."""
    said = {"arm_through_cloak_cm": "an arm comes", "clothes_through_cloak_cm": "the clothes under it come"}
    return [f"{name}: {words} {cm} cm through it in {clip}, over {THROUGH_MOST}" for name, m in measured.items()
            for what, words in said.items() for clip, cm in m.get(what, {}).items() if cm > THROUGH_MOST]


# ---------- the garment ----------


class Sheet(cloth.Sheet):
    """A sheet whose painter reads, on the cloak, metres along its edge and up from it: the edge runs round the arms, so no
    row or column follows it."""

    def __init__(self, body):
        super().__init__(body)
        self.painted = []

    def grid(self, p, w, u, v, code, close=False, near=None):
        first = len(self.uv)
        super().grid(p, w, u, v, code, close)
        near = np.stack([u, v], axis=-1).reshape(-1, 2) if near is None else near.reshape(-1, 2)
        start = self.count - len(near)
        self.painted += [near[np.array(face) - start] for face in self.faces[first:]]

    def build(self, name, names):
        o = super().build(name, names)
        values = np.concatenate([np.array(self.painted), np.array(self.code)[..., None]], axis=-1)
        o.data.attributes["quilt"].data.foreach_set("vector", values.astype(np.float32).ravel())
        return o


def to_edge(p):
    """For each point of the grid: (metres along the lower edge to the spot nearest it, metres from it)."""
    edge = p[-1]
    fine = np.linspace(0, COLS - 1, COLS * 6)
    line = np.stack([np.interp(fine, np.arange(COLS), edge[:, k]) for k in range(3)], axis=1)
    along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    far = np.linalg.norm(p[..., None, :] - line, axis=-1)
    i = far.argmin(axis=-1)
    return np.stack([along[i], np.take_along_axis(far, i[..., None], axis=-1)[..., 0]], axis=-1)


def dress(parts, names, poses, kind, spec, build):
    """The cloak over the assembled parts. It takes nothing away: what it covers goes when the build drops hidden faces."""
    cut, who = Cut(spec, kind), clothes.Wearer(parts, names, poses, kind, build)
    fitted, sheet = Fitted(who, cut), Sheet(who.body)
    p, bind, w, down = fitted.fit()
    sheet.measured = fitted.through(bind, w)
    print("cloak:", sheet.measured)
    lift = cloth.down_blur(_stands_out(p), 1.0)
    lift = np.clip(0.42 + 13 * lift, 0.05, 0.88)
    near = to_edge(p)
    torn = cloth.ragged(np.random.default_rng(SEED), COLS, 0.007, 4, (0.012, 0.028)) * cut.wear * fitted.hangs[-1]
    bind[-1, :, 2] -= torn
    n = outward(cloth.posed(bind, w, who.body.fit))
    # Its edge folded under, so it looks as thick as wool is
    turned = cloth.posed(bind, w, who.body.fit)[-1:] - n[-1:] * 0.010 + (p[-2:-1] - p[-1:]) * 0.12
    u = np.broadcast_to(ANGLES * 0.2, down.shape)
    grid = np.concatenate([bind, cloth.unposed(turned, w[-1:], who.body.fit)])
    pad = ((0, 1), (0, 0))
    under = np.concatenate([near, near[-1:] - [0, 0.012]])
    sheet.grid(grid, np.concatenate([w, w[-1:]]), np.pad(u, pad, "edge"), np.concatenate([down, down[-1:] + 0.012]),
               CLOTH + np.pad(lift, pad), near=under)
    _collar(sheet, who, p, w, u)
    _pin(sheet, who, p, w)
    return sheet


def _stands_out(p):
    """How far each point stands out from the cloth beside it."""
    n = outward(np.stack([smoothed(p[..., k], 3) for k in range(3)], axis=-1))
    return ((p - np.stack([smoothed(p[..., k], 3) for k in range(3)], axis=-1)) * n).sum(axis=-1)


COLLAR_ROLL = ((0.010, -0.018), (0.017, -0.004), (0.013, 0.010), (0.000, 0.013), (-0.008, 0.002))  # out and up from the neckline


def _collar(sheet, who, p, w, u):
    """The neckline turned over in a soft roll."""
    away = p[0, :, :2] - p[0, :, :2].mean(axis=0)
    away /= np.linalg.norm(away, axis=1, keepdims=True)
    soft = 1 + 0.25 * np.sin(9 * ANGLES + 1.0)
    roll = np.stack([np.c_[p[0, :, :2] + away * (out * soft)[:, None], p[0, :, 2] + up] for out, up in COLLAR_ROLL[::-1]])
    ww = np.repeat(w[:1], len(roll), axis=0)
    shade = np.broadcast_to(np.array([0.10, 0.62, 0.75, 0.50, 0.12])[:, None], roll.shape[:2])
    v = np.broadcast_to((np.arange(len(roll)) * 0.012)[:, None], roll.shape[:2])
    sheet.grid(cloth.unposed(roll, ww, who.body.fit), ww, u[:len(roll)], v, COLLAR + shade)


def _pin(sheet, who, p, w):
    """A ring and the needle through it, over the overlap. On the chest's bone alone, so it stays round."""
    body, bone = who.body, np.eye(len(who.body.names))[who.body.names.index("spine_03")]
    at = min(ROWS - 1, 5)
    middle, n = (p[at, 0] + p[at, -1]) / 2, outward(p)[at, 0]
    side = np.cross([0, 0, 1.0], n)
    side /= np.linalg.norm(side)
    up = np.cross(n, side)
    t = np.linspace(0, TURN, 13)
    lying = cloth.bvh_of(p.reshape(-1, 3), tiles(*p.shape[:2]))
    round_it = [middle + side * RING * np.cos(k) + up * RING * np.sin(k) for k in t]
    far = [lying.ray_cast(Vector(q + n * 0.05), Vector(-n), 0.10)[3] for q in round_it]
    middle = middle + n * (max(0.05 - d for d in far if d is not None) + WIRE * 0.9)  # flat on the highest cloth under it
    ring = [middle + side * RING * np.cos(k) + up * RING * np.sin(k) for k in t]
    cloth.tube(sheet, body, ring, [bone] * len(ring), np.full(len(ring), WIRE), PIN + 0.45, 5, WIRE)
    needle = [middle + (side * 0.85 + up * 0.52) * NEEDLE * k + n * (0.006 - 0.004 * k * k) for k in (-1, -0.33, 0.33, 1)]
    cloth.tube(sheet, body, needle, [bone] * 4, [0.0048, 0.0030, 0.0028, 0.0012], PIN + 0.6, 4, WIRE)


# ---------- paint ----------


def paint(spec, noise, coords, dyes, kind, _build):
    """Worn wool: faded over the shoulders, a turned hem in big stitches, and by `wear` mud and frayed threads up from it."""
    cut = Cut(spec, kind)
    along, above = coords[:, 0], coords[:, 1]
    piece = np.clip(np.floor(coords[:, 2] + 1e-4), 0, 2).astype(int)
    lift = np.clip(coords[:, 2] - piece, 0, 0.9)
    on, pin = piece == CLOTH, piece == PIN
    main, metal = clothes.dye(spec, "cloth", dyes), np.array(dyes[spec.get("metal", "iron")])
    out = cloth.wool(main, noise, 0.16) * (0.60 + 0.92 * lift)[:, None]
    worn = smooth(noise[:, 0] + (lift - 0.42) * 0.6, 0.42, 0.72) * smooth(above, 0.05, 0.30)
    out *= 1 + (FADED - 1) * (worn * (0.5 + cut.wear) * ~pin)[:, None]
    out = cloth.muddy(out, noise, above, on, 0.07, 0.20, amount=cut.wear * 0.8)
    out[on & (above < 0.020)] *= 0.80
    out[on & (np.abs(above - 0.020) < 0.0025)] *= 0.62
    out[on & cloth.stitches(along, above - 0.027, 0.024, half=0.0026, share=0.5)] = main * 1.9
    fray = on & (above < FRAYED * (0.3 + noise[:, 0]) * cut.wear) & (np.sin(along * 800 + noise[:, 1] * 9) > 0.45)
    out[fray] *= 1.5
    shine = 0.75 + 1.9 * lift + 0.5 * np.cos(coords[:, 0] / WIRE)
    out[pin] = (metal * shine[:, None] * [1.06, 1.0, 0.90] * (0.75 + 0.5 * noise[:, 1:2]))[pin]
    return np.clip(out, 0.02, 1)
