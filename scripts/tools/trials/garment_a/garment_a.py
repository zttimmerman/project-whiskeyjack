"""Trial garment A (spike-garment-two-ways, route 1): a long wool over-robe for a shared-body character, by script.

How it works, and what a second garment would reuse:
1. Pose the dressed body in the first idle frame and shoot rays outwards from an axis inside it: that gives the body's
   radius for every direction and height. Cloth hangs from its widest point, so a hanging piece never gets narrower
   on the way down (`hang`).
2. Lay grids over those radii (wrapped robe, shoulder layer), then add folds, sag and a ragged hem from a seeded table.
3. Weights: the body's own, taken from the nearest cloth and smoothed over the grid. Below the belt they grade from the
   hips to the thighs, with a little shin at the back.
4. Undo the pose with those weights, so the garment sits in the rest pose. Then play every frame of every clip and
   push out any point the body comes through (`make_room`).
5. Cord, knot and tassels ride on the finished robe and copy its weights.
6. Drop what the robe covers. `paint` colours it all from coordinates each corner carries.
Axes are the build's: x across, -y out of her front, z up, metres. Angles run from her front (0) round her left side.
"""
import bpy
import meshkit as mk
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

PARTS = ("f_robe",)
SEED = 7
TURN = 2 * np.pi
COLS, LAP = 72, 5  # columns once round, and how many more the front lies over itself
EDGE = np.radians(-14)  # where the under layer starts; the top layer ends LAP columns past it
WAIST = 1.005
CHEST_ROWS, SKIRT_ROWS = 8, 21
HEM = 0.27
FOLD = 0.036  # how far the deepest folds stand out at the hem
CLEAR, REACH, MOST_ROOM = 0.012, 0.30, 0.16  # room between cloth and what's under it
HIPS_WIDE, HEM_WIDE = (0.165, 0.165), (0.265, 0.25)  # the skirt's least half width across and front to back
SKIRT_FULL = 0.55  # height where the skirt reaches its hem width
THIGH, SHIN_FRONT, SHIN_BACK = 0.80, 0.25, 0.50  # share of the legs in the hem's weights, and of that, the shin's
CAPE_COLS, CAPE_ROWS = 56, 9
CAPE_NECK = 1.54
CORD, CORD_SIDES = 0.0085, 5
SLEEVE_CUT = 0.21  # metres from the middle, in the rest pose
ROBE, CAPE, ROPE = 0, 1, 2  # piece ids for the painter


def smooth(x, low, high):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def wrap(a):
    return (a + np.pi) % TURN - np.pi


# ---------- the body under the garment ----------


class Body:
    def __init__(self, parts, names, poses):
        self.names = names
        self.frames = [m for clip in sorted(poses) for m in poses[clip]]
        self.fit = poses["idle"][0]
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
        return BVHTree.FromPolygons([tuple(p) for p in v], [tuple(x) for x in t])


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
    """Gaussian blur round the body (columns wrap)."""
    n = r.shape[1]
    d = np.minimum(np.arange(n), n - np.arange(n))
    k = np.exp(-((d / width) ** 2) / 2)
    return np.real(np.fft.ifft(np.fft.fft(r, axis=1) * np.fft.fft(k / k.sum()), axis=1))


def down_blur(r, width):
    x = np.arange(r.shape[0])
    k = np.exp(-(((x[:, None] - x[None]) / width) ** 2) / 2)
    return (k / k.sum(axis=1, keepdims=True)) @ r


def bridge(r, width, down=0.0):
    """Cloth spans hollows: blur, but never go inside the body."""
    for _ in range(3):
        b = round_blur(r, width)
        if down:
            b = down_blur(b, down)
        r = np.maximum(r, b)
    b = round_blur(r, width * 0.6)
    return down_blur(b, down) if down else b


def hang(r):
    """Never narrower further down (row 0 is the top)."""
    return np.maximum.accumulate(r, axis=0)


# ---------- grids ----------


def polar(centre, a, z, r):
    c = np.array([centre(h) for h in z.ravel()]).reshape(*z.shape, 2)
    return np.stack([c[..., 0] + r * np.sin(a), c[..., 1] - r * np.cos(a), z], axis=-1)


def grid_normals(p):
    down, across = np.gradient(p, axis=0), np.gradient(p, axis=1)
    n = np.cross(down, across)
    return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)


