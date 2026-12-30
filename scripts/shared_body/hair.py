"""Shared body: hair grown from the head it's on, instead of the packs' solid caps. A style is a few numbers (STYLES); this
finds the hairline on any of our heads, combs locks over the skull by the style's flow, and paints their strands.

How: the head is read as a skull, a distance from its middle in every direction with the ears left out (`Skull`). The hairline
is drawn once on the female head and carried to any other through faces.to_reference, for the mesh and the paint both. Each
lock starts at a point on the scalp and walks over the skull (`walk`), rising as it goes, so each lies on the one behind it
like a slate on a roof. Three ways to give a lock its surface are compared in WAYS (docs/backlog/hair-kit.md).

Axes are the build's: x across (their left is +), -y out of the face, z up, metres in the rest pose. All random numbers come
from fixed seeds. Nothing here needs the pack's hair.
"""
import numpy as np

CENTRE = {"female": (0.0, 0.012, 1.690), "male": (0.0, 0.012, 1.733)}  # inside the skull, where its directions start
RADIUS = 0.095  # turns an angle on the skull into metres of scalp
AZ, EL, LOWEST = 96, 48, -65.0  # the skull's grid: round, and up from this many degrees below level
EAR = ((0.062, 0.120), (-0.012, 0.062), (1.598, 1.688))  # x, y, z on the female head: left out of the skull
# (azimuth from the front, elevation) in degrees on the female head, on one side; the other is its mirror
HAIRLINES = {
    "female": ((0, 26), (14, 26), (26, 24), (36, 19), (44, 12), (51, 4), (58, -3), (66, -8), (73, -8), (81, -1), (90, 3), (101, 3),
               (114, -4), (126, -26), (140, -42), (158, -48), (180, -46)),
    "male": ((0, 21), (12, 22), (24, 23), (33, 20), (41, 13), (48, 5), (54, 0), (57, -6), (61, -17), (66, -20), (71, -8), (78, 0),
             (87, 2), (102, 1), (114, -6), (126, -21), (140, -34), (158, -40), (180, -40)),
}
BONE = "Head"  # short hair moves with it
CUT = "cut"  # the face attribute that sends a strip to the cut-out material
PATTERN = (0.018, 0.075)  # metres: the size one painted pattern stands for

# length, volume, width and spacing in metres. sweep: which way the top is combed, degrees from straight back towards their
# left. side: how far back the sides are combed, 0 straight down to 1 straight back. tie: where hair is gathered (azimuth,
# elevation), or None. fringe: (half width in degrees, length, towards their left). mess: how far locks stray, 0 to 1.
STYLES = {
    "swept": dict(top=0.082, sides=0.050, back=0.060, volume=0.014, sweep=28, side=0.95, tie=None, fringe=None, wisps=0, mess=0.35,
                  width=0.016, spacing=0.0165, seed=4),
    "pinned": dict(top=0.20, sides=0.20, back=0.20, volume=0.011, sweep=0, side=0.5, tie=(180, 20), knot=0.030, fringe=(46, 0.072, 0.45), wisps=2,
                   mess=0.22, width=0.017, spacing=0.0160, seed=7),
    # For broad locks. lift: how far the hair stands off the skull, at the top and at the sides. sizes: (width, apart, length
    # against the style's own) from the masses that carry the outline to a few small ones. scalp: how light the paint is
    "swept_full": dict(top=0.085, sides=0.060, back=0.062, lift=(0.020, 0.0015), sweep=30, side=0.95, tie=None, mess=0.22,
                       sizes=((0.036, 0.034, 1.0), (0.022, 0.050, 0.9)), edge=(0.027, 0.021, 1.0), scalp=1.04, seed=4),
    "framed": dict(top=0.20, sides=0.20, back=0.20, lift=(0.016, 0.008), sweep=0, side=0.5, tie=(180, 20), knot=0.034, mess=0.12,
                   sizes=((0.038, 0.034, 1.0), (0.022, 0.060, 1.0)), edge=None, parting=(6, 8, 0.024), frame=(0.026, 0.165), scalp=1.04, seed=7),
    # Big shapes with baked light and shade (hair_masses.py). parted: the side parting's azimuth. locks: (how far back along the
    # parting it starts, width, length, which way it runs at its root, middle and tip, how far it stands off, how domed it is)
    "swept_over": dict(masses=True, tie=None, lift=(0.017, 0.0018), parted=34,
                       locks=((1.15, 0.044, 0.085, (105, 118, 125), 0.002, 0.14),
                              (1.0, 0.05, 0.11, (75, 92, 108), 0.003, 0.14),
                              (0.82, 0.05, 0.13, (48, 72, 96), 0.004, 0.15),
                              (0.62, 0.052, 0.145, (28, 54, 88), 0.006, 0.17),
                              (0.42, 0.052, 0.155, (14, 38, 82), 0.008, 0.19),
                              (0.22, 0.06, 0.172, (4, 24, 78), 0.01, 0.22)), seed=4),
    "framed_thick": dict(masses=True, top=0.20, sides=0.20, back=0.20, lift=(0.015, 0.007), sweep=0, side=0.5, tie=(180, 20), knot=0.034,
                         mess=0.10, thick=0.24, sizes=((0.040, 0.034, 1.0),), edge=None, fringe_from=8, fringe_to=44, fringe_wide=0.027,
                         frame=(0.027, 0.170), seed=7),
}
# How the locks are made: rows along each, which have their edge cut out of the texture instead of modelled (`edges`: those that
# start or end at the hairline), and how wide and how far apart they are against the style's own numbers
WAYS = {
    "locks": dict(rows=5, cut="none", wide=1.0, apart=1.0),
    "strips": dict(rows=4, cut="all", wide=2.0, apart=1.30),
    "mix": dict(rows=5, cut="edges", wide=1.15, apart=1.12),
    "broad": dict(rows=6, cut="none", wide=1.0, apart=1.0),
    "broad2": dict(rows=6, cut="none", wide=1.0, apart=1.0),
}
TALK_PIXEL = 0.0048  # metres of head behind one game pixel when talking to them (hair_photos.gd prints it)
THINNEST = 3 * TALK_PIXEL  # a broad lock is never narrower than this until its tip: thinner ones break up into dots
TIP = 0.72  # how far along a lock its tip starts
CURVE = 0.095  # metres: broad locks bend round the head this tightly
EDGE = 0.013  # metres behind the hairline that count as at it
SHORTEST, WISP = 0.024, 0.095  # metres long
VARIANTS = 6  # painted strand patterns, shared by all the locks: the solid ones, then the cut-out ones
SOFT = 2 * VARIANTS  # then the broad ones, painted softly
BASE = SOFT + VARIANTS  # and the layer under those
ROUND, UP = 48, 9  # that layer's points round the head, and from the hairline to the crown


