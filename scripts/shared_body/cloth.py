"""Shared body: the cloth steps any generated garment is made of. A garment is a short module with its own numbers
(robe.py, wool_sleeves.py) put together from the kit's pieces (clothes.py), which call these; nothing here knows about one garment.

1. Measure the body in the pose it stands in all day (`Body`, `radii`), and span its hollows (`bridge`).
2. Let the hanging part fall with Blender's cloth simulation (`hang`), from a cut and over a form that are both plain
   numbers: no clip or body goes in, so a changed clip can't change the folds.
3. Weight it from the clothes it covers (`nearest`, `spread`) and, below the belt, from hips to legs (`leg_weights`).
   Then bend those weights towards how the cloth should hang in every frame (`plumb`, `follow`).
4. Undo the pose with those weights, then play every frame of every clip and push out what a leg would come through
   (`make_room`). This step is smooth: a small change in a clip moves the cloth a little.
5. Collect grids and cords into one mesh (`Sheet`, `tube`), each corner carrying what the painter needs.

A grid is (rows, columns, ...), row 0 at the top. Axes are the build's: x across, -y out of the front, z up, metres.
Angles run from the front (0) round the character's left side.
"""
import bpy
import meshkit as mk
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

TURN = 2 * np.pi
LEVEL = np.array([1.0, 1.0, 4.0])  # cloth that rises shows more than cloth that hangs a little too far out
REACH = 0.30  # no leg stands further out of the cloth than this
MOST_ROOM = 0.16
NORMAL = "fit_normal"  # the attribute that carries a generated part's normals to the export


def smooth(x, low, high):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def wrap(a):
    return (a + np.pi) % TURN - np.pi


def wave(a, seed):
    """An uneven ripple round a garment, from -1 to 1: a few fixed sines, so nothing is random and nothing repeats."""
    return (np.sin(2 * a + seed) + 0.7 * np.sin(3 * a + 2.1 * seed) + 0.5 * np.sin(5 * a + 0.7 * seed)) / 2.2


# ---------- the body under the garment ----------


class Body:
    """The assembled parts in any frame of the clips. Garments are fitted in `fit`, the first idle frame."""

    def __init__(self, parts, names, poses):
        self.names = names
        self.frames = [m for clip in sorted(poses) for m in poses[clip]]
        self.clips = {clip: len(poses[clip]) for clip in sorted(poses)}
        self.fit = poses["idle"][0]
        self.rest = np.tile(np.eye(3, 4), (len(names), 1, 1))
        self.data = {k: (mk.positions(o), mk.triangles(o), mk.weights(o, names)) for k, o in parts.items()}

    def bones(self, *starts):
        return [i for i, n in enumerate(self.names) if n.startswith(starts)]

    def soup(self, pieces, mats):
        """Posed (vertices, triangles, weights) of [(part, bones to leave out)]."""
        v, t, w, start = [], [], [], 0
        for part, without in pieces:
            pv, pt, pw = self.data[part]
            if without:
                pt = pt[pw[:, without].sum(axis=1)[pt].max(axis=1) < 0.5]
            v.append(mk.deform(pv, pw, mats))
            t.append(pt + start)
            w.append(pw)
            start += len(pv)
        return np.vstack(v), np.vstack(t), np.vstack(w)

    def bvh(self, pieces, mats):
        v, t, _ = self.soup(pieces, mats)
        return bvh_of(v, t)


def bvh_of(v, t):
    return BVHTree.FromPolygons([tuple(map(float, p)) for p in v], [tuple(map(int, x)) for x in t])


def last_hit(bvh, start, direction, reach):
    """How far along the ray the last surface facing away lies (where the body ends), or 0."""
    at, far = 0.0, 0.0
    start, direction = Vector(start), Vector(direction)
    for _ in range(24):
        hit, normal, _, d = bvh.ray_cast(start + direction * at, direction, reach - at)
        if hit is None:
            break
        at += d + 1e-4
        if normal.dot(direction) > 0:
            far = at
        if at >= reach:
            break
    return far


def radii(bvh, centre, angles, heights, reach=0.45):
    """(heights, angles): the body's outer radius from the axis `centre(z)`."""
    out = np.zeros((len(heights), len(angles)))
    for i, z in enumerate(heights):
        cx, cy = centre(z)
        for j, a in enumerate(angles):
            out[i, j] = last_hit(bvh, (cx, cy, z), (np.sin(a), -np.cos(a), 0), reach)
    return out


def round_blur(r, width):
    """Gaussian blur round the body (columns wrap), `width` in columns."""
    n = r.shape[1]
    d = np.minimum(np.arange(n), n - np.arange(n))
    k = np.exp(-((d / width) ** 2) / 2)
    k = (k / k.sum()).reshape(-1, *[1] * (r.ndim - 2))
    return sum(np.roll(r, i, axis=1) * k[i] for i in range(n))


