"""Shared body: hair of our own, grown on any of our heads from a few numbers. The extra-styles route: everyone's hair is the packs',
painted by hair.py, and this is for a style they don't have (the asset-pipeline skill -> Hair; the user kept it for later kits).

Two ways of making it, each good at what the other isn't:
- `broad2`: big shapes with baked light and shade, and strands only in the paint. For buns, tied and long hair, and hair seen from
  behind. Known faults: on short hair the front edge reads as a cap, and the crown over a fringe is lumpy.
- `locks`: many thin solid locks. For short men's hair in a close-up. Known fault: at talking distance they're about a pixel wide
  and break up into dots.

How: the head is read as a skull, a distance from its middle in every direction with the ears left out (`Skull`). Each lock starts at
a point on the scalp and walks over the skull (`walk`), rising as it goes, so each lies on the one behind it like a slate on a roof.
Axes are the build's: x across (their left is +), -y out of the face, z up, metres in the rest pose. All random numbers come from
fixed seeds.
"""
import numpy as np
from hair import CENTRE, HAIRLINES, RADIUS, TALK_PIXEL, angles, behind_hairline, direction, ripple, scalp_cover, smooth, unit, with_brows

AZ, EL, LOWEST = 96, 48, -65.0  # the skull's grid: round, and up from this many degrees below level
EAR = ((0.062, 0.120), (-0.012, 0.062), (1.598, 1.688))  # x, y, z on the female head: left out of the skull
BONE = "Head"  # short hair moves with it
PATTERN = (0.018, 0.075)  # metres: the size one painted pattern of `locks` stands for
VARIANTS = 6  # those patterns, shared by all its locks

STYLES = {
    "swept": dict(top=0.082, sides=0.050, back=0.060, volume=0.014, sweep=28, side=0.95, tie=None, fringe=None, wisps=0, mess=0.35,
                  width=0.016, spacing=0.0165, seed=4),
    "pinned": dict(top=0.20, sides=0.20, back=0.20, volume=0.011, sweep=0, side=0.5, tie=(180, 20), knot=0.030, fringe=(46, 0.072, 0.45), wisps=2,
                   mess=0.22, width=0.017, spacing=0.0160, seed=7),
    # Big shapes with baked light and shade (`broad2`). lift: how far the hair stands off the skull, at the top and at the sides. parted: the side parting's azimuth. locks: (how far back along the
    # parting it starts, width, length, which way it runs at its root, middle and tip, how far it stands off, how domed it is)
    "swept_over": dict(masses=True, tie=None, lift=(0.017, 0.0018), parted=34,
                       locks=((1.15, 0.044, 0.085, (105, 118, 125), 0.002, 0.14),
                              (1.0, 0.05, 0.11, (75, 92, 108), 0.003, 0.14),
                              (0.82, 0.05, 0.13, (48, 72, 96), 0.004, 0.15),
                              (0.62, 0.052, 0.145, (28, 54, 88), 0.006, 0.17),
                              (0.42, 0.052, 0.155, (14, 38, 82), 0.008, 0.19),
                              (0.22, 0.06, 0.172, (4, 24, 78), 0.01, 0.22)), seed=4),
    "framed_thick": dict(masses=True, top=0.20, sides=0.20, back=0.20, lift=(0.015, 0.007), sweep=0, side=0.5, tie=(180, 20), knot=0.034,
                         mess=0.10, thick=0.24, sizes=((0.040, 0.034, 1.0),), fringe_from=8, fringe_to=44, fringe_wide=0.027,
                         frame=(0.027, 0.170), seed=7),
}

THINNEST = 3 * TALK_PIXEL  # a lock of `broad2` is never narrower than this until its tip: thinner ones break up into dots
TIP = 0.72  # how far along a lock its tip starts
CURVE = 0.095  # metres: its locks bend round the head this tightly
SHORTEST, WISP = 0.024, 0.095  # metres long
ROUND, UP = 48, 9  # the points of the layer under a woman's locks, round the head and from the hairline to the crown