def is_cut(code):
    return (code >= VARIANTS) & (code < SOFT)


def smooth(x, low, high):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def direction(az, el):
    """Unit vectors from degrees round from the front (their left is +) and up from level."""
    a, e = np.radians(az), np.radians(el)
    return np.stack([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)], axis=-1)


def angles(d):
    return np.degrees(np.arctan2(d[..., 0], -d[..., 1])), np.degrees(np.arcsin(np.clip(d[..., 2], -1, 1)))


# ---------- where hair grows ----------


def behind_hairline(p, body):
    """Metres of scalp between points of the female head (see faces.to_reference) and the `body`'s hairline: + is under hair."""
    d = unit(np.asarray(p, float) - np.array(CENTRE["female"]))
    az, el = angles(d)
    line = np.array(HAIRLINES[body], float)
    knots = direction(line[:, 0], line[:, 1])
    side = d * np.array([1, 1, 1.0])
    side[..., 0] = np.abs(side[..., 0])
    near = np.full(d.shape[:-1], np.inf)
    for a, b in zip(knots[:-1], knots[1:]):
        ab = b - a
        t = np.clip((side - a) @ ab / (ab @ ab), 0, 1)
        near = np.minimum(near, np.linalg.norm(side - (a + t[..., None] * ab), axis=-1))
    return np.where(el > np.interp(np.abs(az), line[:, 0], line[:, 1]), 1, -1) * near * RADIUS


class Skull:
    """How far the head reaches from its middle in every direction, without ears, and how far behind the hairline that is."""

    def __init__(self, v, t, reference, body):
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree

        self.centre = np.array(CENTRE[body])
        low, high = np.array(EAR).T
        r = np.abs(reference) * [1, 0, 0] + reference * [0, 1, 1]
        ear = ((r > low) & (r < high)).all(axis=1)
        t = t[~ear[t].any(axis=1)]
        bvh = BVHTree.FromPolygons([tuple(map(float, p)) for p in v], [tuple(map(int, x)) for x in t])
        self.az, self.el = np.arange(AZ) * 360 / AZ, np.linspace(LOWEST, 90, EL)
        d = direction(*np.meshgrid(self.az, self.el))
        reach, ref = np.full((EL, AZ), np.nan), np.full((EL, AZ, 3), np.nan)
        for i in range(EL):
            for j in range(AZ):
                hit, _, face, far = bvh.ray_cast(Vector(self.centre), Vector(d[i, j]), 0.3)
                if hit is not None:
                    reach[i, j] = far
                    share = 1 / (np.linalg.norm(v[t[face]] - np.array(hit), axis=1) + 1e-5)
                    ref[i, j] = (reference[t[face]] * (share / share.sum())[:, None]).sum(axis=0)
        self.reach = fill(reach[..., None], 1)[..., 0]
        self.depth = behind_hairline(fill(ref, 1), body)

    def _read(self, grid, d):
        az, el = angles(d)
        i = np.clip((el - LOWEST) / (90 - LOWEST) * (EL - 1), 0, EL - 1.001)
        j = (az % 360) / 360 * AZ
        a, b = np.floor(i).astype(int), np.floor(j).astype(int) % AZ
        s, u, c = i - a, j - np.floor(j), (b + 1) % AZ
        return (grid[a, b] * (1 - u) + grid[a, c] * u) * (1 - s) + (grid[a + 1, b] * (1 - u) + grid[a + 1, c] * u) * s

    def on(self, d, lift=0.0):
        """The point `lift` metres off the skull in direction d."""
        return self.centre + d * (self._read(self.reach, d) + lift)[..., None]

    def off(self, p):
        """(how far points stand off the skull, their direction from its middle)"""
        out = p - self.centre
        far = np.linalg.norm(out, axis=-1)
        return far - self._read(self.reach, out / far[..., None]), out / far[..., None]

    def behind(self, d):
        return self._read(self.depth, d)

    def normal(self, d, step=0.07):
        one = unit(np.cross(d, np.where(np.abs(d[..., 2:3]) < 0.9, [0, 0, 1.0], [0, 1.0, 0])))
        two = np.cross(d, one)
        ahead = [self.on(unit(d + sign * step * way)) for way in (one, two) for sign in (1, -1)]
        n = unit(np.cross(ahead[0] - ahead[1], ahead[2] - ahead[3]))
        return n * np.sign((n * d).sum(axis=-1, keepdims=True))


def edge_row(skull, apart, rng):
    """Directions just behind the hairline, all the way round, so no gap in the scatter shows there. Only paint comes before them."""
    az = np.arange(0, 360, 0.5)
    el = np.linspace(LOWEST, 85, 400)
    d = direction(*np.meshgrid(az, el))
    line = d[(skull.behind(d) > 0.0065).argmax(axis=0), np.arange(len(az))]
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]) * RADIUS
    at = np.interp(np.arange(0, far[-1], apart), far, np.arange(len(az)))
    return unit(line[np.rint(at).astype(int)] + rng.normal(0, 0.012, (len(at), 3)))