def folds(rng, count, a, depth_at):
    """Hanging folds: uneven ridges round the skirt, each with its own angle, width, lean and starting height."""
    out = np.zeros(np.broadcast(a, depth_at).shape)
    base = np.arange(count) * TURN / count
    for k in range(count):
        middle = base[k] + rng.uniform(-0.3, 0.3) * TURN / count
        width = TURN / count * rng.uniform(0.16, 0.27)
        size, lean, start = rng.uniform(0.6, 1.25), rng.uniform(-0.12, 0.12), rng.uniform(-0.15, 0.25)
        off = wrap(a - middle - lean * depth_at) / width
        out += size * np.exp(-(off**2) / 2) * smooth(depth_at, start, 1.0)
    return out


def robe_shape(body, rng):
    arms = body.bones("upperarm", "lowerarm", "hand")
    trunk = body.bvh([("f_loose_tunic", arms)], body.fit)
    v, _, w = body.soup([("f_loose_tunic", [])], body.fit)
    v = v[w[:, arms].sum(axis=1) < 0.3]
    hs = np.arange(0.92, 1.46, 0.03)
    mid = np.array([(v[np.abs(v[:, 2] - h) < 0.03, 1].min() + v[np.abs(v[:, 2] - h) < 0.03, 1].max()) / 2 for h in hs])
    mid = down_blur(mid[:, None], 1.5)[:, 0]
    foot_y = 0.03

    def centre(z):
        return (0.0, float(np.interp(z, np.r_[SKIRT_FULL, hs], np.r_[foot_y, mid])))

    a0 = EDGE + np.arange(COLS) * TURN / COLS
    side = np.abs(np.sin(a0))
    top = 1.375 - 0.075 * smooth(side, 0.55, 0.95) - 0.055 * smooth(-np.cos(a0), 0.0, 0.5)
    # Chest: heights differ by column, so read the radii off a fine table
    fine = np.arange(1.40, 0.88, -0.01)
    trunk_r = bridge(radii(trunk, centre, a0, fine), 1.6, 1.0)

    def read(z):
        return np.stack([np.interp(-z[:, j], -fine, trunk_r[:, j]) for j in range(COLS)], axis=1)

    s = np.linspace(0, 1, CHEST_ROWS + 1)[:-1, None]
    chest_z = top * (1 - s) + WAIST * s
    slack = 0.004 + 0.012 * np.exp(-(((chest_z - (WAIST + 0.055)) / 0.035) ** 2))  # it bags a little over the cord
    chest_r = read(chest_z) + slack
    # Skirt: from the cord to the hem, over the seat, then hanging
    hem = HEM + 0.018 * np.sin(a0 * 2 + 0.8) + 0.012 * np.sin(a0 * 5 + 2.0)
    s = np.linspace(0, 1, SKIRT_ROWS + 1)[:, None] ** 0.94
    skirt_z = WAIST * (1 - s) + hem * s
    down = smooth(WAIST - skirt_z, 0.05, WAIST - SKIRT_FULL)
    waist_r = read(np.full((1, COLS), WAIST)) - 0.004
    ax = HIPS_WIDE[0] + (HEM_WIDE[0] - HIPS_WIDE[0]) * down
    ay = HIPS_WIDE[1] + (HEM_WIDE[1] - HIPS_WIDE[1]) * down
    oval = 1 / np.sqrt((np.sin(a0) / ax) ** 2 + (np.cos(a0) / ay) ** 2)
    open_out = smooth(WAIST - skirt_z, 0.0, 0.17)
    skirt_r = waist_r * (1 - open_out) + np.maximum(oval, read(np.maximum(skirt_z, 0.89)) * open_out) * open_out
    skirt_r = hang(skirt_r)
    r = np.vstack([chest_r, skirt_r])
    z = np.vstack([chest_z, skirt_z])
    depth = np.clip((WAIST - z) / (WAIST - HEM), 0, 1)
    fold = folds(rng, 12, a0[None], depth) * smooth(depth, 0.12, 0.6)  # flat at the hips, where her hands swing
    gather = 0.0035 * np.cos(a0 * 24 + 1.0) * np.exp(-(((z - WAIST) / 0.05) ** 2))  # pinched by the cord
    r = r + gather
    return centre, a0, r, z, depth, fold