MASS = 19  # pattern codes from here on are pieces of `broad2`: the whole number is its seed, the rest how high on it (0 to 0.98)
SEEDS = 40
STRAND = 0.0010  # metres: half a painted strand's width, near enough
ALONG = 0.6  # how much of its length a strand gets in the texture: it changes little along itself
APART = 0.80  # metres between pieces in the source layout, more than any piece is wide
GAIN = 1.45  # brings the dye to the pack's hair colour
SHUT = np.array([1.02, 1.16, 1.24])  # how much a fully closed-in spot loses of red, green and blue
DARKEST = 0.44  # of the lit colour, so nothing in the hair is ever a black dot
TEXELS = 2.1  # `broad2`'s texture density against the rest of them; `locks` has the catalog's


# ---------- where it grows, and how it lies ----------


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


def knot(skull, style, rng, locks=9):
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


# ---------- locks ----------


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


def style_locks(skull, style):
    """Every lock of a style as (path, normals, half width, taper, how far behind the hairline it starts)."""
    rng = np.random.default_rng(style["seed"])
    out = []
    fringe = style["fringe"]
    apart = style["spacing"]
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
            out += [fringe_lock(skull, style, d, rng.random(8), base) for _ in range(2)]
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
        out += knot(skull, style, rng)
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