def fill(grid, blur):
    """Fill what no ray reached from its neighbours, then even the whole grid out a little."""
    known = ~np.isnan(grid[..., 0])
    out = np.where(known[..., None], grid, np.nanmean(grid.reshape(-1, grid.shape[-1]), axis=0))
    for step in range(60 + blur):
        up, down = np.roll(out, 1, 0), np.roll(out, -1, 0)
        up[0], down[-1] = out[0], out[-1]
        even = (up + down + np.roll(out, 1, 1) + np.roll(out, -1, 1)) / 4
        out = np.where(known[..., None], out, even) if step < 60 else (out + even) / 2
    return out


def scattered(apart, rng):
    """Directions all over the skull, about `apart` metres from each other, a little uneven."""
    n = int(4 * np.pi * RADIUS**2 / (apart**2 * 0.87))
    k = np.arange(n) + 0.5
    el, az = np.degrees(np.arcsin(1 - 2 * k / n)), np.degrees(k * np.pi * (3 - np.sqrt(5)))
    off = apart / RADIUS * 0.28
    return unit(direction(az, el) + rng.normal(0, off, (n, 3)))


# ---------- how it lies ----------


class Raised(Skull):
    """The skull with the hair's own height on it, rising from nothing at the hairline: what broad locks lie on."""

    def __init__(self, skull, style):
        self.centre, self.depth, self.az, self.el = skull.centre, skull.depth, np.arange(AZ) * 360 / AZ, np.linspace(LOWEST, 90, EL)
        d = direction(*np.meshgrid(self.az, self.el))
        high, low = style["lift"]
        self.tied = style["tie"] is not None
        top = smooth(d[..., 2] - 0.45 * np.minimum(d[..., 1], 0), 0.30, 0.80)
        self.reach = skull.reach + (low + (high - low) * top) * smooth(skull.depth, 0.0, 0.026)


def shell(raised):
    """A smooth cap from the hairline up, under broad locks, so a gap between them shows hair. (points, normals, triangles,
    corner coordinates); its first ROUND points are the hairline."""
    az = np.arange(ROUND) * 360 / ROUND
    el = np.linspace(LOWEST, 85, 400)
    start = el[(raised.behind(direction(*np.meshgrid(az, el))) > 0.001).argmax(axis=0)]
    if not raised.tied:  # short hair: the sideburns are only paint, and it stops above the ear
        side = np.abs((az + 180) % 360 - 180)
        start = np.maximum(start, np.where((side > 50) & (side < 84), 3, np.where((side >= 84) & (side < 118), -6, LOWEST)))
    up = np.linspace(0, 1, UP)[:, None] ** 1.3
    d = direction(np.broadcast_to(az, (UP, ROUND)), start + (89.9 - start) * up).reshape(-1, 3)
    t, coords = [], []
    for i in range(UP - 1):
        for j in range(ROUND):
            a, b = i * ROUND + j, i * ROUND + (j + 1) % ROUND
            t += [[a, b, b + ROUND], [a, b + ROUND, a + ROUND]]
            coords += [[(0.1, 0.1, BASE), (0.9, 0.1, BASE), (0.9, 0.9, BASE)], [(0.1, 0.1, BASE), (0.9, 0.9, BASE), (0.1, 0.9, BASE)]]
    return raised.on(d, 0.0006), raised.normal(d), t, coords


def broad_lock(path, out, rows, width, cols, thick=0.10, stands=0.0):
    """(rows + 1, cols) points and normals of a wide flat lock bent round the head, full width until its tip, which is rounded.
    `stands`: how far each point of the path is off what it lies on, so its edges can go down into that: an open edge shows its
    underside, which no light reaches, as dark dots at a distance."""
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    t = np.linspace(0, 1, rows + 1)
    p = np.stack([np.interp(t * far[-1], far, path[:, k]) for k in range(3)], axis=1)
    n = np.stack([np.interp(t * far[-1], far, out[:, k]) for k in range(3)], axis=1)
    along = unit(np.gradient(p, axis=0))
    n = unit(n - along * (n * along).sum(axis=1, keepdims=True))
    across = np.cross(along, n)
    half = width / 2 * (0.72 + 0.28 * smooth(t, 0, 0.3)) * (1 - 0.90 * np.clip((t - 0.55) / 0.45, 0, 1) ** 2.0)
    half = np.where(t <= TIP, np.maximum(half, THINNEST / 2 * 1.02), half)[:, None, None]
    u = np.linspace(-1, 1, cols)[None, :, None]
    high = 0.0022 + thick * half
    sunk = np.interp(t * far[-1], far, np.broadcast_to(stands, far.shape))[:, None, None]
    down = (u * half) ** 2 / (2 * CURVE) + (sunk + 0.0008) * u**4 * (sunk > 0)
    grid = p[:, None] + across[:, None] * u * half + n[:, None] * (high * (1 - u**2) - down)
    return grid, unit(n[:, None] + across[:, None] * u * 0.32), t