def robe_weights(body, p, a0, depth):
    """Trunk weights from the tunic, then hips to thighs (and a little shin) below the cord."""
    names = body.names
    w = nearest(body, [("f_loose_tunic", [])], p, body.fit)
    chest = names.index("spine_03")
    for i in body.bones("upperarm", "lowerarm", "hand", "clavicle", "neck", "Head"):
        w[..., chest] += w[..., i]
        w[..., i] = 0
    legs = np.zeros_like(w)
    left = 0.5 + 0.5 * np.sin(wrap(a0)) * (1.25 - 0.25 * np.abs(np.sin(a0)))
    left = np.broadcast_to(np.clip(left, 0, 1), depth.shape)
    back = np.broadcast_to(smooth(-np.cos(a0), -0.4, 0.8), depth.shape)
    leg = THIGH * smooth(depth, 0.02, 0.75)
    shin = (SHIN_FRONT + (SHIN_BACK - SHIN_FRONT) * back) * smooth(depth, 0.55, 1.0)
    legs[..., names.index("pelvis")] = 1 - leg
    for side, share in (("l", left), ("r", 1 - left)):
        even = 0.5 + (share - 0.5) * (1 - 0.4 * back)  # both shins carry the back, so one heel doesn't flip a corner up
        legs[..., names.index("thigh_" + side)] = leg * (share - even * shin)
        legs[..., names.index("calf_" + side)] = leg * even * shin
    t = smooth(depth, 0.0, 0.16)[..., None]
    w = spread(w, 2) * (1 - t) + legs * t
    return w


def nearest(body, pieces, p, mats):
    v, t, w = body.soup(pieces, mats)
    bvh = BVHTree.FromPolygons([tuple(x) for x in v], [tuple(x) for x in t])
    flat, out = p.reshape(-1, 3), np.zeros((p[..., 0].size, w.shape[1]))
    for i, q in enumerate(flat):
        hit, _, face, _ = bvh.find_nearest(Vector(q))
        share = 1 / (np.linalg.norm(v[t[face]] - np.array(hit), axis=1) + 1e-5)
        out[i] = (w[t[face]] * (share / share.sum())[:, None]).sum(axis=0)
    return out.reshape(*p.shape[:-1], -1)


def spread(w, times):
    """Average each point's weights with its neighbours' (columns wrap)."""
    for _ in range(times):
        up, dn = np.concatenate([w[:1], w[:-1]]), np.concatenate([w[1:], w[-1:]])
        w = (2 * w + up + dn + np.roll(w, 1, axis=1) + np.roll(w, -1, axis=1)) / 6
    return w


def strongest(w, keep=mk.MAX_INFLUENCES):
    """What the file will hold: four bones a point."""
    low = np.sort(w, axis=-1)[..., -keep, None]
    w = np.where(w >= low, w, 0)
    return w / w.sum(axis=-1, keepdims=True)


def blend(w, mats):
    m = np.einsum("...b,bij->...ij", w, mats)
    return m[..., :3], m[..., 3]


def posed(p, w, mats):
    m, t = blend(w, mats)
    return np.einsum("...ij,...j->...i", m, p) + t


def unposed(p, w, mats):
    m, t = blend(w, mats)
    return np.einsum("...ij,...j->...i", np.linalg.inv(m), p - t)


def make_room(body, bind, w, pieces, radial, radius, amount, rounds=6):
    """Push the cloth out wherever a frame of a clip brings the body through it.

    Each point only moves straight out from the axis (`radial`, in the fitting pose), by one height per point, and the
    heights are spread to the cloth round about, so the sheet lifts smoothly and can't crumple. `amount` fades it out
    (0 above the cord)."""
    out_way = np.einsum("...ij,...j->...i", np.linalg.inv(blend(w, body.fit)[0]), radial)
    trees = [(m, body.bvh(pieces, m)) for m in body.frames]
    height = np.zeros(bind.shape[:-1])
    worst = []
    for _ in range(rounds):
        need = np.zeros(height.shape)
        now = bind + out_way * height[..., None]
        for mats, bvh in trees:
            p, m = posed(now, w, mats), blend(w, mats)[0]
            d = np.einsum("...ij,...j->...i", m, out_way)
            scale = np.linalg.norm(d, axis=-1)
            d /= scale[..., None]
            for i, j in zip(*np.nonzero(amount > 0.05)):
                q, way = Vector(p[i, j]), Vector(d[i, j])
                far = last_hit(bvh, q, way, REACH)
                if far:
                    gap = far + CLEAR
                else:
                    hit, _, _, below = bvh.ray_cast(q, -way, CLEAR)
                    gap = CLEAR - below if hit is not None else 0
                need[i, j] = max(need[i, j], gap / scale[i, j])
        worst.append(round(float(need.max()), 3))
        if need.max() < 0.003:
            break
        height = np.minimum(np.maximum(height, spread_height(height + need) * amount), MOST_ROOM)
    top = np.unravel_index(height.argmax(), height.shape)
    print("make_room: worst push each round", worst, "highest", round(float(height.max()), 3), "at row, column", top)
    height = tent(radius + height, CHEST_ROWS) - radius
    return bind + out_way * height[..., None]