def down_blur(r, width):
    x = np.arange(r.shape[0])
    k = np.exp(-(((x[:, None] - x[None]) / width) ** 2) / 2)
    return np.einsum("ij,j...->i...", k / k.sum(axis=1, keepdims=True), r)


def bridge(r, width, down=0.0):
    """Cloth spans hollows: blur, but never go inside the body."""
    for _ in range(3):
        b = round_blur(r, width)
        if down:
            b = down_blur(b, down)
        r = np.maximum(r, b)
    b = round_blur(r, width * 0.6)
    return down_blur(b, down) if down else b


def never_narrower(r):
    """Cloth hangs from the widest point above it (row 0 is the top)."""
    return np.maximum.accumulate(r, axis=0)


def hull_reach(xy, centre, angles):
    """How far out a cloth pulled tight round the points `xy` (n, 2) lies at each angle: it goes straight across hollows, so
    from thigh to thigh too. `centre` must be among them."""
    n = np.arange(180) * TURN / 180
    away = np.stack([np.sin(n), -np.cos(n)])
    held = ((np.asarray(xy) - centre) @ away).max(axis=0)  # the furthest point each way
    facing = np.cos(np.asarray(angles)[..., None] - n)
    return np.where(facing > 0.05, held / np.maximum(facing, 0.05), np.inf).min(axis=-1)


# ---------- grids ----------


def polar(centre, a, z, r):
    c = np.array([centre(h) for h in z.ravel()]).reshape(*z.shape, 2)
    return np.stack([c[..., 0] + r * np.sin(a), c[..., 1] - r * np.cos(a), z], axis=-1)


def normals(p):
    """Outward normals of a grid whose columns wrap."""
    q = np.concatenate([p[:, -1:], p, p[:, :1]], axis=1)
    n = np.cross(np.gradient(q, axis=0), np.gradient(q, axis=1))
    return (n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9))[:, 1:-1]


def stands_out(p, near=3):
    """How far each point stands out from (+) or in from (-) the cloth beside it, in metres: what lights a fold."""
    middle = p[..., :2].mean(axis=1, keepdims=True)
    r = np.linalg.norm(p[..., :2] - middle, axis=-1)
    return down_blur(r - round_blur(r, near), 1.2)


def finer(p, times=3):
    """A grid with `times` as many points each way, on its faces (its last row and column stay the last)."""
    for axis in (0, 1):
        n = p.shape[axis]
        at_ = np.linspace(0, n - 1, (n - 1) * times + 1)
        i = np.minimum(at_.astype(int), n - 2)
        t = (at_ - i).reshape([-1 if k == axis else 1 for k in range(p.ndim)])
        p = np.take(p, i, axis) * (1 - t) + np.take(p, i + 1, axis) * t
    return p


def laid_open(p, centre, least=0.55, close=False):
    """A panel (or with `close`, a tube) whose folds don't double back: seen from `centre`, one for all rows or one each, its
    columns keep their order, at least `least` of the usual step apart. How far out they lie stays, so a fold that lapped over
    itself becomes one with a steep side."""
    centre, cols = np.asarray(centre, float), p.shape[1]
    away = p[..., :2] - centre
    a, r = np.unwrap(np.arctan2(away[..., 0], -away[..., 1]), axis=1), np.linalg.norm(away, axis=-1)
    step = TURN / cols if close else (a[:, -1] - a[:, 0]).mean() / (cols - 1)
    if close:  # its neighbours past the seam are the other end's
        a = np.concatenate([a - TURN, a, a + TURN], axis=1)
    gap = least * step * np.arange(a.shape[1])
    first = np.array([_in_order(row) for row in a - gap]) + gap
    if np.abs(first - a).max() < 1e-12:
        return p
    # The rows above and below give way too, or the fold would step sideways from one row to the next
    new = np.array([_in_order(row) for row in a + down_blur(first - a, 1.0) - gap]) + gap
    new = new[:, cols:2 * cols] if close else new
    return np.stack([centre[..., 0] + r * np.sin(new), centre[..., 1] - r * np.cos(new), p[..., 2]], axis=-1)


def no_shelf(p, least=0.6):
    """Hanging cloth whose rows all lie below one another, at least `least` of the usual drop apart: a shelf right under the
    tie tips over when a thigh lifts it."""
    z = p[..., 2].copy()
    drop = least * float((z[0] - z[-1]).mean()) / (len(z) - 1)
    for k in range(1, len(z)):
        z[k] = np.minimum(z[k], z[k - 1] - drop)
    return np.concatenate([p[..., :2], z[..., None]], axis=-1)