def broad_locks(raised, style):
    """Every broad lock of a style: (path, normals, width, how thick against half that)."""
    rng, out = np.random.default_rng(style["seed"]), []
    tie = None if style["tie"] is None else direction(*style["tie"])
    small = style["edge"]
    # where they start, width, length, how high they lie, and how deep their roots go under the layer
    sets = [(scattered(apart, rng), width, share, 0.0010 + 0.0022 * k, 0.0015) for k, (width, apart, share) in enumerate(style["sizes"])]
    sets = [(d[raised.behind(d) > 0.016], *rest) for d, *rest in sets]
    if small:
        sets.append((edge_row(raised, small[1], rng), small[0], small[2], 0.0008, 0.0))
    else:
        sets.append((edge_row(raised, style["sizes"][0][1] * 0.8, rng), style["sizes"][0][0], 1.0, 0.0012, 0.0))
    for spots, width, share, base, sink in sets:
        for d in spots:
            dice = rng.random(4)
            az, el = angles(d)
            top, behind = on_top(d), smooth(d[1], 0.35, 0.85)
            by_ear = 60 < abs(az) < 118 and tie is None
            if tie is None and ((50 < abs(az) < 82 and el < 6) or (82 <= abs(az) < 118 and el < -5)):
                continue  # sideburns are painted; and a lock from behind the ear would go through it
            wide = width if tie is not None else width * (0.68 + 0.32 * max(top, behind))  # finer at the sides
            length = (style["top"] * top + (1 - top) * (style["sides"] * (1 - behind) + style["back"] * behind)) * share
            length *= 0.85 + 0.3 * dice[0]
            if tie is not None:
                length = np.arccos(np.clip(d @ tie, -1, 1)) * RADIUS * 1.12
                if length < 0.035:
                    continue
            stray, high = style["mess"] * (dice[1] - 0.5), base + 0.0016 * dice[2]

            def go(p, d, n, t, stray=stray, by_ear=by_ear):
                want = comb(style, d, n)
                if by_ear:
                    want = along_hairline(raised, d, want)
                return want * np.cos(stray) + np.cross(n, want) * np.sin(stray), False

            def rise(t, high=high, sink=sink):
                return high + 0.0035 * np.sin(np.pi * min(t, 1)) - (high + sink) * (1 - smooth(t, 0, 0.22))

            path, normals = walk(raised, d, go, length, rise)
            if tie is None:
                path, normals = trimmed(raised, path, normals, 0.008 if abs(az) > 115 else 0.001)
                if np.linalg.norm(np.diff(path, axis=0), axis=1).sum() < max(SHORTEST, 0.8 * wide):
                    continue
            out.append((path, normals, max(wide * (0.85 + 0.3 * dice[3]), THINNEST * 1.05), 0.10))
    if "parting" in style:
        out += parted_fringe(raised, style, rng) + side_locks(raised, style, rng)
    if tie is not None:
        out += [(path, normals, 2 * half, 0.25) for path, normals, half, *_ in knot(raised, style, None, rng, locks=7)]
    return out


def parted_fringe(raised, style, rng):
    """Pieces falling from a parting over the forehead, longer towards the temples, ending above the eyes."""
    parted, pieces, width = style["parting"]
    out = []
    for az in np.linspace(-46, 46, pieces):
        lean = (0.30 + 0.45 * abs(az - parted) / 46) * np.sign(az - parted)
        line = np.interp(abs(az), *np.array(HAIRLINES["female"]).T)
        stop = np.interp(abs(az), (0, 25, 46), (1, -2, -10)) + rng.uniform(-2, 3)

        def go(p, d, n, t, lean=lean):
            down = np.array([0, 0, -1.0]) + n * n[2]
            return unit(unit(down) + np.cross(n, unit(down)) * lean), False

        start = direction(az * 0.72 + parted * 0.28, line + 17 + rng.uniform(-2, 2))
        path, normals = walk(raised, start, go, 0.085, lambda t: 0.0035 + 0.0045 * np.sin(np.pi * min(t * 1.1, 1)), steps=20)
        low = angles(raised.off(path)[1])[1] < stop
        end = max(int(low.argmax()), 6) if low.any() else len(path)
        out.append((path[:end + 1], normals[:end + 1], width * rng.uniform(0.9, 1.15), 0.22))
    return out


def side_locks(raised, style, rng):
    """Two locks each side hanging from the temple past the jaw, in front of the ear."""
    width, length = style["frame"]
    out = []
    for side in (1, -1):
        for az, el, share in ((47, 20, 1.0), (61, 17, 0.86)):
            d = direction(side * az, el + rng.uniform(-1.5, 1.5))

            def go(p, d, n, t):
                down = np.array([0, 0.05, -1.0])
                return unit(down - n * (down @ n) * (1 - t) - n * 0.10 * t), True

            path, normals = walk(raised, d, go, length * share * rng.uniform(0.95, 1.08), lambda t: 0.003 + 0.005 * smooth(t, 0, 0.3), steps=22)
            out.append((path, normals, width * share * rng.uniform(0.95, 1.1), 0.7))
    return out


def broad_mesh(skull, style):
    raised = Raised(skull, style)
    v, n, t, coords = shell(raised)
    out = {"v": [v], "n": [n], "t": t, "coords": coords, "count": 0, "locks": []}
    start = len(v)
    for i, (path, normals, width, thick) in enumerate(broad_locks(raised, style)):
        long = np.linalg.norm(np.diff(path, axis=0), axis=1).sum()
        rows, cols = max(4, min(9, round(long / 0.011))), 5 if width > 0.030 else 4 if width > 0.018 else 3
        lies = thick < 0.2  # the fringe, the side locks and the knot hang free
        stands = np.maximum(raised.off(path)[0], 1e-5) if lies else 0.0
        p, lit, along = broad_lock(path, normals, rows, width, cols, thick, stands)
        code = SOFT + int((i * 0.618) % 1 * VARIANTS)
        u = np.linspace(0, 1, cols)
        for a in range(rows):
            for b in range(cols - 1):
                quad = [(a, b), (a, b + 1), (a + 1, b + 1), (a + 1, b)]
                for tri in (quad[:3], [quad[0], quad[2], quad[3]]):
                    out["t"].append([start + r * cols + c for r, c in tri])
                    out["coords"].append([(u[c], along[r], code) for r, c in tri])
        out["v"].append(p.reshape(-1, 3))
        out["n"].append(lit.reshape(-1, 3))
        out["locks"].append((start, rows + 1, cols, along))
        start += (rows + 1) * cols
        out["count"] += 1
    out["v"], out["n"] = np.vstack(out["v"]), np.vstack(out["n"])
    return out