def tent(r, top):
    """Heavy cloth hangs straight from the cord to wherever it's held widest, and plumb below that."""
    r = r.copy()
    skirt = r[top:]
    line = np.linspace(0, 1, len(skirt))[:, None]
    out = skirt.copy()
    for k in range(1, len(skirt)):
        out[:k] = np.maximum(out[:k], skirt[0] + (skirt[k] - skirt[0]) * line[:k] / line[k])
    r[top:] = down_blur(hang(out), 0.8)
    r[top] = skirt[0]
    return r


def spread_height(h):
    """The least smooth cover of the heights: each one eases off over the points around it."""
    best = h.copy()
    for step in range(1, 13):
        fall = np.exp(-((step / 4.2) ** 2) / 2)
        for way in (step, -step):
            best = np.maximum(best, np.roll(h, way, axis=1) * fall)
    h, best = best, best.copy()
    for step in range(1, 9):
        fall = np.exp(-((step / 4.0) ** 2) / 2)
        best[step:] = np.maximum(best[step:], h[:-step] * fall)
        best[:-step] = np.maximum(best[:-step], h[step:] * fall)
    return best


def wrapped_normals(p):
    q = np.concatenate([p[:, -1:], p, p[:, :1]], axis=1)
    return grid_normals(q)[:, 1:-1]


# ---------- meshes ----------


class Sheet:
    """Collects grids and tubes: vertices, faces, weights, and for each face corner (u, v) in metres and a code."""

    def __init__(self):
        self.v, self.w, self.faces, self.uv, self.code = [], [], [], [], []
        self.count = 0

    def grid(self, p, w, u, v, code, close=False):
        """A grid of points. `code` = piece + shade (0 dark to 0.9 light) per point."""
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
                    self.uv.append([(u[a, b] if not (last and b == 0) else u[a, -1] * cols / (cols - 1), v[a, b]) for a, b in tri])
                    self.code.append([code[a, b] for a, b in tri])
        self.count += rows * cols

    def build(self, name, names):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(p) for p in np.vstack(self.v)], [], self.faces)
        o = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(o)
        src = me.uv_layers.new(name="src")
        flat = np.array(self.uv)
        flat[..., 0] += 10 * np.floor(np.array(self.code) + 1e-4)  # the packer merges what overlaps, so keep pieces apart
        src.data.foreach_set("uv", flat.astype(np.float32).ravel())
        coords = me.attributes.new("quilt", "FLOAT_VECTOR", "CORNER")
        values = np.concatenate([np.array(self.uv), np.array(self.code)[..., None]], axis=-1)
        coords.data.foreach_set("vector", values.astype(np.float32).ravel())
        mk.set_weights(o, names, np.vstack(self.w))
        return o


def at(grid, row, col):
    """Read a grid (rows, wrapping columns, ...) between its points."""
    i, j = int(np.clip(np.floor(row), 0, len(grid) - 2)), int(np.floor(col))
    s, t = np.clip(row - i, 0, 1), col - j
    n = grid.shape[1]
    a, b = j % n, (j + 1) % n
    return (grid[i, a] * (1 - t) + grid[i, b] * t) * (1 - s) + (grid[i + 1, a] * (1 - t) + grid[i + 1, b] * t) * s


def tube(sheet, body, path, weights, radius, code, sides=CORD_SIDES):
    """A cord along posed points. `radius` per point; `code` shifts the painter's twist."""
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
    bind = unposed(p, ww, body.fit)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    u = np.broadcast_to(turn * CORD, (len(path), sides))
    v = np.broadcast_to(far[:, None], (len(path), sides))
    sheet.grid(bind, ww, u, v, np.full((len(path), sides), ROPE + code), close=True)