def _in_order(row):
    """The nearest numbers to `row` that never go down (each run that does becomes its mean)."""
    runs = []
    for x in row:
        runs.append([x, 1])
        while len(runs) > 1 and runs[-2][0] > runs[-1][0]:
            (a, n), (b, m) = runs[-2:]
            runs[-2:] = [[(a * n + b * m) / (n + m), n + m]]
    return np.concatenate([np.full(n, x) for x, n in runs])


def cuts_itself(p, close=False, least=0.005):
    """How far down a grid cuts through itself, in metres: the rows where an edge goes through a face it doesn't belong to, and
    comes out at least `least` beyond it on both sides. Less is a crease nobody sees."""
    rows, cols = p.shape[:2]
    n = np.arange(rows * cols).reshape(rows, cols)
    if close:
        n = np.concatenate([n, n[:, :1]], axis=1)
    a, b, c, d = (k.ravel() for k in (n[:-1, :-1], n[1:, :-1], n[1:, 1:], n[:-1, 1:]))
    tris = np.concatenate([np.stack([a, b, c], axis=1), np.stack([a, c, d], axis=1)])
    edges = np.concatenate([np.stack([n[:, :-1].ravel(), n[:, 1:].ravel()], axis=1), np.stack([a, b], axis=1), np.stack([a, c], axis=1)])
    v = p.reshape(-1, 3)
    p0, e1, e2 = v[tris[:, 0]], v[tris[:, 1]] - v[tris[:, 0]], v[tris[:, 2]] - v[tris[:, 0]]
    low, high = v[tris].min(axis=1), v[tris].max(axis=1)
    hit = set()
    for i, j in edges:
        start, way = v[i], v[j] - v[i]
        near = np.nonzero(((low <= np.maximum(v[i], v[j])) & (high >= np.minimum(v[i], v[j]))).all(axis=1)
                          & ~np.isin(tris, (i, j)).any(axis=1))[0]
        if not len(near):
            continue
        h = np.cross(way, e2[near])
        det = (e1[near] * h).sum(axis=1)
        flat = np.abs(det) < 1e-14
        det[flat] = 1
        s = start - p0[near]
        u, q = (s * h).sum(axis=1) / det, np.cross(s, e1[near])
        w, t = (q @ way) / det, (e2[near] * q).sum(axis=1) / det
        # `det` is the edge against the face's normal, twice its area long
        deep = np.abs(det) / np.maximum(np.linalg.norm(np.cross(e1[near], e2[near]), axis=1), 1e-12) * np.minimum(t, 1 - t)
        if (~flat & (deep >= least) & (u >= 0) & (w >= 0) & (u + w <= 1) & (t >= 0) & (t <= 1)).any():
            hit.add(i // cols)
    return len(hit) * float(np.linalg.norm(np.diff(p, axis=0), axis=-1).mean())


def iron(p, row, col, rows, cols):
    """Take the folds out round one place, as a patch sewn on does. Sizes are half extents, in rows and columns."""
    n = p.shape[1]
    down = np.abs(np.arange(len(p)) - row) / rows
    across = np.abs((np.arange(n) - col + n / 2) % n - n / 2) / cols
    flat = (1 - smooth(down, 1.0, 2.2))[:, None] * (1 - smooth(across, 1.0, 2.0))[None]
    return p + (round_blur(p, cols * 0.9) - p) * flat[..., None]


# ---------- hanging ----------


def _scratch(name, v, faces):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, p)) for p in v], [], faces)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def _quads(rows, cols, close=True):
    return [(i * cols + j, (i + 1) * cols + j, (i + 1) * cols + (j + 1) % cols, i * cols + (j + 1) % cols)
            for i in range(rows - 1) for j in range(cols if close else cols - 1)]


def hang(cut, form, pinned=2, frames=60, stiffness=30, bend=4.0, mass=0.6, gap=0.008, close=True):
    """Let a tube of cloth fall over a form with Blender's cloth simulation, and return the grid where it rests.

    `cut` is its grid before it hangs, held by its first `pinned` rows (not a tube but a panel with free sides if it doesn't
    `close`); `form` the grid it can't go through. The outcome
    jumps with the smallest change in either, so feed it plain numbers, never the posed body."""
    scene, frame = bpy.context.scene, bpy.context.scene.frame_current
    rows, cols = cut.shape[:2]
    cloth = _scratch("cloth_hang", cut.reshape(-1, 3), _quads(rows, cols, close))
    solid = _scratch("cloth_form", form.reshape(-1, 3), _quads(*form.shape[:2]))
    solid.modifiers.new("Collision", "COLLISION")
    solid.collision.thickness_outer, solid.collision.cloth_friction = gap, 12
    against = bpy.data.collections.new("cloth_against")
    against.objects.link(solid)
    cloth.vertex_groups.new(name="pin").add(list(range(pinned * cols)), 1.0, "REPLACE")
    sim = cloth.modifiers.new("Cloth", "CLOTH")
    s, c = sim.settings, sim.collision_settings
    s.quality, s.mass, s.air_damping = 10, mass, 4
    s.tension_stiffness = s.compression_stiffness = stiffness
    s.shear_stiffness, s.bending_stiffness = stiffness / 3, bend
    s.vertex_group_mass = "pin"
    c.collection, c.collision_quality, c.distance_min, c.use_self_collision = against, 4, 0.006, False
    sim.point_cache.frame_start, sim.point_cache.frame_end = 1, frames
    for f in range(1, frames + 1):
        scene.frame_set(f)
    me = cloth.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    v = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get("co", v)
    for o in (cloth, solid):
        bpy.data.meshes.remove(o.data)
    bpy.data.collections.remove(against)
    scene.frame_set(frame)
    return v.reshape(rows, cols, 3).astype(float)