def on_top(d):
    """0 at the sides and back, 1 for the hair that's combed with the top: all of it over the forehead."""
    return float(smooth(d[2] - 0.45 * min(d[1], 0), 0.42, 0.74))


def comb(style, d, n):
    """The way hair at this spot on the skull is combed, along the surface."""
    if style["tie"]:
        want = direction(*style["tie"]) - d
    else:
        turn = np.radians(style["sweep"])
        over = np.array([np.sin(turn), np.cos(turn), 0.12])
        back = style["side"]
        down = np.array([0, back, back - 1.15])
        nape = np.array([0, 0.05, -1.0])
        top, behind = on_top(d), smooth(d[1], 0.35, 0.85)
        if "lift" in style:  # brushed up off the forehead, not along it
            over = over + np.array([0, 0, 1.3]) * max(-n[1], 0)
        want = over * top + (1 - top) * (down * (1 - behind) + nape * behind)
    return unit(want - n * (want @ n))


def along_hairline(skull, d, want, margin=0.012, step=0.03):
    """`want`, turned to run beside the hairline where it would cross it: hair is cut round the ear, not over it."""
    inwards = np.array([float(skull.behind(unit(d + step * k)[None])[0] - skull.behind(unit(d - step * k)[None])[0]) for k in np.eye(3)])
    if np.linalg.norm(inwards) < 1e-6 or float(skull.behind(d[None])[0]) > margin:
        return want
    inwards = unit(inwards)
    return unit(want - inwards * min(want @ inwards, 0))


def walk(skull, start, way, length, rise, steps=14):
    """Points from the scalp at `start` for `length` metres. `way(p, d, n, t)` is where to next; `rise(t)` is the least the lock
    stands off the skull, and `way` may leave it further."""
    p = skull.on(start, rise(0.0))
    path, out = [p], [skull.normal(start)]
    before = None
    for k in range(1, steps + 1):
        t = k / steps
        off, d = skull.off(p)
        n = skull.normal(d)
        go, free = way(p, d, n, t)
        go = unit(go if before is None else go * 0.45 + before * 0.55)
        p = p + go * length / steps
        off, d = skull.off(p)
        if not free or off < rise(t):
            p = skull.on(d, rise(t))
        before = go
        path.append(p)
        out.append(skull.normal(d))
    return np.array(path), np.array(out)


def trimmed(skull, path, out, past):
    """A lock cut off where it hangs further than `past` metres over the edge of the hair, as scissors would."""
    over = skull.behind(skull.off(path)[1]) < -past
    end = max(int(over.argmax()), 4) if over.any() else len(path)
    return path[:end + 1], out[:end + 1]


def lock(path, out, rows, half, ridge, taper, roll=0.0):
    """(rows + 1, 3 across) points and normals: a lens-shaped lock, narrow at its root and running out to a point."""
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    t = np.linspace(0, 1, rows + 1) ** 0.9
    p = np.stack([np.interp(t * far[-1], far, path[:, k]) for k in range(3)], axis=1)
    n = np.stack([np.interp(t * far[-1], far, out[:, k]) for k in range(3)], axis=1)
    along = unit(np.gradient(p, axis=0))
    n = unit(n - along * (n * along).sum(axis=1, keepdims=True))
    across = np.cross(along, n)
    if roll:
        across, n = across * np.cos(roll) + n * np.sin(roll), n * np.cos(roll) - across * np.sin(roll)
    wide = half * (0.18 + 0.82 * smooth(t, -0.02, 0.32)) * (1 - 0.93 * np.clip((t - taper) / max(1 - taper, 1e-6), 0, 1) ** 1.4)
    grid = np.stack([p - across * wide[:, None], p + n * (ridge * wide)[:, None], p + across * wide[:, None]], axis=1)
    lit = np.stack([unit(n - across * 0.75), n, unit(n + across * 0.75)], axis=1)
    return grid, lit, t


def style_locks(skull, style, way, scale=1.0):
    """Every lock of a style as (path, normals, half width, taper, how far behind the hairline it starts)."""
    rng = np.random.default_rng(style["seed"])
    shape, out = WAYS[way], []
    fringe = style["fringe"]
    apart = style["spacing"] * shape["apart"]
    row, rest = edge_row(skull, apart * 0.6, rng), scattered(apart, rng)
    for d in np.concatenate([row, rest[skull.behind(rest) > 0.011]]):
        dice = rng.random(8)
        inside = float(skull.behind(d[None])[0])
        az, el = angles(d)
        top, behind = on_top(d), smooth(d[1], 0.35, 0.85)
        length = style["top"] * top + (1 - top) * (style["sides"] * (1 - behind) + style["back"] * behind)
        length *= 0.82 + 0.36 * dice[0]
        stray = style["mess"] * (dice[1] - 0.5) * 1.1
        volume = style["volume"] * (0.22 + 0.78 * top) * (0.75 + 0.5 * dice[2])
        base = 0.0008 + 0.002 * dice[3] * smooth(inside, 0.004, 0.02)
        if fringe and abs(az) < fringe[0] and 0.003 < inside < 0.036:
            out += [fringe_lock(skull, style, d, rng.random(8), base) for _ in range(1 if shape["cut"] == "all" else 2)]
            if inside < 0.013:
                continue

        before_ear = 50 < abs(az) < 82 and el < (-5 if style["tie"] else 6)  # sideburns are only painted: too short to model
        over_ear = 84 < abs(az) < 118 and el < -13 and not style["tie"]  # a lock from here would go through the ear
        if before_ear or over_ear:
            continue

        by_ear = 60 < abs(az) < 118 and not style["tie"]

        def go(p, d, n, t, stray=stray, by_ear=by_ear):
            want = comb(style, d, n)
            if by_ear:
                want = along_hairline(skull, d, want)
            return want * np.cos(stray) + np.cross(n, want) * np.sin(stray), False

        if style["tie"]:
            gap = np.arccos(np.clip(d @ direction(*style["tie"]), -1, 1)) * RADIUS * 1.12
            if gap < 0.018:
                continue
            length = gap
            near = min(gap / 0.12, 1)

            def rise(t, base=base, volume=volume * near):
                return base + volume * np.sin(np.pi * min(t * 1.02, 1) ** 0.8) + 0.004 * t
        else:

            def rise(t, base=base, volume=volume):
                return base + volume * (smooth(t, 0, 0.62) - 0.22 * smooth(t, 0.7, 1.0))

        path, normals = walk(skull, d, go, length, rise)
        if not style["tie"]:
            path, normals = trimmed(skull, path, normals, 0.008 if abs(az) > 115 else 0.001)
            length = np.linalg.norm(np.diff(path, axis=0), axis=1).sum()
            if length < SHORTEST:
                continue
        out.append((path, normals, min(style["width"], 0.36 * length) * (0.75 + 0.5 * dice[4]) / 2, 0.45 if not style["tie"] else 0.8, inside))
    if style["tie"]:
        out += knot(skull, style, shape, rng)
    return out + wisps(skull, style, rng)


