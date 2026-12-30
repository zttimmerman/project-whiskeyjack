"""Shared body: hair as a few big shapes with light and shade in them (`broad2`), and the same paint on the packs' own hair
(`pack2`). A pilot: docs/backlog/hair-kit.md.

Only what a player can see at talking distance is modelled: a man's top is a few big locks swept from a parting over close-cut sides,
a woman's hair is thick locks drawn back to her knot. Single strands are paint, too fine to leave anything in one game pixel.
The light and shade is baked: each piece has its own place in the texture, darker and warmer where others close it in.
Axes, units and the skull are hair.py's.
"""
import hair
import numpy as np
from hair import RADIUS, direction, ripple, smooth, unit

MASS = hair.BASE + 1  # pattern codes from here on are these pieces: the whole number is its seed, the rest how high on it (0 to 0.98)
SEEDS = 40
STRAND = 0.0010  # metres: half a painted strand's width, near enough
ALONG = 0.6  # how much of its length a strand gets in the texture: it changes little along itself
APART = 0.80  # metres between pieces in the source layout, more than any piece is wide
GAIN = 1.45  # brings the dye to the pack's hair colour
SHUT = np.array([1.02, 1.16, 1.24])  # how much a fully closed-in spot loses of red, green and blue
DARKEST = 0.44  # of the lit colour, so nothing in the hair is ever a black dot
RIM = 0.0065  # metres from the edge of the pack's hair where its paint breaks up into strands
TEXELS = {"broad2": 2.1}  # the hair's texture density against the rest of them


# ---------- paint ----------


def fine_strands(x, y, seed):
    """Strands `x` metres across the hair, as light from about 0.5 to 1.5. What's left at the scale of a game pixel is taken
    out, so in the game's texture steps they average to nothing."""
    x = x + 0.0025 * (ripple(y * 3.0, seed + 41) - 0.5)
    other = smooth(ripple(y * 9 + 9 * ripple(x / 0.0016, seed + 61), seed + 53), 0.25, 0.75)  # no strand is seen all the way
    strong = 0.55 + 0.9 * ripple(x / 0.0055 + 2 * ripple(y * 2.5, seed + 67), seed + 71)  # nor are they all alike

    def raw(at):
        one, two = (0.62 * ripple(at / STRAND, seed + k) + 0.38 * ripple(at / STRAND * 1.9 + 5, seed + k + 16) for k in (7, 97))
        return one * other + two * (1 - other)

    steps = np.linspace(-0.5, 0.5, 9) * hair.TALK_PIXEL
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


# ---------- pieces ----------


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
        p, lit, along = hair.broad_lock(path, normals, rows, width, cols, thick, stands)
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


# ---------- a man's short hair: one mass on top, sides cut close ----------


def sides(pieces, raised, style):
    """The thin layer from the hairline up. It's nearly all paint: combed down and back."""
    around, up = 48, np.array([0, 0.004, 0.011, 0.020, 0.030, 0.042, 0, 0, 0, 0])
    az = np.arange(around + 1) * 360 / around - 180
    el = np.linspace(hair.LOWEST, 85, 400)
    start = el[(raised.behind(direction(*np.meshgrid(az, el))) > 0.0005).argmax(axis=0)]
    start = np.maximum(start, np.interp(np.abs(az), (44, 54, 78, 84, 112, 128, 136), (-9, 0, 6, 8, 8, -20, hair.LOWEST)))  # sideburns are paint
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
    front = np.interp(abs(parted), *np.array(hair.HAIRLINES["male"]).T)
    for back, width, length, turn, stands, thick in style["locks"]:
        # the parting runs from the hairline up and back; `back` is how far along it, 0 to 1
        root = unit(direction(parted, front + 8) * (1 - back) + direction(parted + 95, 62) * back)

        def go(p, d, n, t, turn=turn):
            way = np.radians(np.interp(t, (0, 0.45, 1), turn))  # 0 is straight across to their right, 90 straight back
            want = np.array([-np.cos(way), np.sin(way), 0.0])
            return unit(want - n * (want @ n)), False

        def rise(t, stands=stands):
            return 0.001 + stands * np.sin(np.pi * np.clip(t * 0.93 + 0.02, 0, 1)) ** 0.7

        path, normals = hair.walk(raised, root, go, length, rise, steps=26)
        path, normals = hair.trimmed(raised, path, normals, -0.004)
        pieces.lying(path, normals, width, thick, np.maximum(raised.off(path)[0], 1e-5))