def lap_out(col):
    """How far the top layer of the wrapped front stands off the plain grid, at a column counted past one turn."""
    return 0.013 * smooth(col, COLS - 9, COLS - 1)


def lap_front(p, w, depth):
    """The grid once round becomes a wrapped front: LAP more columns lie on top of the first ones, 12 mm out."""
    n = wrapped_normals(p)
    cols = np.arange(COLS + LAP)
    out = lap_out(cols)[None, :] * np.ones((len(p), 1))
    out *= 0.15 + 0.85 * smooth(np.arange(len(p)), 1, 5)[:, None]  # flat under the shoulder layer
    out[:, -2:] += 0.010 * depth[:, :1]  # the free edge turns out towards the hem
    under = np.zeros((len(p), COLS + LAP))
    under[:, :LAP] = -0.002
    q = np.concatenate([p, p[:, :LAP]], axis=1) + np.concatenate([n, n[:, :LAP]], axis=1) * (out + under)[..., None]
    return q, np.concatenate([w, w[:, :LAP]], axis=1)


def shoulder_shape(body, rng):
    """The shoulder layer: hangs from the neck over the shoulders and upper arms, a soft point down the back."""
    a = np.pi + np.arange(CAPE_COLS) * TURN / CAPE_COLS  # its seam is down her back
    axis = (-0.005, -0.015)

    def centre(_z):
        return axis

    low = body.bones("lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky")
    under = body.bvh([("f_loose_tunic", []), ("f_sleeves", low)], body.fit)
    hood = body.bvh([("f_hood", [])], body.fit)
    fine = np.arange(CAPE_NECK, 1.14, -0.006)
    r = radii(under, centre, a, fine)
    r = np.maximum(r, 0.075)
    r = hang(bridge(r, 1.3, 1.2)) + 0.014
    under_hood = np.full(r.shape, 9.0)
    for i, z in enumerate(fine):
        for j, b in enumerate(a):
            d = Vector((np.sin(b), -np.cos(b), 0))
            hit, _, _, reach = hood.ray_cast(Vector((*axis, z)) + d * 0.02, d, 0.3)
            if hit is not None and z > 1.32:
                under_hood[i, j] = reach + 0.02 - 0.016
    r = np.minimum(round_blur(np.minimum(r, under_hood), 0.7), under_hood)
    front, back = np.maximum(np.cos(a), 0), np.maximum(-np.cos(a), 0)
    end = 1.245 + 0.105 * front**0.6 - 0.045 * back**3 + 0.010 * np.sin(3 * a + 1.1)
    z_out, r_out, up = (np.zeros((CAPE_ROWS, CAPE_COLS)) for _ in range(3))
    begin = CAPE_NECK - 0.13 * smooth(np.cos(a), -0.4, 0.7)  # in front it starts under the hood's rim
    for j in range(CAPE_COLS):
        keep = (fine >= end[j] - 0.003) & (fine <= begin[j])
        zz, rr = fine[keep], r[keep, j]
        far = np.concatenate([[0], np.cumsum(np.hypot(np.diff(zz), np.diff(rr)))])
        s = np.linspace(0, far[-1], CAPE_ROWS)
        z_out[:, j], r_out[:, j] = np.interp(s, far, zz), np.interp(s, far, rr)
        up[:, j] = far[-1] - s  # metres above the edge
    s = np.broadcast_to(np.linspace(0, 1, CAPE_ROWS)[:, None], z_out.shape)
    fold = folds(rng, 11, a[None], s)
    r_out += 0.014 * fold * smooth(s, 0.35, 1.0)
    p = polar(centre, np.broadcast_to(a, z_out.shape), z_out, r_out)
    for _ in range(3):  # iron out the crease where it comes from under the hood
        beside = (np.roll(p, 1, axis=1) + np.roll(p, -1, axis=1)) / 2
        p[1:-1] = p[1:-1] * 0.4 + (p[:-2] + p[2:]) * 0.15 + beside[1:-1] * 0.3
    return p, a, up, 0.45 * np.clip(fold, 0, 1)