def wisps(skull, style, rng):
    """Thin locks that got away, hanging in front of each ear."""
    out = []
    for k in range(style["wisps"]):
        for side in (1, -1):
            d = direction(side * (50 + 9 * k + rng.uniform(-3, 3)), 9 - 7 * k + rng.uniform(-3, 3))
            curl = rng.uniform(0.1, 0.5) * (1 if k % 2 else -1)

            def go(p, d, n, t, curl=curl):
                down = np.array([0, 0, -1.0])
                return unit(down - n * (down @ n) * (1 - t) + np.array([0, curl * np.cos(t * 5), 0]) + n * 0.25 * (0.4 - t)), True

            path, normals = walk(skull, d, go, WISP * rng.uniform(0.7, 1.15), lambda t: 0.001 + 0.005 * smooth(t, 0, 0.4))
            out.append((path, normals, 0.0042, 0.35, 0.0))
    return out


def knot(skull, style, shape, rng, locks=9):
    """The gathered hair coiled on itself where it's tied: locks wound round, each a little higher and tighter than the last."""
    d = direction(*style["tie"])
    middle, out = skull.on(d, 0.004), skull.normal(d)
    one = unit(np.cross(out, [0, 0, 1.0]))
    two, size, made = np.cross(out, one), style["knot"], []
    for k in range(locks):
        up = k / (locks - 1)
        turn = k * 2.4 + rng.uniform(-0.3, 0.3) + np.linspace(0, 3.6 - 1.2 * up, 25)
        round_ = size * np.cos(up * 1.25) * np.linspace(1.0, 0.86, 25)
        ring = np.cos(turn)[:, None] * one + np.sin(turn)[:, None] * two
        high = size * (0.25 + 0.75 * np.sin(up * 1.45)) * np.linspace(0.9, 1.1, 25)
        path = middle + ring * round_[:, None] + out * high[:, None]
        made.append((path, unit(ring * np.cos(up * 1.4) + out * (0.25 + np.sin(up * 1.4))), 0.0135, 0.75, 1.0))
    return made


def fringe_lock(skull, style, d, dice, base):
    half, length, towards = style["fringe"]
    lean = towards + (dice[5] - 0.5) * 0.8

    def go(p, d, n, t):
        down = np.array([0, 0, -1.0]) + n * n[2]
        side = np.cross(n, down)
        return unit(unit(down) + side * lean * (1 - 0.3 * t) + n * 0.55 * (0.45 - t)), True

    path, normals = walk(skull, d, go, length * (0.75 + 0.45 * dice[0]), lambda t: base + 0.006 * smooth(t, 0, 0.4))
    return path, normals, style["width"] * 0.36 * (0.7 + 0.7 * dice[4]), 0.4, 0.0


def tone(stands, style):
    """0 for a lock lying on the scalp, 1 for one on top of the rest."""
    return np.clip((stands - 0.002) / ((0.45 if style["tie"] else 0.7) * style["volume"] + 0.003), 0, 1)