# ---------- weights ----------


def nearest(body, pieces, p, mats=None):
    """The weights of the closest spot on some of the body's parts, in the fitting pose or another."""
    v, t, w = body.soup(pieces, body.fit if mats is None else mats)
    bvh = bvh_of(v, t)
    flat = p.reshape(-1, 3)
    out = np.zeros((len(flat), w.shape[1]))
    for i, q in enumerate(flat):
        hit, _, face, _ = bvh.find_nearest(Vector(q))
        share = 1 / (np.linalg.norm(v[t[face]] - np.array(hit), axis=1) + 1e-5)
        out[i] = (w[t[face]] * (share / share.sum())[:, None]).sum(axis=0)
    return out.reshape(*p.shape[:-1], -1)


def spread(w, times):
    """Average each point's weights with its neighbours' (columns wrap)."""
    for _ in range(times):
        up, down = np.concatenate([w[:1], w[:-1]]), np.concatenate([w[1:], w[-1:]])
        w = (2 * w + up + down + np.roll(w, 1, axis=1) + np.roll(w, -1, axis=1)) / 6
    return w


def strongest(w, keep=mk.MAX_INFLUENCES):
    """What the file will hold: four bones a point. The fifth's share is taken off them all, so a bone fades out from one
    point to the next; dropped at full share, it would leave a crease in the cloth there."""
    w = np.maximum(w - np.sort(w, axis=-1)[..., -keep - 1, None], 0)
    return w / w.sum(axis=-1, keepdims=True)


def sharpest(body, fit, w):
    """The sharpest turn down a grid in any frame, in metres: how far a point is off the line through the rows beside it."""
    rest, worst = unposed(fit, w, body.fit), 0.0
    for mats in body.frames:
        p = posed(rest, w, mats)
        worst = max(worst, float(np.linalg.norm(p[2:] - 2 * p[1:-1] + p[:-2], axis=-1).max()))
    return worst


def lesser_shin(names, w, amount):
    """Where both shins pull on a point, hand the lesser one's share to the thighs, in place, `amount` of it (0 to 1). Both
    shins, both thighs and the hips are five bones, and `strongest` would take so much off the rest that a raised thigh
    creases the cloth."""
    shins = [names.index("calf_l"), names.index("calf_r")]
    less = w[..., shins].min(axis=-1) * amount
    for side in "lr":
        w[..., names.index("calf_" + side)] -= less
        w[..., names.index("thigh_" + side)] += less


def move_weights(names, w, sources, target, share=1.0):
    """Hand `share` of some bones' weight to another, in place."""
    for i in sources:
        w[..., names.index(target)] += w[..., i] * share
        w[..., i] *= 1 - share


def leg_weights(names, a, depth, thigh=(0.8, 0.8), shin=(0.25, 0.25), full=0.75, side_blend=1.0):
    """Cloth hanging from the hips: `depth` 0 at the belt, 1 at the hem. `thigh` is the legs' share of it at the hem, in
    front and behind, all of it from
    `full` down; `shin` how much of that the shins take. Each side follows its own leg, blended across the middle."""
    back = smooth(-np.cos(a), -0.4, 0.8)
    left = 0.5 + 0.5 * np.clip(np.sin(a) * side_blend, -1, 1)
    leg = (thigh[0] + (thigh[1] - thigh[0]) * back) * smooth(depth, 0.02, full)
    low = (shin[0] + (shin[1] - shin[0]) * back) * smooth(depth, 0.5, 1.0)
    out = np.zeros((*depth.shape, len(names)))
    out[..., names.index("pelvis")] = 1 - leg
    for side, share in (("l", left), ("r", 1 - left)):
        out[..., names.index("thigh_" + side)] = leg * share * (1 - low)
        out[..., names.index("calf_" + side)] = leg * share * low
    return out