def shoulder_weights(body, p):
    names = body.names
    w = nearest(body, [("f_loose_tunic", []), ("f_sleeves", [])], p, body.fit)
    chest = names.index("spine_03")
    for i in body.bones("lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky", "neck", "Head"):
        w[..., chest] += w[..., i]
        w[..., i] = 0
    for i in body.bones("upperarm"):  # a loose layer follows an arm only part of the way
        side = names.index("clavicle_" + names[i][-1])
        w[..., side] += w[..., i] * 0.3
        w[..., i] *= 0.7
    return strongest(spread(w, 5))


def ragged(rng, bind):
    """Fray the hem: short uneven tatters, and a few longer tears."""
    cols = bind.shape[1]
    drop = rng.uniform(-0.012, 0.014, cols)
    for j in rng.choice(np.arange(8, cols - 8), 6, replace=False):
        drop[j] += rng.uniform(0.03, 0.055)
    bind[-1, :, 2] += drop


def dress(parts, names, poses):
    """Build the robe over the assembled parts, and drop what it covers. Returns {name: object}."""
    rng = np.random.default_rng(SEED)
    squeeze_legs(parts)
    body = Body(parts, names, poses)
    sheet = Sheet()
    # The robe
    centre, a0, r, z, depth, fold = robe_shape(body, rng)
    fit = polar(centre, np.broadcast_to(a0, r.shape), z, r)
    w = strongest(robe_weights(body, fit, a0, depth))
    bind = unposed(fit, w, body.fit)
    arms = body.bones("upperarm", "lowerarm", "hand", "clavicle")
    radial = np.broadcast_to(np.stack([np.sin(a0), -np.cos(a0), 0 * a0], axis=-1), fit.shape)
    under = [("f_loose_trousers", []), ("f_boots", []), ("f_loose_tunic", arms)]
    bind = make_room(body, bind, w, under, radial, r, smooth(depth, 0.08, 0.45))
    # Folds only ever stand outwards, so they can't bring the cloth back into the legs
    fit = posed(bind, w, body.fit)
    fit = fit + wrapped_normals(fit) * (FOLD * fold)[..., None]
    bind = unposed(fit, w, body.fit)
    lift = 0.45 * np.clip(fold, 0, 1) + 0.12 * (1 - smooth(depth, 0, 0.2))
    full, full_w = lap_front(bind, w, depth)
    ragged(rng, full)
    around = np.arange(COLS + LAP) * TURN / COLS
    u = np.broadcast_to(around * 0.24, full.shape[:2])
    v = np.concatenate([z, z[:, :LAP]], axis=1)
    shade = np.concatenate([lift, lift[:, :LAP]], axis=1)
    sheet.grid(full, full_w, u, v, ROBE + np.clip(shade, 0.0, 0.9))
    # The shoulder layer
    cape, a, up, cape_lift = shoulder_shape(body, rng)
    cape_w = shoulder_weights(body, cape)
    cape_bind = unposed(cape, cape_w, body.fit)
    inward = -np.stack([np.sin(a), -np.cos(a), -0.5 + 0 * a], axis=-1)[None]
    turned = unposed(cape[-1:] + inward * 0.013, cape_w[-1:], body.fit)  # the edge folds under, so it looks thick
    edge = np.concatenate([cape_bind, turned])
    edge_w = np.concatenate([cape_w, cape_w[-1:]])
    uu = np.broadcast_to(np.arange(CAPE_COLS) * TURN / CAPE_COLS * 0.2, edge.shape[:2])
    vv = np.concatenate([up, up[-1:] - 0.012])
    sheet.grid(edge, edge_w, uu, vv, CAPE + np.concatenate([cape_lift, cape_lift[-1:] * 0]), close=True)
    cord(sheet, body, fit, w, a0)
    out = sheet.build("f_robe", names)
    loosen_sleeves(parts)
    cover(parts)
    return {"f_robe": out}


def lap_room(col):
    """What a cord over the front must clear: the lap, eased off past its free edge."""
    c = col % COLS
    return float(max(lap_out(c), 0.013 * (1 - smooth(c, LAP - 1, LAP + 3))))