def mesh(skull, style, way):
    """The style on this skull: points, normals, triangles, and per corner what the painter reads (across, along, pattern)."""
    if way == "broad":
        return broad_mesh(skull, style)
    if way == "broad2":
        import hair_masses

        return hair_masses.mesh(skull, style)
    out, start, shape = {"v": [], "n": [], "t": [], "coords": [], "count": 0}, 0, WAYS[way]
    for i, (path, normals, half, taper, inside) in enumerate(style_locks(skull, style, way)):
        ends = float(skull.behind(skull.off(path[-1])[1][None])[0])
        cut = shape["cut"] == "all" or (shape["cut"] == "edges" and min(inside, ends) < EDGE)
        half = half * (WAYS["strips"]["wide"] if cut else shape["wide"])
        long = np.linalg.norm(np.diff(path, axis=0), axis=1).sum()
        p, n, along = lock(path, normals, shape["rows"] if long > 0.055 else shape["rows"] - 2, half, 0.14 if cut else 0.42, 1.0 if cut else taper)
        stands = float(skull.off(path[len(path) // 2])[0])  # deep locks take the darker patterns
        code = int(np.clip(tone(stands, style) * VARIANTS + (i * 0.618) % 1 * 2.4 - 1.2, 0, VARIANTS - 1)) + (VARIANTS if cut else 0)
        u = np.array([0.0, 0.5, 1.0])
        rows, cols = p.shape[:2]
        for a in range(rows - 1):
            for b in range(cols - 1):
                quad = [(a, b), (a, b + 1), (a + 1, b + 1), (a + 1, b)]
                tris = [(quad[0], quad[1], quad[2]), (quad[0], quad[2], quad[3])]
                if not cut and a == 0:  # a solid lock comes to a point at both ends
                    tris = [((0, 1), quad[2], quad[3])]
                elif not cut and a == rows - 2:
                    tris = [(quad[0], quad[1], (rows - 1, 1))]
                for tri in tris:
                    out["t"].append([start + r * cols + c for r, c in tri])
                    out["coords"].append([(u[c], along[r], code) for r, c in tri])
        out["v"].append(p.reshape(-1, 3))
        out["n"].append(n.reshape(-1, 3))
        start += rows * cols
        out["count"] += 1
    out["v"], out["n"] = np.vstack(out["v"]), np.vstack(out["n"])
    return out


# ---------- paint ----------

SOFT_GAIN = 1.48  # brings the dye to the pack's hair colour


def ripple(x, seed):
    """An uneven wave from 0 to 1 along x, the same every time: value noise with a knot at every whole number."""
    knot = np.floor(x)
    s = x - knot
    s = s * s * (3 - 2 * s)

    def at(k):
        h = np.sin(k * 127.1 + seed * 311.7) * 43758.5453
        return h - np.floor(h)

    return at(knot) * (1 - s) + at(knot + 1) * s


def strands(u, v, variant):
    """How light the hair is at u across and v along a lock (both 0 to 1), from about 0.3 to 1.5."""
    wander = u + 0.05 * (ripple(v * 2.2, variant + 40) - 0.5)
    thick = ripple(wander * 5, variant)
    thin = ripple(wander * 13 + 3 * ripple(v * 1.5, variant + 9), variant + 17)
    fine = ripple(wander * 27, variant + 31)
    root = np.where(np.asarray(variant) < VARIANTS, 0.40, 0.62)  # a strip's dark root would show as a square where it starts
    light = 0.55 + 0.45 * thick + 0.35 * thin + 0.25 * fine
    light = light * (0.66 + 0.34 * smooth(ripple(wander * 9 + 2 * ripple(v * 1.2, variant + 3), variant + 51), 0.10, 0.34))  # partings
    light = light * (root + (1 - root) * smooth(v, -0.05, 0.42)) * (1 + 0.14 * smooth(v, 0.55, 1.0))  # roots lie in shadow
    return light * (0.80 + 0.30 * (np.asarray(variant) % VARIANTS) / (VARIANTS - 1))  # the later patterns lie on top


def soft_strands(u, v, code):
    """Broad locks' paint, from about 0.8 to 1.15: soft enough to even out at a distance instead of sparkling."""
    k = np.asarray(code) - SOFT
    wander = u + 0.06 * (ripple(v * 2.0, k + 71) - 0.5)
    light = 1 + 0.16 * (ripple(wander * 4, k + 73) - 0.5) + 0.12 * (ripple(wander * 10, k + 79) - 0.5)
    light = light * (0.90 + 0.10 * smooth(v, 0.0, 0.4)) * (0.88 + 0.12 * smooth(1 - np.abs(2 * u - 1), 0.0, 0.3))
    light = light * (0.95 + 0.10 * (k % VARIANTS) / (VARIANTS - 1))
    return np.where(np.asarray(code) >= BASE, 0.84, light)


def cut_out(u, v, variant):
    """How solid a strip is at (u, v): 0.5 is its edge. It frays into strands along its sides and more towards its tip."""
    side = 1 - np.abs(2 * u - 1)
    comb_ = 0.55 * ripple(u * 11, variant + 5) + 0.45 * ripple(u * 23, variant + 23)
    end = 0.62 + 0.42 * comb_
    root = 0.02 + 0.10 * ripple(u * 17, variant + 61)
    gap = smooth(comb_, 0.18, 0.42) + (1 - smooth(v, 0.35, 0.95))
    return np.minimum.reduce([0.5 + (end - v) * 7, 0.5 + (v - root) * 9, 0.5 + (side - 0.10 - 0.22 * ripple(v * 6, variant + 80) * v) * 4, gap * 0.8])


def solid(coords):
    """The atlas's alpha: 1 but on the strips, where it falls through 0.5 at their edge."""
    code = np.rint(coords[:, 2])
    return np.where(~is_cut(code), 1, np.clip(cut_out(coords[:, 0], coords[:, 1], code), 0, 1))


def paint(spec, noise, coords, dyes):
    """The locks in the brief's dye. `coords`: across, along, and the pattern (cut-out ones past VARIANTS)."""
    u, v, code = coords[:, 0], coords[:, 1], np.rint(coords[:, 2])
    light = strands(u, v, code)
    solid = code < VARIANTS
    edge = smooth(1 - np.abs(2 * u - 1), 0.0, 0.34)
    light = light * np.where(solid, 0.52 + 0.48 * edge, 1)
    dye = np.array(dyes[spec.get("dye", "dark_hair")])
    if (code >= SOFT).all():
        return np.clip(dye * (SOFT_GAIN * soft_strands(u, v, code))[:, None], 0.02, 1)
    grey = dye.mean() * 0.15 + dye * 0.85  # weathered: the light strands are duller than the dye
    light = light * 1.42
    out = np.where(light[:, None] > 1, dye + (grey - dye) * np.clip((light[:, None] - 1) * 1.5, 0, 1), dye)
    return np.clip(out * light[:, None], 0.02, 1)


def scalp_cover(where, noise, body, further=0.0):
    """How much of the scalp's paint is hair, from 0 to 1. `where` is on the female head. At the hairline it breaks up into
    single strands of uneven length, so skin and hair meet the way they do on a head, and it never stops in a line. `further`:
    metres it starts in front of the hairline, where a fringe hides it."""
    behind = behind_hairline(where, body) + further
    az, _ = angles(unit(where - np.array(CENTRE["female"])))
    strand = 0.6 * ripple(az * 0.95, 3) + 0.4 * ripple(az * 0.31, 11)
    reach = behind + 0.009 * (strand - 0.55)
    return smooth(reach, -0.0045, 0.0060) * (0.80 + 0.20 * smooth(behind, 0, 0.02)) * (0.9 + 0.2 * noise[:, 2])


# The middle of an eyebrow (x, z) on the female head, and how tall it is there
BROW = {"male": ((0.008, 1.6705, 0.0030), (0.020, 1.6740, 0.0042), (0.036, 1.6770, 0.0036), (0.050, 1.6785, 0.0028), (0.061, 1.6745, 0.0012)),
        "female": ((0.010, 1.6735, 0.0022), (0.022, 1.6760, 0.0028), (0.036, 1.6795, 0.0024), (0.050, 1.6805, 0.0018), (0.060, 1.6765, 0.0008))}


def brow_cover(where, body):
    """Eyebrows painted hair by hair: short slanting strokes, thickest in the middle, instead of a strip stuck on."""
    x, y, z = np.abs(where[:, 0]), where[:, 1], where[:, 2]
    along, middle, half = np.array(BROW[body]).T
    off = (z - np.interp(x, along, middle)) / np.interp(x, along, half)
    hairs = 0.65 * ripple((x - 0.55 * (z - 1.67)) / 0.0017, 5) + 0.35 * ripple((x - 0.9 * (z - 1.67)) / 0.0009, 8)
    ends = smooth(x, along[0] - 0.003, along[0] + 0.006) * (1 - smooth(x, along[-1] - 0.008, along[-1] + 0.002))
    return (1 - smooth(np.abs(off) + 0.55 * (hairs - 0.5), 0.45, 1.25)) * ends * (0.55 + 0.6 * hairs) * (y < -0.03)


def on_skin(px, noise, where, body, dye, style):
    """The head's own paint with hair growing out of it: scalp, hairline and brows. `dye`: sRGB."""
    if "masses" in STYLES[style]:
        import hair_masses

        cover = scalp_cover(where, noise, body, 0.0)
        return with_brows(hair_masses.over_skin(px, where, dye, cover), where, body, dye)
    fringe = 0.006 if STYLES[style].get("fringe") else 0.0
    az, _ = angles(unit(where - np.array(CENTRE["female"])))
    ear = 0.012 * smooth(np.abs(az), 70, 80) * (1 - smooth(np.abs(az), 112, 122)) * (np.abs(where[:, 0]) < 0.074)  # no locks there
    further = fringe * (where[:, 1] < -0.03) + (0 if STYLES[style]["tie"] else ear)
    light = STYLES[style].get("scalp", 0.62)
    dark = np.array(dye) * (light + (0.45 if light < 0.7 else 0.25) * noise[:, 2:3])
    cover = np.clip(scalp_cover(where, noise, body, further), 0, 1)[:, None]
    return with_brows(px * (1 - cover) + dark * cover, where, body, dye)


def with_brows(px, where, body, dye):
    cover = np.clip(brow_cover(where, body), 0, 0.92)[:, None]
    return px * (1 - cover) + np.array(dye) * 0.80 * cover


# ---------- the part, for build.py ----------


class Grown:
    """What build.py wants of a generated part: `build` makes the object, `measured` goes into the manifest."""

    def __init__(self, made):
        self.made = made
        cut = int(sum(is_cut(corners[0][2]) for corners in made["coords"]))
        self.measured = {"locks": made["count"], "triangles_grown": len(made["t"]), "triangles_cut_out": cut}

    def build(self, name, names):
        import bpy
        import cloth
        import meshkit as mk

        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(map(float, p)) for p in self.made["v"]], [], self.made["t"])
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        coords = np.array(self.made["coords"], dtype=np.float32)
        flat = coords.reshape(-1, 3)
        src = np.stack([flat[:, 0] * PATTERN[0] + flat[:, 2], flat[:, 1] * PATTERN[1]], axis=1)  # patterns side by side
        if "src" in self.made:  # every piece its own
            src = np.array(self.made["src"]).reshape(-1, 2)
        me.uv_layers.new(name="src").data.foreach_set("uv", src.astype(np.float32).ravel())
        me.attributes.new("quilt", "FLOAT_VECTOR", "CORNER").data.foreach_set("vector", flat.ravel())
        me.attributes.new(CUT, "FLOAT", "FACE").data.foreach_set("value", is_cut(coords[:, 0, 2]).astype(np.float32))
        me.attributes.new(cloth.NORMAL, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", self.made["n"].astype(np.float32).ravel())
        w = np.zeros((len(me.vertices), len(names)))
        w[:, names.index(BONE)] = 1
        mk.set_weights(o, names, w)
        return o


def cut_faces(o):
    """Per face: is it a strip, cut out of the texture?"""
    out = np.zeros(len(o.data.polygons), dtype=np.float32)
    if CUT in o.data.attributes:
        o.data.attributes[CUT].data.foreach_get("value", out)
    return out > 0.5


def dress(parts, names, poses, body, spec):
    """The brief's `style`, grown on the head in `parts`."""
    import faces
    import meshkit as mk

    head = parts["head" if body == "male" else "f_head"]
    v = mk.positions(head)
    shift = np.zeros(len(v) * 3, dtype=np.float32)
    if "shift" in head.data.attributes:
        head.data.attributes["shift"].data.foreach_get("vector", shift)
    skull = Skull(v, mk.triangles(head), faces.to_reference(v - shift.reshape(-1, 3), body), body)
    return Grown(mesh(skull, STYLES[spec["style"]], spec["way"]))