def lock_mesh(skull, style):
    """`locks`: points, normals, triangles, and per corner what the painter reads (across, along, pattern)."""
    out, start = {"v": [], "n": [], "t": [], "coords": [], "count": 0}, 0
    for i, (path, normals, half, taper, _) in enumerate(style_locks(skull, style)):
        long = np.linalg.norm(np.diff(path, axis=0), axis=1).sum()
        p, n, along = lock(path, normals, 5 if long > 0.055 else 3, half, 0.42, taper)
        stands = float(skull.off(path[len(path) // 2])[0])  # deep locks take the darker patterns
        code = int(np.clip(tone(stands, style) * VARIANTS + (i * 0.618) % 1 * 2.4 - 1.2, 0, VARIANTS - 1))
        u = np.array([0.0, 0.5, 1.0])
        rows, cols = p.shape[:2]
        for a in range(rows - 1):
            for b in range(cols - 1):
                quad = [(a, b), (a, b + 1), (a + 1, b + 1), (a + 1, b)]
                tris = [(quad[0], quad[1], quad[2]), (quad[0], quad[2], quad[3])]
                if a == 0:  # a lock comes to a point at both ends
                    tris = [((0, 1), quad[2], quad[3])]
                elif a == rows - 2:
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


def strands(u, v, variant):
    """How light the hair is at u across and v along a lock (both 0 to 1), from about 0.3 to 1.5."""
    wander = u + 0.05 * (ripple(v * 2.2, variant + 40) - 0.5)
    thick = ripple(wander * 5, variant)
    thin = ripple(wander * 13 + 3 * ripple(v * 1.5, variant + 9), variant + 17)
    fine = ripple(wander * 27, variant + 31)
    light = 0.55 + 0.45 * thick + 0.35 * thin + 0.25 * fine
    light = light * (0.66 + 0.34 * smooth(ripple(wander * 9 + 2 * ripple(v * 1.2, variant + 3), variant + 51), 0.10, 0.34))  # partings
    light = light * (0.40 + 0.60 * smooth(v, -0.05, 0.42)) * (1 + 0.14 * smooth(v, 0.55, 1.0))  # roots lie in shadow
    return light * (0.80 + 0.30 * np.asarray(variant) / (VARIANTS - 1))  # the later patterns lie on top


def paint_locks(coords, dye):
    """`coords`: across, along, and the pattern."""
    u, v, code = coords[:, 0], coords[:, 1], np.rint(coords[:, 2])
    light = strands(u, v, code) * (0.52 + 0.48 * smooth(1 - np.abs(2 * u - 1), 0.0, 0.34)) * 1.42
    grey = dye.mean() * 0.15 + dye * 0.85  # weathered: the light strands are duller than the dye
    out = np.where(light[:, None] > 1, dye + (grey - dye) * np.clip((light[:, None] - 1) * 1.5, 0, 1), dye)
    return np.clip(out * light[:, None], 0.02, 1)


# ---------- broad2 ----------


class Raised(Skull):
    """The skull with the hair's own height on it, rising from nothing at the hairline: what `broad2` lies on."""

    def __init__(self, skull, style):
        self.centre, self.depth, self.az, self.el = skull.centre, skull.depth, np.arange(AZ) * 360 / AZ, np.linspace(LOWEST, 90, EL)
        d = direction(*np.meshgrid(self.az, self.el))
        high, low = style["lift"]
        top = smooth(d[..., 2] - 0.45 * np.minimum(d[..., 1], 0), 0.30, 0.80)
        self.reach = skull.reach + (low + (high - low) * top) * smooth(skull.depth, 0.0, 0.026)


def shell(raised):
    """(points, normals) of a smooth cap from the hairline up, under the locks, so a gap between them shows hair. Its first ROUND
    points are the hairline."""
    az = np.arange(ROUND) * 360 / ROUND
    el = np.linspace(LOWEST, 85, 400)
    start = el[(raised.behind(direction(*np.meshgrid(az, el))) > 0.001).argmax(axis=0)]
    up = np.linspace(0, 1, UP)[:, None] ** 1.3
    d = direction(np.broadcast_to(az, (UP, ROUND)), start + (89.9 - start) * up).reshape(-1, 3)
    return raised.on(d, 0.0006), raised.normal(d)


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


def drawn_locks(raised, style):
    """Thick locks from all over the scalp to where the hair is tied, then the knot: (path, normals, width, how thick against half
    that)."""
    rng, out = np.random.default_rng(style["seed"]), []
    tie = direction(*style["tie"])
    # where they start, width, how high they lie, and how deep their roots go under the layer
    sets = [(scattered(apart, rng), width, 0.0010 + 0.0022 * k, 0.0015) for k, (width, apart, _) in enumerate(style["sizes"])]
    sets = [(d[raised.behind(d) > 0.016], *rest) for d, *rest in sets]
    sets.append((edge_row(raised, style["sizes"][0][1] * 0.8, rng), style["sizes"][0][0], 0.0012, 0.0))
    for spots, width, base, sink in sets:
        for d in spots:
            dice = rng.random(4)
            length = np.arccos(np.clip(d @ tie, -1, 1)) * RADIUS * 1.12
            if length < 0.035:
                continue
            stray, high = style["mess"] * (dice[1] - 0.5), base + 0.0016 * dice[2]

            def go(p, d, n, t, stray=stray):
                want = comb(style, d, n)
                return want * np.cos(stray) + np.cross(n, want) * np.sin(stray), False

            def rise(t, high=high, sink=sink):
                return high + 0.0035 * np.sin(np.pi * min(t, 1)) - (high + sink) * (1 - smooth(t, 0, 0.22))

            path, normals = walk(raised, d, go, length, rise)
            out.append((path, normals, max(width * (0.85 + 0.3 * dice[3]), THINNEST * 1.05), 0.10))
    return out + [(path, normals, 2 * half, 0.25) for path, normals, half, *_ in knot(raised, style, rng, locks=7)]


def fine_strands(x, y, seed):
    """Strands `x` metres across the hair, as light from about 0.5 to 1.5. What's left at the scale of a game pixel is taken
    out, so in the game's texture steps they average to nothing."""
    x = x + 0.0025 * (ripple(y * 3.0, seed + 41) - 0.5)
    other = smooth(ripple(y * 9 + 9 * ripple(x / 0.0016, seed + 61), seed + 53), 0.25, 0.75)  # no strand is seen all the way
    strong = 0.55 + 0.9 * ripple(x / 0.0055 + 2 * ripple(y * 2.5, seed + 67), seed + 71)  # nor are they all alike

    def raw(at):
        one, two = (0.62 * ripple(at / STRAND, seed + k) + 0.38 * ripple(at / STRAND * 1.9 + 5, seed + k + 16) for k in (7, 97))
        return one * other + two * (1 - other)

    steps = np.linspace(-0.5, 0.5, 9) * TALK_PIXEL
    return 1 + 1.23 * strong * (raw(x) - np.mean([raw(x + s) for s in steps], axis=0))


def colour(dye, x, y, relief, seed, openness):
    """sRGB. `relief`: 0 in a valley, 1 on a ridge. `y`: 0 at the root, 1 at the tip. `openness`: baked, 0 to 1."""
    light = (0.80 + 0.34 * smooth(relief, 0.0, 1.0)) * (0.80 + 0.20 * smooth(y, 0.0, 0.22)) * (1 + 0.05 * smooth(y, 0.6, 1.0))
    shut = 1 - np.clip(openness, 0, 1)
    shade = np.maximum(light[:, None] * (1 - np.clip(1.15 * shut, 0, 1)[:, None] * SHUT * 0.72), DARKEST * np.array([1.06, 1.0, 0.94]))
    return np.clip(np.asarray(dye) * GAIN * shade * fine_strands(x, y, seed)[:, None], 0.02, 1)


def paint(coords, openness, noise, dye):
    seed = np.floor(coords[:, 2] + 1e-4)
    return colour(dye, coords[:, 0], coords[:, 1], (coords[:, 2] - seed) / 0.98, seed, openness) * (0.92 + 0.16 * noise[:, 1:2])


def over_skin(px, where, dye, cover):
    """The skin's paint with `cover` of it hair, in the colour and strands of the thin layer above it, so the two run together."""
    az, el = angles(unit(where - np.array(CENTRE["female"])))
    x = np.radians(az) * RADIUS - np.sin(np.radians(az)) * np.radians(el) * RADIUS * 0.9
    under = colour(dye, x, 0.30 + np.radians(el) * RADIUS * 8, np.full(len(x), 0.45), 3, np.full(len(x), 0.93))
    cover = np.clip(cover, 0, 1)[:, None]
    return px * (1 - cover) + under * cover


class Pieces:
    """Points and triangles of all the pieces, with what the painter needs at each corner."""

    def __init__(self):
        self.v, self.n, self.t, self.coords, self.src, self.piece, self.start, self.count = [], [], [], [], [], [], 0, 0
        self.locks, self.hanging = [], []

    def grid(self, p, n, x, y, relief, flat):
        """A sheet of (rows, columns) points. `x`, `y`, `relief`: for the paint. `flat`: (rows, columns, 2) metres, where it lies
        in the texture. Its triangles face the way `n` points: the baked shade of one that faces inwards is black."""
        rows, cols = p.shape[:2]
        code = MASS + (self.count * 7) % SEEDS
        x, y, relief = (np.broadcast_to(a, (rows, cols)) for a in (x, y, relief))
        corner = np.dstack([x, y, code + 0.98 * np.clip(relief, 0, 1)])
        flat = flat + np.array([(self.count % 12) * APART, (self.count // 12) * APART]) - flat.reshape(-1, 2).min(axis=0)
        out = np.cross(p[1:, :-1] - p[:-1, :-1], p[:-1, 1:] - p[:-1, :-1])
        turned = (out * n[:-1, :-1]).sum() > 0
        for a in range(rows - 1):
            for b in range(cols - 1):
                quad = [(a, b), (a, b + 1), (a + 1, b + 1), (a + 1, b)]
                for tri in (quad[:3], [quad[0], quad[2], quad[3]]):
                    if len({tuple(np.round(p[k], 6)) for k in tri}) < 3:
                        continue
                    tri = tri[::-1] if turned else tri
                    self.t.append([self.start + r * cols + c for r, c in tri])
                    self.coords.append([tuple(corner[k]) for k in tri])
                    self.src.append([tuple(flat[k]) for k in tri])
                    self.piece.append(self.count)
        self.v.append(p.reshape(-1, 3))
        self.n.append(n.reshape(-1, 3))
        self.start += rows * cols
        self.count += 1
        return self.start - rows * cols

    def lying(self, path, normals, width, thick, stands):
        """A thick lock on the head, its edges sunk into what it lies on."""
        long = np.linalg.norm(np.diff(path, axis=0), axis=1).sum()
        rows, cols = max(4, min(8, round(long / 0.014))), 5
        p, lit, along = broad_lock(path, normals, rows, width, cols, thick, stands)
        u = np.linspace(0, 1, cols)[None]
        arch = 0.0022 + thick * width / 2 * 0.72  # its root goes under as well, or it's an open tunnel
        p[0] -= lit[0] * (arch * (1 - (2 * u[0] - 1) ** 2) + 0.003)[:, None]
        flat = np.dstack(np.broadcast_arrays(u * width, along[:, None] * long * ALONG))
        start = self.grid(p, facing(p, lit), u * width, along[:, None], 1 - (2 * u - 1) ** 2, flat)
        self.locks.append((start, rows + 1, cols, along))

    def round_(self, path, normals, width, flatness, sides=6, blunt=0.30, hanging=False):
        """A closed lock hanging free: an egg-shaped tube, so it's as good from the side and never shows a dark inside."""
        long = np.linalg.norm(np.diff(path, axis=0), axis=1).sum()
        rows = max(5, min(10, round(long / 0.016)))
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]) / long
        t = np.linspace(0, 1, rows + 1)
        p, n = (np.stack([np.interp(t, far, a[:, k]) for k in range(3)], axis=1) for a in (path, normals))
        along = unit(np.gradient(p, axis=0))
        n = unit(n - along * (n * along).sum(axis=1, keepdims=True))
        across = np.cross(along, n)
        half = width / 2 * (0.62 + 0.38 * smooth(t, 0, 0.25)) * (1 - np.clip((t - 0.58) / 0.42, 0, 1) ** (2 - blunt))
        turn = np.linspace(0, 2 * np.pi, sides + 1)[None, :, None] - np.pi / 2  # its seam is at the back
        out = across[:, None] * np.cos(turn) + n[:, None] * np.sin(turn) * flatness
        grid = p[:, None] + out * half[:, None, None]
        lit = unit(across[:, None] * np.cos(turn) * flatness + n[:, None] * np.sin(turn))
        round_way = np.linspace(0, 1, sides + 1)[None]
        girth = width * 2.4
        flat = np.dstack(np.broadcast_arrays(round_way * girth, t[:, None] * long * ALONG))
        start = self.grid(grid, lit, round_way * girth, t[:, None], 0.25 + 0.75 * np.sin(np.pi * round_way) ** 2, flat)
        if hanging:
            self.hanging.append((start, rows + 1, sides + 1))

    def made(self):
        return {"v": np.vstack(self.v), "n": np.vstack(self.n), "t": self.t, "coords": self.coords, "src": self.src, "piece": self.piece,
                "count": self.count, "locks": self.locks, "hanging": self.hanging}


def facing(p, like):
    """A sheet's own smooth normals, on the side `like` points to."""
    n = np.cross(np.gradient(p, axis=0), np.gradient(p, axis=1))
    n = np.where(np.linalg.norm(n, axis=2, keepdims=True) < 1e-12, like, unit(n))
    return n * np.where((n * like).sum(axis=2, keepdims=True) < 0, -1, 1)


def sides(pieces, raised, style):
    """The thin layer from the hairline up. It's nearly all paint: combed down and back."""
    around, up = 48, np.array([0, 0.004, 0.011, 0.020, 0.030, 0.042, 0, 0, 0, 0])
    az = np.arange(around + 1) * 360 / around - 180
    el = np.linspace(LOWEST, 85, 400)
    start = el[(raised.behind(direction(*np.meshgrid(az, el))) > 0.0005).argmax(axis=0)]
    start = np.maximum(start, np.interp(np.abs(az), (44, 54, 78, 84, 112, 128, 136), (-9, 0, 6, 8, 8, -20, LOWEST)))  # sideburns are paint
    share = np.concatenate([up[:6] / RADIUS * 180 / np.pi / 100, np.linspace(0.33, 1, len(up) - 6)])[:, None]  # up to the crown
    el = start + (89.8 - start) * share
    d = direction(np.broadcast_to(az, el.shape), el)
    p = raised.on(d, np.where(share == 0, -0.006, 0.0008))  # its edge is sunk into the skin
    n = raised.normal(d)
    metres = np.radians(az)[None] * RADIUS
    x = metres - np.sin(np.radians(az)) * np.radians(el) * RADIUS * 0.9  # combed towards the back as it goes down
    lumps = 0.45 + 0.35 * (ripple(x / 0.024, 5) - 0.5)
    flat = np.dstack(np.broadcast_arrays(metres * 0.72, np.radians(el) * RADIUS))
    pieces.grid(p, facing(p, n), x, 0.30 + np.radians(el) * RADIUS * 8, lumps, flat)


def top(pieces, raised, style, rng):
    """A few big locks from the side parting over the head, each lying on the one behind it. The first is the wave over the
    forehead, and is the outline a player knows him by."""
    parted = style["parted"]
    front = np.interp(abs(parted), *np.array(HAIRLINES["male"]).T)
    for back, width, length, turn, stands, thick in style["locks"]:
        # the parting runs from the hairline up and back; `back` is how far along it, 0 to 1
        root = unit(direction(parted, front + 8) * (1 - back) + direction(parted + 95, 62) * back)

        def go(p, d, n, t, turn=turn):
            way = np.radians(np.interp(t, (0, 0.45, 1), turn))  # 0 is straight across to their right, 90 straight back
            want = np.array([-np.cos(way), np.sin(way), 0.0])
            return unit(want - n * (want @ n)), False

        def rise(t, stands=stands):
            return 0.001 + stands * np.sin(np.pi * np.clip(t * 0.93 + 0.02, 0, 1)) ** 0.7

        path, normals = walk(raised, root, go, length, rise, steps=26)
        path, normals = trimmed(raised, path, normals, -0.004)
        pieces.lying(path, normals, width, thick, np.maximum(raised.off(path)[0], 1e-5))


def drawn_back(pieces, raised, style):
    v, n = shell(raised)
    grid, lit = (np.concatenate([a.reshape(UP, ROUND, 3)] * 2, axis=1)[:, :ROUND + 1] for a in (v, n))
    az = np.linspace(0, 2 * np.pi, ROUND + 1)
    up = np.linspace(0, 1, UP)[:, None]
    flat = np.dstack([(0.17 - 0.15 * up) * np.cos(az), (0.17 - 0.15 * up) * np.sin(az)])
    pieces.grid(grid, lit, az[None] * RADIUS, 0.5 + up, 0.40, flat)
    for path, normals, width, thick in drawn_locks(raised, style):
        start = raised.off(path[:1])[1]
        if thick < 0.2 and abs(float(angles(start)[0][0])) < 64 and raised.behind(start)[0] < 0.0155:
            continue  # the fringe grows from there
        if thick < 0.2:
            pieces.lying(path, normals, width, style["thick"], np.maximum(raised.off(path)[0], 1e-5))
        else:
            pieces.round_(path, normals, width, 0.62, blunt=0.9)


def fringe(pieces, raised, style, rng):
    """Locks falling to both sides from the parting. The two at the parting cross, so no forehead shows between their roots."""
    parted, spread, width = style["fringe_from"], style["fringe_to"], style["fringe_wide"]
    for k, (side, reach) in enumerate(((1, 0.10), (-1, 0.06), (1, 0.42), (-1, 0.36), (1, 0.72), (-1, 0.66), (1, 1.0), (-1, 1.0))):
        az = parted + side * reach * spread
        lean = side * (0.10 + 0.62 * reach)
        root = parted + (az - parted) * 0.62 - side * (3.5 if reach < 0.2 else 0)
        stop = np.interp(reach, (0, 0.5, 1), (4.5, -0.5, -11)) + rng.uniform(-3.0, 3.0)

        def go(p, d, n, t, lean=lean):
            down = unit(np.array([0, 0, -1.0]) + n * n[2])
            return unit(down + np.cross(n, down) * lean * (0.7 + 0.6 * t)), False

        start = direction(root, np.interp(abs(root), *np.array(HAIRLINES["female"]).T) + 19)
        path, normals = walk(raised, start, go, 0.10, lambda t: 0.0020 + 0.0050 * np.sin(np.pi * min(t, 1) ** 0.8), steps=24)
        low = angles(raised.off(path)[1])[1] < stop
        end = max(int(low.argmax()), 8) if low.any() else len(path)
        pieces.round_(path[:end + 1], normals[:end + 1], width * (1.15 if reach < 0.2 else 1.0) * rng.uniform(0.94, 1.08), 0.42)


def temples(pieces, raised, style, rng):
    """A thick lock from each temple, out over the cheekbone and in again under the jaw, and a slimmer one behind it."""
    width, length = style["frame"]
    for side in (1, -1):
        for az, el, share, long, bow in ((50, 24, 1.0, 1.0, 0.010), (64, 20, 0.66, 0.80, 0.006)):
            long = length * long * rng.uniform(0.94, 1.06)

            def go(p, d, n, t):
                down = np.array([0, 0.10 * np.sin(4.5 * t), -1.0])
                return unit(down - n * (down @ n) * (1 - t) ** 2 - n * 0.16 * smooth(t, 0.4, 1.0)), True

            path, normals = walk(raised, direction(side * az, el), go, long, lambda t: 0.0045 + 0.004 * smooth(t, 0, 0.3), steps=26)
            t = np.linspace(0, 1, len(path))[:, None]
            path = path + normals * bow * np.sin(np.pi * np.clip(t * 1.5, 0, 1)) + np.array([0, -1.0, 0]) * bow * 0.8 * np.sin(2 * np.pi * t)
            pieces.round_(path, normals, width * share, 0.55, sides=7, hanging=True)


def mass_mesh(skull, style):
    """`broad2`: as lock_mesh, with every piece's own place in the texture (`src`)."""
    pieces, raised, rng = Pieces(), Raised(skull, style), np.random.default_rng(style["seed"])
    if "locks" in style:
        sides(pieces, raised, style)
        top(pieces, raised, style, rng)
    else:
        drawn_back(pieces, raised, style)
        fringe(pieces, raised, style, rng)
        temples(pieces, raised, style, rng)
    return pieces.made()


def mesh(skull, style, way):
    """The style on this skull, made this way."""
    return {"locks": lock_mesh, "broad2": mass_mesh}[way](skull, style)


# ---------- the part, for build.py ----------


def paint_part(spec, coords, openness, noise, dye):
    return paint(coords, openness, noise, dye) if spec["way"] == "broad2" else paint_locks(coords, dye)


def on_skin(px, noise, where, body, dye, style):
    """The head's own paint with this hair growing out of it. `where` is on the female head, `dye` sRGB."""
    spec = STYLES[style]
    if "masses" in spec:
        cover = scalp_cover(where, noise, body)
        return with_brows(over_skin(px, where, dye, cover), where, body, dye)
    fringe = 0.006 if spec.get("fringe") else 0.0
    az, _ = angles(unit(where - np.array(CENTRE["female"])))
    ear = 0.012 * smooth(np.abs(az), 70, 80) * (1 - smooth(np.abs(az), 112, 122)) * (np.abs(where[:, 0]) < 0.074)  # no locks there
    cover = np.clip(scalp_cover(where, noise, body, fringe * (where[:, 1] < -0.03) + (0 if spec["tie"] else ear)), 0, 1)[:, None]
    dark = np.array(dye) * (0.62 + 0.45 * noise[:, 2:3])
    return with_brows(px * (1 - cover) + dark * cover, where, body, dye)


class Grown:
    """What build.py wants of a generated part: `build` makes the object, `measured` goes into the manifest."""

    def __init__(self, made):
        self.made = made
        self.measured = {"locks": made["count"], "triangles_grown": len(made["t"])}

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
        me.attributes.new(cloth.NORMAL, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", self.made["n"].astype(np.float32).ravel())
        w = np.zeros((len(me.vertices), len(names)))
        w[:, names.index(BONE)] = 1
        mk.set_weights(o, names, w)
        return o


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