def through(bvh, p, way, amount, clear, reach=REACH):
    """How far each point has to move along `way` to leave the body and clear it. `way` is one unit vector per point."""
    need = np.zeros(p.shape[:2])
    for i, j in zip(*np.nonzero(amount > 0.05)):
        q, d = Vector(p[i, j]), Vector(way[i, j])
        far = last_hit(bvh, q, d, reach)
        if far:
            need[i, j] = far + clear
        else:
            hit, _, _, below = bvh.ray_cast(q, -d, clear)
            need[i, j] = clear - below if hit is not None else 0
    return need


def plumb(body, fit, pieces, radial, amount, bone="pelvis"):
    """Where heavy cloth should be in each frame: hanging straight down, moved with `bone` but not turned by it, and
    pushed out only where the body is. [grid per frame]"""
    i, top = body.names.index(bone), fit[0].mean(axis=0)
    held = np.r_[unposed(top, np.eye(len(body.names))[i], body.fit), 1]
    out = []
    for mats in body.frames:
        p = fit + mats[i] @ held - top
        push = never_narrower(spread_height(through(body.bvh(pieces, mats), p, radial, amount, 0.012))) * amount
        out.append(p + radial * push[..., None])
    return out


def follow(body, fit, w, goal, bones, pieces, radial, amount, hold=0.01, rounds=4, even=3):
    """Weights over `bones` that bring the cloth closest to `goal` (a grid per frame, from `plumb` or laid again on each
    pose), and still leave it at `fit` in the fitting pose.

    Where the body still comes through, that frame asks for more, and it's solved again. `hold` keeps the weights near
    the ones they start from, so neighbours stay alike: higher is stiffer and stretches less."""
    trees, goal = [body.bvh(pieces, m) for m in body.frames], np.array(goal)
    for k in range(rounds):
        now = closest(body, fit, w, goal, bones, hold, even)
        rest = unposed(fit, now, body.fit)
        for f, (mats, bvh) in enumerate(zip(body.frames, trees) if k < rounds - 1 else ()):
            goal[f] += radial * (spread_height(through(bvh, posed(rest, now, mats), radial, amount, 0.012)) * amount)[..., None]
    return now


def shares(bones, steps):
    """Every way to split a whole over `bones` bones in `steps` equal steps: (ways, bones)."""
    return np.array(_splits(bones, steps)) / steps


def _splits(bones, whole):
    if bones == 1:
        return [[whole]]
    return [[k, *rest] for k in range(whole + 1) for rest in _splits(bones - 1, whole - k)]


def closest(body, fit, w, goal, bones, hold=0.01, even=3, steps=8, rounds=8):
    """Weights over `bones` that bring the cloth closest to `goal` (a grid per frame) and leave it at `fit` in the fitting
    pose. Every split over the bones is tried at every point, because where an arm turns far between two poses there's
    no downhill way to the best one. `hold` is as for `follow`; `even` smooths the result."""
    ids = [body.names.index(b) for b in bones]
    mats, goal, ways = np.array(body.frames)[:, ids], np.array(goal), shares(len(ids), steps)
    fitting = np.einsum("kb,bij->kij", ways, body.fit[ids])
    undo = np.linalg.inv(fitting[:, :, :3])
    moves = np.einsum("kb,fbij->fkij", ways, mats)
    cost = np.zeros((*fit.shape[:2], len(ways)))
    for r, row in enumerate(fit):
        rest = np.einsum("kij,ckj->cki", undo, row[:, None] - fitting[None, :, :, 3])
        for f, m in enumerate(moves):
            at_frame = np.einsum("kij,ckj->cki", m[:, :, :3], rest) + m[None, :, :, 3]
            cost[r] += ((at_frame - goal[f, r][:, None]) ** 2 @ LEVEL) / len(goal)
    start = w[..., ids] / np.maximum(w[..., ids].sum(axis=-1, keepdims=True), 1e-9)
    x = start
    for _ in range(rounds):  # each point settles between its own best and what the cloth round it does
        beside = spread(x, 2)
        x = ways[np.argmin(cost + hold * ((ways - beside[..., None, :]) ** 2).sum(axis=-1), axis=-1)]
    full = np.zeros(w.shape)
    full[..., ids] = spread(x, even)
    return full


def after(b, a):
    """The bone move (3, 4) that does `a`, then `b`."""
    return np.c_[b[:, :3] @ a[:, :3], b[:, :3] @ a[:, 3] + b[:, 3]]


def inverse(m):
    turn = np.linalg.inv(m[:, :3])
    return np.c_[turn, -turn @ m[:, 3]]


def _blend(w, mats):
    m = np.einsum("...b,bij->...ij", w, mats)
    return m[..., :3], m[..., 3]