def cord(sheet, body, fit, w, a0):
    """Two turns round the waist, a knot left of her middle, and two frayed ends hanging down the skirt."""
    n = wrapped_normals(fit)
    row = CHEST_ROWS
    knot = (np.radians(16) - EDGE) / TURN * COLS
    for turn_no, (height, tilt) in enumerate(((0.35, 0.35), (-0.45, -0.3))):
        cols = np.linspace(knot, knot + COLS, 41)
        path, weights = [], []
        for c in cols:
            k = row + height + tilt * np.cos((c - knot) / COLS * TURN)
            path.append(at(fit, k, c) + at(n, k, c) * (CORD * 0.8 + lap_room(c)))
            weights.append(at(w, k, c))
        tube(sheet, body, path, weights, np.full(len(path), CORD), 0.3)
    middle = at(fit, row, knot) + at(n, row, knot) * (0.014 + lap_room(knot))
    out, up = at(n, row, knot), np.array([0, 0, 1.0])
    side = np.cross(up, out)
    kw = at(w, row, knot)
    loop = [middle + side * 0.019 * np.cos(t) + up * 0.017 * np.sin(t) * (1 + 0.3 * np.cos(t)) + out * 0.006 * np.sin(2 * t)
            for t in np.linspace(0, TURN, 11)]
    tube(sheet, body, loop, [kw] * len(loop), np.full(len(loop), 0.0105), 0.5)
    tube(sheet, body, [middle + side * d for d in (-0.012, 0.0, 0.012)], [kw] * 3, [0.004, 0.015, 0.004], 0.5)
    for length, start, lean in ((8.6, 0.25, 0.5), (6.4, -0.35, -0.9)):
        path, weights, radius = [], [], []
        for t in np.linspace(0, 1, 13):
            k, c = row + 0.3 + length * t, knot + start + lean * t
            path.append(at(fit, k, c) + at(n, k, c) * (0.011 + 0.004 * np.sin(t * 5) + lap_room(c)))
            weights.append(at(w, k, c))
            radius.append(CORD * 0.85)
        radius[-3:] = [CORD * 1.25, CORD * 0.8, CORD * 1.5]  # tied off, then frayed out
        tube(sheet, body, path, weights, radius, 0.3)


def loosen_sleeves(parts):
    """Her tight sleeves become wool: a little wider, with soft rings, and cut off where the shoulder layer covers them."""
    o = parts["f_sleeves"]
    v = mk.positions(o)
    mk.keep_faces(o, [np.abs(v[list(p.vertices), 0]).max() > SLEEVE_CUT for p in o.data.polygons])
    v = mk.positions(o)
    normal = np.empty(len(v) * 3)
    o.data.vertices.foreach_get("normal", normal)
    x = np.abs(v[:, 0])
    amount = smooth(x, SLEEVE_CUT, 0.26) * (1 - smooth(x, 0.50, 0.56)) * (0.006 + 0.0035 * np.sin(x * TURN / 0.048 + 9 * v[:, 1]))
    mk.set_positions(o, v + normal.reshape(-1, 3) * amount[:, None])


def squeeze_legs(parts):
    """The robe hides the loose trousers' width, so only a slim leg is left inside the boots' tops."""
    o = parts["f_loose_trousers"]
    v = mk.positions(o)
    for side in (1, -1):
        m = v[:, 0] * side > 0
        low = m & (v[:, 2] < 0.85)
        for z in np.unique(np.round(v[low, 2], 2)):
            ring = low & (np.round(v[:, 2], 2) == z)
            near = low & (np.abs(v[:, 2] - z) < 0.03)
            c = (v[near][:, :2].min(axis=0) + v[near][:, :2].max(axis=0)) / 2
            v[ring, :2] = c + (v[ring, :2] - c) * 0.72
    mk.set_positions(o, v)


def cover(parts):
    """Drop what the robe hides in every clip: the tunic, the trousers above the boots."""
    v = mk.positions(parts["f_loose_trousers"])
    mk.keep_faces(parts["f_loose_trousers"], [v[list(p.vertices), 2].max() < 0.62 for p in parts["f_loose_trousers"].data.polygons])
    bpy.data.objects.remove(parts.pop("f_loose_tunic"))  # her sleeves are the part of it that still shows


# ---------- paint ----------

# (middle u, middle v, half width, half height, tilt, dye, lightness)
PATCHES = (
    (0.62, 0.66, 0.062, 0.075, 0.12, "peat", 1.25),
    (1.17, 0.47, 0.050, 0.055, -0.2, "oak", 1.18),
)
MUD_DARK = np.array([0.105, 0.088, 0.075])