# ---------- a woman's hair drawn back, with a fringe and locks at the temples ----------


def drawn_back(pieces, raised, style, rng):
    v, n, _, _ = hair.shell(raised)
    grid, lit = (np.concatenate([a.reshape(hair.UP, hair.ROUND, 3)] * 2, axis=1)[:, :hair.ROUND + 1] for a in (v, n))
    az = np.linspace(0, 2 * np.pi, hair.ROUND + 1)
    up = np.linspace(0, 1, hair.UP)[:, None]
    flat = np.dstack([(0.17 - 0.15 * up) * np.cos(az), (0.17 - 0.15 * up) * np.sin(az)])
    pieces.grid(grid, lit, az[None] * RADIUS, 0.5 + up, 0.40, flat)
    free = {k: v for k, v in style.items() if k not in ("parting", "frame")}
    for path, normals, width, thick in hair.broad_locks(raised, free):
        start = raised.off(path[:1])[1]
        if thick < 0.2 and abs(float(hair.angles(start)[0][0])) < 64 and raised.behind(start)[0] < 0.0155:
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

        start = direction(root, np.interp(abs(root), *np.array(hair.HAIRLINES["female"]).T) + 19)
        path, normals = hair.walk(raised, start, go, 0.10, lambda t: 0.0020 + 0.0050 * np.sin(np.pi * min(t, 1) ** 0.8), steps=24)
        low = hair.angles(raised.off(path)[1])[1] < stop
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

            path, normals = hair.walk(raised, direction(side * az, el), go, long, lambda t: 0.0045 + 0.004 * smooth(t, 0, 0.3), steps=26)
            t = np.linspace(0, 1, len(path))[:, None]
            path = path + normals * bow * np.sin(np.pi * np.clip(t * 1.5, 0, 1)) + np.array([0, -1.0, 0]) * bow * 0.8 * np.sin(2 * np.pi * t)
            pieces.round_(path, normals, width * share, 0.55, sides=7, hanging=True)


def mesh(skull, style):
    pieces, raised, rng = Pieces(), hair.Raised(skull, style), np.random.default_rng(style["seed"])
    if "locks" in style:
        sides(pieces, raised, style)
        top(pieces, raised, style, rng)
    else:
        drawn_back(pieces, raised, style, rng)
        fringe(pieces, raised, style, rng)
        temples(pieces, raised, style, rng)
    return pieces.made()


# ---------- the pack's own hair, with this paint ----------


def on_pack(o):
    """Give a pack's hair what `paint` reads. Its artist laid every lock upright in the texture, so strands run along v; `z` is how
    far a corner is from the hair's open edge, in metres."""
    import meshkit as mk

    me = o.data
    v, tris = mk.positions(o), mk.triangles(o)
    src = np.empty(len(me.loops) * 2)
    me.uv_layers["src"].data.foreach_get("uv", src)
    src = src.reshape(-1, 2)
    corner = np.empty(len(me.loops), dtype=np.int64)
    me.loops.foreach_get("vertex_index", corner)
    me.calc_loop_triangles()
    loops = np.array([t.loops[:] for t in me.loop_triangles])
    a, b, c = (src[loops[:, k]] for k in range(3))
    flat = np.abs((b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0]).sum()
    p, q, r = (v[corner[loops[:, k]]] for k in range(3))
    scale = np.sqrt(np.linalg.norm(np.cross(q - p, r - p), axis=1).sum() / flat)
    rim = open_edge(v, tris)
    far = np.sqrt(((v[:, None] - rim[None]) ** 2).sum(axis=2)).min(axis=1)
    out = np.column_stack([src * scale, far[corner]]).astype(np.float32)
    me.attributes.new("quilt", "FLOAT_VECTOR", "CORNER").data.foreach_set("vector", out.ravel())