def posed(p, w, mats):
    m, t = _blend(w, mats)
    return np.einsum("...ij,...j->...i", m, p) + t


def unposed(p, w, mats):
    """Back to the rest pose: the inverse of each point's blended bone move."""
    m, t = _blend(w, mats)
    return np.einsum("...ij,...j->...i", np.linalg.inv(m), p - t)


# ---------- clearing the legs ----------


def make_room(body, bind, w, pieces, radial, radius, amount, clear=0.012, rounds=6, above=True, flared=1.0, settle=False):
    """Push the cloth out wherever a frame of a clip brings the body through it. Returns the grid in the rest pose.

    Each point only moves straight out from the axis (`radial`, in the fitting pose; along the normals it would crumple),
    by one height, and the heights are spread to the cloth round about (and `above`, or only beside and below, so it hangs
    straight from its top row to there), so folds ride on it unchanged. `flared` is `tent`'s, `radius` the
    cloth's without its folds, `amount` fades the push (0 at the belt). With `settle` it stops once a round gains nothing:
    near the belt only part of a push is made, and each further round would only spread the rest wider."""
    out_way = np.einsum("...ij,...j->...i", np.linalg.inv(_blend(w, body.fit)[0]), radial)
    trees = [(m, body.bvh(pieces, m)) for m in body.frames]
    height, worst = np.zeros(bind.shape[:-1]), []
    for _ in range(rounds):
        need = np.zeros(height.shape)
        now = bind + out_way * height[..., None]
        for mats, bvh in trees:
            p, m = posed(now, w, mats), _blend(w, mats)[0]
            d = np.einsum("...ij,...j->...i", m, out_way)
            scale = np.linalg.norm(d, axis=-1)
            d /= scale[..., None]
            need = np.maximum(need, through(bvh, p, d, amount, clear) / scale)
        worst.append(round(float(need.max()), 3))
        if need.max() < 0.003 or (settle and len(worst) > 1 and worst[-1] >= worst[-2]):
            break
        height = np.minimum(np.maximum(height, spread_height(height + need, above) * amount), MOST_ROOM)
    top = np.unravel_index(height.argmax(), height.shape)
    print("make_room: worst push each round", worst, "highest", round(float(height.max()), 3), "at row, column", top)
    return bind + out_way * (tent(radius + height, flared) - radius)[..., None]