def paint_sleeves(px, where):
    """Darker, with soft rings where the wool bunches, so they don't read as bare arms."""
    x = np.abs(where[:, 0])
    ring = np.sin(x * TURN / 0.034 + 14 * where[:, 1] + 3 * np.sin(x * 41 + 20 * where[:, 2]))
    cloth = smooth(x, 0.18, 0.24) * (1 - smooth(x, 0.52, 0.56))
    return px * (1 - cloth * (0.20 - 0.07 * ring))[:, None]


def paint(spec, noise, coords, dyes):
    """Heavy wool: weave flecks, shaded folds, worn ridges, patches with big stitches, mud up from the hem."""
    u, v = coords[:, 0], coords[:, 1]
    piece = np.clip(np.floor(coords[:, 2] + 1e-4), 0, 2).astype(int)
    lift = np.clip(coords[:, 2] - piece, 0, 0.9)
    out = np.zeros((len(u), 3))
    fleck = 1 + (noise[:, 2] - 0.5) * 0.55 + (noise[:, 1] - 0.5) * 0.5
    broad = 1 + np.clip((noise[:, 0] - 0.5) * 1.3, -0.35, 0.35)
    for k, dye, light in ((ROBE, spec.get("cloth", "oak"), 1.08), (CAPE, spec.get("mantle", "peat"), 1.25), (ROPE, "oak", 1.5)):
        m = piece == k
        base = np.array(dyes[dye]) * light
        out[m] = base * (fleck * broad)[m, None]
    robe, cape, rope = (piece == k for k in (ROBE, CAPE, ROPE))
    cloth = robe | cape
    out[cloth] *= np.where(robe, 0.55 + 1.5 * lift, 0.80 + 0.9 * lift)[cloth][:, None]
    # Patches and their stitches
    for pu, pv, hw, hh, tilt, dye, light in PATCHES:
        x, y = u - pu, v - pv
        x, y = x * np.cos(tilt) + y * np.sin(tilt), -x * np.sin(tilt) + y * np.cos(tilt)
        edge = np.maximum(np.abs(x) - hw, np.abs(y) - hh) + (noise[:, 1] - 0.5) * 0.008
        inside = robe & (edge < 0)
        out[inside] = np.array(dyes[dye]) * light * (fleck * broad * (0.8 + 0.5 * lift))[inside, None]
        rim = robe & (np.abs(edge) < 0.004)
        out[rim] *= 0.5
        along = np.where(np.abs(x) / hw > np.abs(y) / hh, y, x)
        stitch = robe & (edge < 0.007) & (edge > -0.011) & (np.abs((along / 0.019) % 1 - 0.5) < 0.17)
        out[stitch] = np.array(dyes["oak"]) * 1.7
    # Mud: soaked black at the hem, splashes above
    wet = (1 - smooth(v + (noise[:, 0] - 0.5) * 0.35, HEM, HEM + 0.17)) * robe * 0.85
    splash = robe * smooth(noise[:, 1], 0.60, 0.66) * (1 - smooth(v, HEM + 0.10, HEM + 0.32)) * 0.6
    mud = np.maximum(wet, splash)[:, None]
    out = out * (1 - mud) + MUD_DARK * (0.8 + 0.5 * noise[:, 2:3]) * mud
    fray = robe & (v < HEM + 0.035) & (np.sin(u * 900 + noise[:, 1] * 9) > 0.35)
    out[fray] *= 1.55
    # The wrapped front: a hemmed free edge, and the shadow it throws on the layer below
    free = TURN * (COLS + LAP - 1) / COLS * 0.24
    band = robe & (u > free - 0.030)
    out[band] *= 0.78
    seam = robe & (np.abs(u - (free - 0.030)) < 0.0035)
    out[seam] *= 0.5
    below = free - TURN * 0.24
    out[robe] *= (1 - 0.5 * np.exp(-(((u - below) / 0.022) ** 2)))[robe, None]
    # The shoulder layer's edge: a dark turned hem with a line of stitches above it
    hem = cape & (v < 0.024)
    out[hem] *= 0.72
    sew = cape & (np.abs(v - 0.031) < 0.0035) & (np.abs((u / (TURN * 0.2 / 57)) % 1 - 0.5) < 0.24)
    out[sew] = np.array(dyes["oak"]) * 1.5
    # Rope: a dark line between twisted strands
    twist = np.abs(((v / 0.020 + u / (TURN * CORD) * 1.0) % 1) - 0.5) * 2
    out[rope] *= (0.50 + 0.70 * twist[rope])[:, None]
    return np.clip(out, 0.02, 1)