def open_edge(v, tris, step=0.002):
    """Points along the edges only one triangle has."""
    _, same = np.unique(np.round(v, 5), axis=0, return_inverse=True)
    same = same.ravel()
    e = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
    key, first, count = np.unique(np.sort(same[e], axis=1), axis=0, return_index=True, return_counts=True)
    points = []
    for a, b in v[e[first[count == 1]]]:
        n = max(int(np.linalg.norm(b - a) / step), 1)
        points.append(a + (b - a) * np.linspace(0, 1, n, endpoint=False)[:, None])
    return np.concatenate(points)


def paint_pack(coords, openness, noise, dye, painted, skin):
    """`painted`: the light and shade the artist painted. `skin`: the colour the edge breaks up into."""
    x, far = coords[:, 0], coords[:, 2]
    relief = smooth(np.clip(painted / max(np.median(painted), 0.01), 0, 2), 0.35, 1.45)
    out = colour(dye, x, np.full(len(x), 0.5), relief, 3, openness) * (0.92 + 0.16 * noise[:, 1:2])
    strand = 0.6 * ripple(x / 0.0021, 77) + 0.4 * ripple(x / 0.0052, 78)
    hair_ = smooth(far / RIM + 1.1 * (strand - 0.5), 0.10, 0.50)[:, None]
    return skin * (1 - hair_) + out * hair_


def over_skin(px, where, dye, cover):
    """The skin's paint with `cover` of it hair, in the colour and strands of the thin layer above it, so the two run together."""
    az, el = hair.angles(unit(where - np.array(hair.CENTRE["female"])))
    x = np.radians(az) * RADIUS - np.sin(np.radians(az)) * np.radians(el) * RADIUS * 0.9
    under = colour(dye, x, 0.30 + np.radians(el) * RADIUS * 8, np.full(len(x), 0.45), 3, np.full(len(x), 0.93))
    cover = np.clip(cover, 0, 1)[:, None]
    return px * (1 - cover) + under * cover


def rim(where, coords, pack):
    """Points along the edge of the pack's hair, from its own painted texels."""
    edge = where[pack & (coords[..., 2] < 0.0012)]
    return edge[:: max(len(edge) // 700, 1)]


def on_head(px, where, noise, body, dye, edge):
    """(the head's paint with strands reaching out of the pack's hair, and brows; the bare forehead's colour). `where` and `edge`
    are on the female head."""
    forehead = (np.abs(where[:, 0]) < 0.03) & (where[:, 1] < -0.05) & (where[:, 2] > 1.690) & (where[:, 2] < 1.706)
    bare = np.median(px[forehead], axis=0)
    out = over_skin(px, where, dye, past_pack(where, edge, noise))
    return hair.with_brows(out, where, body, dye), bare


def past_pack(where, rim, noise):
    """How much of the skin's paint is hair just outside the pack's edge: strands of uneven length, up to about 7 mm. `where` and
    `rim`: points and the hair's edge, in the same place."""
    out = np.zeros(len(where))
    near = np.nonzero((where > rim.min(axis=0) - 0.02).all(axis=1) & (where < rim.max(axis=0) + 0.02).all(axis=1))[0]
    for part in np.array_split(near, max(len(near) // 4000, 1)):
        far = np.sqrt(((where[part, None] - rim[None]) ** 2).sum(axis=2)).min(axis=1)
        az, _ = hair.angles(unit(where[part] - np.array(hair.CENTRE["female"])))
        strand = 0.6 * ripple(az * 0.95, 3) + 0.4 * ripple(az * 0.31, 11)
        out[part] = (1 - smooth(far, 0.0005 + 0.004 * strand, 0.002 + 0.009 * strand)) * (0.85 + 0.2 * noise[part, 2])
    return np.clip(out, 0, 1)