def skirt_report(body, fit, bind, w, pieces, radial, amount):
    """What a hanging piece must keep to, in cm, over every frame of every clip: how deep a leg comes through it, how far
    its hem rises behind her, and how deep its folds are."""
    deepest, rises, k = {}, {}, 0
    behind = fit[-1, :, 1] > fit[-1, :, 1].mean()
    for clip in body.clips:
        deepest[clip] = rises[clip] = 0.0
        for mats in body.frames[k:k + body.clips[clip]]:
            p = posed(bind, w, mats)
            deepest[clip] = max(deepest[clip], through(body.bvh(pieces, mats), p, radial, amount, 0.0).max())
            rises[clip] = max(rises[clip], (p - fit)[-1, behind, 2].max())
        k += body.clips[clip]
    cm = {name: {c: round(float(v) * 100, 1) for c, v in found.items()} for name, found in
          (("leg_through_cm", deepest), ("back_hem_rises_cm", rises))}
    folds = np.abs(stands_out(fit)[len(fit) // 2:])
    return cm | {"fold_depth_cm": round(float(np.percentile(folds, 90)) * 200, 1)}


def spread_height(h, above=True):
    """The least smooth cover of the heights: each one eases off over the points around it, or only beside and below it."""
    best = h.copy()
    for step in range(1, 13):
        fall = np.exp(-((step / 4.2) ** 2) / 2)
        for way in (step, -step):
            best = np.maximum(best, np.roll(h, way, axis=1) * fall)
    h, best = best, best.copy()
    for step in range(1, 9):
        fall = np.exp(-((step / 4.0) ** 2) / 2)
        best[step:] = np.maximum(best[step:], h[:-step] * fall)
        if above:
            best[:-step] = np.maximum(best[:-step], h[step:] * fall)
    return best


def tent(r, flared=1.0):
    """Heavy cloth hangs straight from its top row to wherever it's held widest, and plumb below that. `flared` above 1 is a
    skirt cut to widen lower down: it stays closer above and opens towards that point."""
    line = np.linspace(0, 1, len(r))[:, None]
    out = r.copy()
    for k in range(1, len(r)):
        if flared == 1.0:  # in this order: rounding differently changes the bytes of characters already approved
            held = (r[k] - r[0]) * line[:k] / line[k]
        else:
            held = (r[k] - r[0]) * (line[:k] / line[k]) ** flared
        out[:k] = np.maximum(out[:k], r[0] + held)
    out = down_blur(never_narrower(out), 0.8)
    out[0] = r[0]
    return out


# ---------- meshes ----------


class Sheet:
    """Collects grids and tubes into one part. Each face corner carries what the painter reads: (u, v) in metres on the
    cloth, and a code, the piece's number plus its shade (0 dark to 0.9 light)."""

    def __init__(self, body):
        self.body = body
        self.v, self.w, self.faces, self.uv, self.code = [], [], [], [], []
        self.count = 0
        self.measured = {}  # what the build reports about the garment

    def grid(self, p, w, u, v, code, close=False):
        """A grid of points in the rest pose. `u`, `v` and `code` per point; `close` joins the last column to the first."""
        rows, cols = p.shape[:2]
        self.v.append(p.reshape(-1, 3))
        self.w.append(w.reshape(-1, w.shape[-1]))
        for i in range(rows - 1):
            for j in range(cols if close else cols - 1):
                k = (j + 1) % cols
                quad = [(i, j), (i + 1, j), (i + 1, k), (i, k)]
                last = close and k == 0
                for tri in ([quad[0], quad[1], quad[2]], [quad[0], quad[2], quad[3]]):
                    self.faces.append([self.count + a * cols + b for a, b in tri])
                    self.uv.append([(u[a, b] if not (last and b == 0) else u[a, -1] + (u[a, -1] - u[a, 0]) / (cols - 1), v[a, b])
                                    for a, b in tri])
                    self.code.append([code[a, b] for a, b in tri])
        self.count += rows * cols

    def build(self, name, names):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(p) for p in np.vstack(self.v)], [], self.faces)
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        src = me.uv_layers.new(name="src")
        flat = np.array(self.uv)
        flat[..., 0] += 10 * np.floor(np.array(self.code) + 1e-4)  # the packer merges what overlaps, so keep pieces apart
        src.data.foreach_set("uv", flat.astype(np.float32).ravel())
        coords = me.attributes.new("quilt", "FLOAT_VECTOR", "CORNER")
        values = np.concatenate([np.array(self.uv), np.array(self.code)[..., None]], axis=-1)
        coords.data.foreach_set("vector", values.astype(np.float32).ravel())
        mk.set_weights(o, names, np.vstack(self.w))
        self._light(o)
        return o

    def _light(self, o):
        """Give the part the normals it has in the fitting pose, turned back to the rest pose, for the export to use. The
        game turns the rest pose's normals with the bones, and cloth fitted over folded arms is crumpled in the rest pose:
        its own normals there put hard dark patches on it."""
        w = np.vstack(self.w)
        p, t = posed(np.vstack(self.v), w, self.body.fit), np.array(self.faces)
        face = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
        n = np.zeros_like(p)
        for k in range(3):
            np.add.at(n, t[:, k], face)
        n = np.einsum("nij,nj->ni", np.linalg.inv(_blend(w, self.body.fit)[0]), n / np.linalg.norm(n, axis=1, keepdims=True))
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        o.data.attributes.new(NORMAL, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", n.astype(np.float32).ravel())


def at(grid, row, col):
    """Read a grid (rows, wrapping columns, ...) between its points."""
    i, j = int(np.clip(np.floor(row), 0, len(grid) - 2)), int(np.floor(col))
    s, t = np.clip(row - i, 0, 1), col - j
    n = grid.shape[1]
    a, b = j % n, (j + 1) % n
    return (grid[i, a] * (1 - t) + grid[i, b] * t) * (1 - s) + (grid[i + 1, a] * (1 - t) + grid[i + 1, b] * t) * s


def tube(sheet, body, path, weights, radius, code, sides=5, thick=0.0085):
    """A cord along points in the fitting pose. `radius` per point; `thick` sets the scale of its painted twist."""
    path, w = np.array(path), strongest(np.array(weights))
    along = np.gradient(path, axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    up = np.array([0, 0, 1.0]) if abs(along[:, 2]).mean() < 0.7 else np.array([0, -1.0, 0])
    one = np.cross(along, up)
    one /= np.linalg.norm(one, axis=1, keepdims=True)
    two = np.cross(along, one)
    turn = np.arange(sides) * TURN / sides
    ring = one[:, None] * np.cos(turn)[None, :, None] + two[:, None] * np.sin(turn)[None, :, None]
    p = path[:, None] + ring * np.array(radius)[:, None, None]
    ww = np.repeat(w[:, None], sides, axis=1)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    u = np.broadcast_to(turn * thick, (len(path), sides))
    v = np.broadcast_to(far[:, None], (len(path), sides))
    sheet.grid(unposed(p, ww, body.fit), ww, u, v, np.full((len(path), sides), float(code)), close=True)


def tape(sheet, body, path, out, weights, width, thick, code):
    """A flat strip along points in the fitting pose, facing `out` (a direction per point). `width` per point, or one for all;
    `thick` is how far its middle stands over its edges. It has no back: closed all round, its smooth shading made it a hose.
    The painter reads metres across it, from its middle, and metres along it."""
    path, out, w = np.array(path), np.array(out, float), strongest(np.array(weights))
    along = np.gradient(path, axis=0)
    side = np.cross(along, out)
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    up = np.cross(side, along)
    up /= np.linalg.norm(up, axis=1, keepdims=True)
    half = np.broadcast_to(width, len(path))[:, None] / 2
    p = np.stack([path + side * half - up * thick / 2, path + up * thick / 2, path - side * half - up * thick / 2], axis=1)
    ww = np.repeat(w[:, None], 3, axis=1)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    u = np.concatenate([half, 0 * half, -half], axis=1)
    sheet.grid(unposed(p, ww, body.fit), ww, u, np.broadcast_to(far[:, None], u.shape), np.full(u.shape, float(code)))


def ragged(rng, cols, uneven=0.013, tears=6, deep=(0.03, 0.055), margin=8):
    """How much further each column of a hem hangs: short uneven tatters, and a few longer tears."""
    drop = rng.uniform(-uneven, uneven, cols)
    for j in rng.choice(np.arange(margin, cols - margin), tears, replace=False):
        drop[j] += rng.uniform(*deep)
    return drop


# ---------- paint ----------
# Colours are sRGB (n, 3). `noise` is the painter's (broad, middling, fine), 0 to 1.


def wool(dye, noise, blotch=0.22):
    """Heavy, uneven cloth: broad wear, fine nap and weave flecks."""
    fleck = 1 + (noise[:, 2] - 0.5) * 0.55 + (noise[:, 1] - 0.5) * 0.5
    broad = 1 + np.clip((noise[:, 0] - 0.5) * 1.3, -blotch, blotch)
    return np.array(dye)[None, :] * (fleck * broad)[:, None]


def linen(dye, noise, u, v):
    """Coarse undyed linen: thicker threads both ways, and hardly any nap."""
    slub = 0.05 * np.sin(u * 1900 + noise[:, 1] * 14) + 0.05 * np.sin(v * 1700 + noise[:, 1] * 11)
    broad = np.clip((noise[:, 0] - 0.5) * 0.8, -0.14, 0.14)
    return np.array(dye)[None, :] * (1 + slub + broad + (noise[:, 2] - 0.5) * 0.30 + (noise[:, 1] - 0.5) * 0.25)[:, None]


def stitches(along, off, spacing, half=0.0035, share=0.34):
    """Where a running stitch shows: `off` metres from its line, `along` it."""
    return (np.abs(off) < half) & (np.abs((along / spacing) % 1 - 0.5) < share / 2)


def patch(out, noise, u, v, where, light, middle, half, tilt, dye, thread):
    """Sew a patch on: its own dye, a dark rim, and big stitches over the edge. `where` masks the piece it's on."""
    x, y = u - middle[0], v - middle[1]
    x, y = x * np.cos(tilt) + y * np.sin(tilt), -x * np.sin(tilt) + y * np.cos(tilt)
    edge = np.maximum(np.abs(x) - half[0], np.abs(y) - half[1]) + (noise[:, 1] - 0.5) * 0.008
    inside = where & (edge < 0)
    out[inside] = wool(dye, noise[inside]) * light[inside, None]
    out[where & (np.abs(edge) < 0.004)] *= 0.5
    along = np.where(np.abs(x) / half[0] > np.abs(y) / half[1], y, x)
    sewn = where & (edge < 0.007) & (edge > -0.011) & (np.abs((along / 0.019) % 1 - 0.5) < 0.17)
    out[sewn] = thread


def muddy(out, noise, height, where, soaked, splashed, mud=(0.105, 0.088, 0.075), amount=1):
    """Mud up from a hem: soaked dark for `soaked` metres, splashes above for `splashed`. `height` is above the hem;
    `amount` from 0 (clean) to 1."""
    wet = (1 - smooth(height + (noise[:, 0] - 0.5) * 0.35, 0, soaked)) * 0.85
    drops = smooth(noise[:, 1], 0.60, 0.66) * (1 - smooth(height, splashed * 0.3, splashed)) * 0.6
    share = (np.maximum(wet, drops) * where * amount)[:, None]
    return out * (1 - share) + np.array(mud) * (0.8 + 0.5 * noise[:, 2:3]) * share


def twist(u, v, thick=0.0085, lay=0.020):
    """A rope's strands: how light each point is, dark between two strands."""
    return 0.50 + 0.70 * np.abs(((v / lay + u / (TURN * thick)) % 1) - 0.5) * 2
