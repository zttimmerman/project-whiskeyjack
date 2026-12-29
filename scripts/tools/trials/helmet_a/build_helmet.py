"""Rebuild assets/trials/helmet_a/helmet.glb from nothing (trial asset: Frontier Line officer's helm).

    scripts/tools/godot_timeout.sh BLENDER_TIMEOUT 120 helmet \
        /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup \
        -P scripts/tools/trials/helmet_a/build_helmet.py [-- <out.glb>]

Everything is modelled in the character's bind space (metres, facing -Y, Z up), then moved so the
origin is the Head bone's bind position. Plates are grids over (azimuth, height): azimuth 0 is the
front, + is the wearer's left (+X), 180 the nape. Each plate owns a rectangle of the 256 px atlas,
so a plate's border is its rectangle's border and edge wear can be painted straight onto it.
"""

import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "../../../.."))
ARGS = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
OUT = os.path.abspath(ARGS[0]) if ARGS else os.path.join(ROOT, "assets/trials/helmet_a/helmet.glb")

HEAD_BONE = Vector((0.0, 0.0174, 1.5998))  # line_soldier.glb, bind pose
AXIS_Y = 0.005  # the skull's middle, which the plates wrap around
MAX_TRIS = 1500
TEX = 256

# Atlas rectangles in pixels: x, y (from the top), width, height
RECT = {
    "bowl": (0, 0, 256, 64),
    "brow": (0, 64, 128, 28),
    "bevor": (0, 92, 128, 64),
    "cheek_l": (128, 64, 64, 72),
    "cheek_r": (192, 64, 64, 72),
    "lame0": (0, 156, 128, 20),
    "lame1": (0, 176, 128, 20),
    "lame2": (0, 196, 128, 20),
    "comb": (128, 136, 128, 28),
    "trim": (128, 164, 128, 12),
    "leather": (128, 176, 128, 32),
    "rondel": (128, 208, 32, 32),
    "brass": (160, 208, 24, 24),
    "teal": (184, 208, 24, 24),
    "nasal": (208, 208, 16, 32),
    "rivet_b": (224, 208, 8, 8),
    "rivet_i": (232, 208, 8, 8),
    "dark": (240, 208, 16, 16),
    "lip_i": (0, 220, 128, 8),
    "lip_b": (0, 230, 128, 8),
    "lip_l": (0, 240, 128, 8),
}


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def curve(points, x):
    """Piecewise-linear lookup through [(x, y), ...]."""
    if x <= points[0][0]:
        return points[0][1]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x <= x1:
            return lerp(y0, y1, (x - x0) / (x1 - x0))
    return points[-1][1]


def ring(az, z, scale=1.0, push=0.0):
    """A point on the helm's plan oval at azimuth az (degrees); push is extra metres outward."""
    a = math.radians(az)
    front = math.cos(a)
    rx, ry = 0.113, 0.124 if front > 0 else 0.120
    r = scale / math.sqrt((math.sin(a) / rx) ** 2 + (front / ry) ** 2) + push
    return Vector((r * math.sin(a), AXIS_Y - r * front, z))


class Mesh:
    def __init__(self):
        self.verts, self.faces, self.uvs = [], [], []

    def add(self, pts, uvs, flip=False):
        """One polygon, counter-clockwise from outside; degenerate corners are dropped."""
        keep = [i for i in range(len(pts)) if (pts[i] - pts[i - 1]).length > 1e-6]
        if len(keep) < 3:
            return
        if flip:
            keep.reverse()
        base = len(self.verts)
        self.verts += [pts[i] for i in keep]
        self.uvs += [uvs[i] for i in keep]
        self.faces.append(list(range(base, base + len(keep))))

    def grid(self, rows, rect, flip=False, closed=False):
        """rows[i][j]: i runs down, j runs with rising azimuth."""
        n, m = len(rows) - 1, len(rows[0]) - 1
        for i in range(n):
            for j in range(m):
                q = [rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]]
                t = [(j / m, i / n), (j / m, (i + 1) / n), ((j + 1) / m, (i + 1) / n), ((j + 1) / m, i / n)]
                self.add(q, [uv(rect, *p) for p in t], flip)

    def lip(self, edge, inward, rect, flip=False):
        """Plate thickness: turns an edge (run with the outside on its right) by the inward vectors."""
        m = len(edge) - 1
        for j in range(m):
            q = [edge[j], edge[j] + inward[j], edge[j + 1] + inward[j + 1], edge[j + 1]]
            t = [(j / m, 0), (j / m, 1), ((j + 1) / m, 1), ((j + 1) / m, 0)]
            self.add(q, [uv(rect, *p) for p in t], flip)


def uv(rect, u, v):
    x, y, w, h = RECT[rect]
    return ((x + 0.75 + u * (w - 1.5)) / TEX, 1 - (y + 0.75 + v * (h - 1.5)) / TEX)


def inward(p, depth, rise=0.0):
    d = Vector((-p.x, AXIS_Y - p.y, 0))
    return d.normalized() * depth + Vector((0, 0, rise))


def plate(m, rows, rect, lips="b", depth=0.006, lip_rect="lip_i", flip=False, inner=False):
    """A plate with a turned edge on the named sides: t(op), b(ottom), l(ow azimuth), r(high azimuth).

    inner adds its inside face, for plates whose back can be seen past another plate."""
    m.grid(rows, rect, flip)
    if inner:
        m.grid([[p + inward(p, depth * 0.5) for p in r] for r in rows], "dark", not flip)
    sides = {
        "b": rows[-1],
        "t": rows[0][::-1],
        "l": [r[0] for r in rows],
        "r": [r[-1] for r in rows][::-1],
    }
    for s in lips:
        m.lip(sides[s], [inward(p, depth) for p in sides[s]], lip_rect, flip)


# ---------------------------------------------------------------- the helm

BOWL_Z, BOWL_H = 1.752, 0.136


def rim_dz(az):
    """The skull's rim and its trim peak at the brow and drop toward the nape, as a sallet's do."""
    c = math.cos(math.radians(az))
    return 0.007 * c**4 if c > 0 else -0.004 * abs(c) ** 1.5


# Comb heights from brow to nape: a long rise to a raked peak, then three steps down the back, like
# the lapped plates of a lobster tail. The dip at index 5 is a bite taken out by a blade.
COMB = [0.003, 0.009, 0.015, 0.021, 0.027, 0.025, 0.036, 0.043, 0.050, 0.036, 0.043, 0.030, 0.035, 0.021, 0.024, 0.006]


def bowl_point(az, phi):
    """phi 0 at the rim, 90 at the crown; a keeled, slightly back-raked skull."""
    s, c = math.sin(math.radians(phi)), math.cos(math.radians(phi))
    p = ring(az, BOWL_Z + BOWL_H * s, max(c, 0.0) ** 0.95)
    p.y += 0.010 * s
    p.z += rim_dz(az) * c * c
    return p


def build(m):
    # Skull. Two dents: a sword blow over the left temple, a knock at the right rear.
    cols = 20
    rows = []
    for phi in (90, 66, 43, 21, 0):
        rows.append([bowl_point(360 * j / cols, phi) for j in range(cols + 1)])
    for row, col, d in ((3, 3, 0.009), (2, 13, 0.010), (3, 13, 0.005)):
        rows[row][col] = rows[row][col] + inward(rows[row][col], d, -d * 0.4)
    m.grid(rows, "bowl")

    # Comb: a stepped iron ridge from the brow over the crown to the nape, with a thick rolled edge.
    path = []
    n = len(COMB) - 1
    for i in range(n + 1):
        t = i / n
        ang = lerp(12, 178, t)  # over the top: 0 front rim, 180 back rim
        p = bowl_point(0, ang) if ang <= 90 else bowl_point(180, 180 - ang)
        out = Vector((0, -math.cos(math.radians(ang)) * 0.85, math.sin(math.radians(ang)))).normalized()
        h = COMB[i]
        path.append((p - out * 0.010, p + out * h, out))
    for side in (1, -1):
        x = Vector((side, 0, 0))
        g = [[], [], [], []]
        for base, top, out in path:
            g[0].append(top + out * 0.004)
            g[1].append(top + x * 0.0085)
            g[2].append(top - out * 0.008 + x * 0.0050)
            g[3].append(base + x * 0.0200)
        # +X side: rising index runs front to back, which is rising azimuth there
        m.grid(g, "comb", flip=side < 0)
    for (base, top, out), s in ((path[0], 1), (path[-1], -1)):
        x = Vector((1, 0, 0))
        q = [top + out * 0.004, top - x * 0.0085, base - x * 0.0200, base + x * 0.0200, top + x * 0.0085]
        m.add(q, [uv("lip_i", a, b) for a, b in ((0.5, 0), (0.4, 0.3), (0.4, 1), (0.6, 1), (0.6, 0.3))], s < 0)

    # Riveted brass trim over the skull's rim.
    seg = 20
    lo = [ring(360 * j / seg, 1.745 + rim_dz(360 * j / seg), 1.0, 0.0065) for j in range(seg + 1)]
    hi = [ring(360 * j / seg, 1.762 + rim_dz(360 * j / seg), 1.0, 0.0050) for j in range(seg + 1)]
    m.grid([hi, lo], "trim")
    m.lip(lo, [inward(p, 0.008) for p in lo], "lip_b")
    m.lip(hi[::-1], [inward(p, 0.008, 0.002) for p in hi[::-1]], "lip_b")
    for k in range(14):
        az = 360 * (k + 0.5) / 14
        rivet(m, ring(az, 1.7535 + rim_dz(az), 1.0, 0.0052), ring(az, 1.754, 2.0), 0.0050, "rivet_b")

    # Brow: overhangs the eye slits, low at the nose and lifting outward.
    az_b = [-74, -58, -42, -28, -14, 0, 14, 28, 42, 58, 74]
    top, mid, bot = [], [], []
    for a in az_b:
        f = abs(a)
        prow = curve([(0, 0.019), (14, 0.013), (42, 0.007), (74, 0.004)], f)
        z = curve([(0, 1.700), (14, 1.7075), (28, 1.7145), (42, 1.7165), (58, 1.712), (74, 1.700)], f)
        top.append(ring(a, 1.750 + rim_dz(a), 1.0, 0.001))
        mid.append(ring(a, lerp(1.750 + rim_dz(a), z, 0.55), 1.0, 0.004 + prow * 0.7))
        bot.append(ring(a, z, 1.0, 0.007 + prow))
    plate(m, [top, mid, bot], "brow", "b", 0.014)

    # Face plate: a prow running from the slits to a blunt point under the chin.
    az_f = [-74, -58, -42, -28, -14, 0, 14, 28, 42, 58, 74]
    rows = []
    for v in (0, 0.18, 0.55, 1.0):
        row = []
        for a in az_f:
            f = abs(a)
            zt = curve([(0, 1.694), (14, 1.684), (28, 1.685), (42, 1.688), (58, 1.694), (74, 1.700)], f)
            zb = curve([(0, 1.566), (14, 1.571), (28, 1.580), (42, 1.594), (58, 1.612), (74, 1.624)], f)
            nose = curve([(0, 1.0), (14, 0.50), (28, 0.20), (42, 0.06), (74, 0)], f)
            bulge = curve([(0, 0.014), (0.18, 0.024), (0.55, 0.021), (1.0, 0.002)], v)
            taper = curve([(0, 1.0), (0.55, 0.98), (1.0, 0.90)], v)
            row.append(ring(a, lerp(zt, zb, v), taper, bulge * nose + 0.001))
        rows.append(row)
    plate(m, rows, "bevor", "tb", 0.012, inner=True)

    # Nasal: a rib joining the brow to the prow, so the slit reads as two eyes.
    nas = []
    for z, push, w in ((1.748, 0.007, 0.0100), (1.700, 0.030, 0.0085), (1.688, 0.030, 0.0075), (1.640, 0.029, 0.0035)):
        c = ring(0, z, 1.0, push)
        back = Vector((0, 0.022 if 1.68 < z < 1.71 else 0.012, 0))
        x = Vector((w, 0, 0))
        nas.append([c + back - x * 1.25, c, c + back + x * 1.25])
    m.grid(nas, "nasal")

    # Neck lames, back to front of the fan: each tucks under the one above and flares past it.
    for k in range(3):
        az0 = 74 + 4 * k
        cs = 12
        up, lw = [], []
        for j in range(cs + 1):
            a = lerp(az0, 360 - az0, j / cs)
            back = -math.cos(math.radians(a))  # 1 at the nape
            side = 1 - smooth(-0.1, 0.9, back)
            zt = 1.753 + rim_dz(a) - 0.021 * k - 0.006 * side * k
            zb = 1.730 - 0.0175 * k - 0.015 * side * (k + 0.4)
            zb -= 0.006 * max(0, back) ** 12  # a slight point on the spine
            fan = smooth(-0.25, 0.45, back)
            up.append(ring(a, zt, 1.0, 0.0010 + 0.0050 * k * fan))
            lw.append(ring(a, zb, 1.0, 0.0060 + (0.0068 + 0.0030 * max(back, 0)) * k * fan))
        plate(m, [up, lw], f"lame{k}", "blr", 0.008, inner=k == 2)

    # The Line's leather neck flap, under the lames and inside the collar.
    top, mid, bot = [], [], []
    for j in range(11):
        a = lerp(64, 296, j / 10)
        scallop = 0.006 if j % 2 else 0.0
        top.append(ring(a, 1.715, 0.99))
        mid.append(ring(a, 1.674, 0.98))
        bot.append(ring(a, 1.636 - scallop, 0.965))
    plate(m, [top, mid, bot], "leather", "blr", 0.005, "lip_l")

    # Cheek plates over the hinge line, each under a rondel.
    for side in (1, -1):
        rect = "cheek_l" if side > 0 else "cheek_r"
        rows = []
        for v in (0, 0.3, 0.66, 1.0):
            a0 = curve([(0, 64), (0.3, 57), (0.66, 45), (1.0, 50)], v)
            a1 = curve([(0, 102), (0.3, 108), (0.66, 106), (1.0, 92)], v)
            row = []
            for j in range(6):
                u = j / 5
                zb = curve([(0, 1.618), (0.5, 1.613), (1, 1.640)], u)
                z = lerp(1.742, zb, v)
                flare = curve([(0, 0.0075), (0.3, 0.0085), (0.66, 0.0105), (1, 0.0125)], v)
                taper = curve([(0, 1.0), (0.66, 0.99), (1.0, 0.945)], v)
                row.append(ring(lerp(a0, a1, u), z, taper, flare - 0.010 * v * u * u))
            rows.append(row)
        if side < 0:
            rows[2][2] = rows[2][2] + inward(rows[2][2], 0.007)
            rows = [[Vector((-p.x, p.y, p.z)) for p in r] for r in rows]
        plate(m, rows, rect, "blr", 0.008, flip=side < 0, inner=True)
        rondel(m, ring(side * 82, 1.722, 1.0, 0.0075), ring(side * 82, 1.722, 2.0), 0.0195)
        for a, z, push in ((64, 1.645, 0.0098), (90, 1.658, 0.0066)):
            rivet(m, ring(side * a, z, 0.99, push), ring(side * a, z, 2.0), 0.0045, "rivet_i")

    notch_badge(m)
    lining(m)


def frame(p, outward):
    n = Vector((outward.x - p.x, outward.y - p.y, 0)).normalized()
    up = Vector((0, 0, 1))
    return n, up.cross(n), up


def rivet(m, p, outward, r, rect, sides=5):
    n, x, y = frame(p, outward)
    rim = [p + x * r * math.cos(2 * math.pi * k / sides) + y * r * math.sin(2 * math.pi * k / sides) for k in range(sides)]
    tip = p + n * r * 0.75
    for k in range(sides):
        a, b = 2 * math.pi * k / sides, 2 * math.pi * (k + 1) / sides
        t = [(0.5 + 0.45 * math.cos(q), 0.5 - 0.45 * math.sin(q)) for q in (a, b)]
        m.add([rim[k], rim[(k + 1) % sides], tip], [uv(rect, *t[0]), uv(rect, *t[1]), uv(rect, 0.5, 0.5)])


def rondel(m, p, outward, r, sides=10):
    n, x, y = frame(p, outward)
    loops = []
    for rad, h in ((1.0, -0.006), (1.0, 0.004), (0.62, 0.0065)):
        loops.append([
            p + n * h + (x * math.cos(2 * math.pi * k / sides) + y * math.sin(2 * math.pi * k / sides)) * r * rad
            for k in range(sides)
        ])
    tip = p + n * 0.013

    def t(rad, k):
        a = 2 * math.pi * k / sides
        return uv("rondel", 0.5 + 0.5 * rad * math.cos(a), 0.5 - 0.5 * rad * math.sin(a))

    for k in range(sides):
        j = (k + 1) % sides
        m.add([loops[0][k], loops[0][j], loops[1][j], loops[1][k]], [t(1, k), t(1, j), t(0.94, j), t(0.94, k)])
        m.add([loops[1][k], loops[1][j], loops[2][j], loops[2][k]], [t(0.94, k), t(0.94, j), t(0.6, j), t(0.6, k)])
        m.add([loops[2][k], loops[2][j], tip], [t(0.6, k), t(0.6, j), t(0, 0)])


def notch_badge(m):
    """The Notch, the Line's insignia: a teal square with one corner cut away, in a brass setting."""
    c = Vector((0, AXIS_Y - 0.1375, 1.7745))
    up = Vector((0, 0.42, 1)).normalized()
    x = Vector((1, 0, 0))
    n = x.cross(up)

    def outline(s):
        k = 0.30 * s
        return [(-s, -s), (s, -s), (s, s - 2 * k), (s - 2 * k, s), (-s, s)]

    def loop(s, h):
        return [c + x * a + up * b + n * h for a, b in outline(s)]

    back, front, inset = loop(0.0215, -0.022), loop(0.0205, 0.0), loop(0.0150, 0.0)
    field = loop(0.0140, -0.0022)
    for k in range(5):
        j = (k + 1) % 5
        sq = [(0, 0), (1, 0), (1, 1), (0, 1)]
        m.add([back[k], back[j], front[j], front[k]], [uv("lip_b", *q) for q in sq])
        m.add([front[k], front[j], inset[j], inset[k]], [uv("brass", *q) for q in sq])
        m.add([inset[k], inset[j], field[j], field[k]], [uv("lip_b", *q) for q in sq])
    m.add(field, [uv("teal", 0.5 + a / 0.028, 0.5 - b / 0.028) for a, b in outline(0.014)])


def lining(m):
    """Faces inward only, so nobody looking up from below sees through the shell."""
    cols = 16
    rows = []
    for phi in (90, 40, 0):
        rows.append([lerp_in(bowl_point(360 * j / cols, phi)) for j in range(cols + 1)])
    low = []
    for j in range(cols + 1):
        a = 360 * j / cols
        f = min(a, 360 - a)
        z = curve([(0, 1.580), (45, 1.608), (58, 1.621), (74, 1.632), (90, 1.638), (180, 1.640)], f)
        low.append(ring(a, z, curve([(0, 0.90), (70, 0.92), (180, 0.945)], f)))
    rows.append(low)
    m.grid(rows, "dark", flip=True)


def lerp_in(p):
    return Vector((p.x * 0.97, AXIS_Y + (p.y - AXIS_Y) * 0.97, p.z - 0.003))


# ---------------------------------------------------------------- the texture

RNG = np.random.default_rng(1917)


def hexc(s):
    return np.array([int(s[i : i + 2], 16) / 255 for i in (0, 2, 4)])


IRON, IRON_HI, IRON_LO = hexc("45423e"), hexc("8a8377"), hexc("201e1c")
RUST, BRASS, BRASS_HI, BRASS_LO = hexc("4b3021"), hexc("574527"), hexc("8c7849"), hexc("2a2014")
LEATHER, LEATHER_HI, LEATHER_LO = hexc("38241a"), hexc("5f4632"), hexc("1a110c")
TEAL, TEAL_LO = hexc("0f4f50"), hexc("0a2f30")


def noise(w, h, cell, octaves=3):
    """Seeded value noise in 0..1."""
    out, amp, total = np.zeros((h, w)), 1.0, 0.0
    for _ in range(octaves):
        gw, gh = int(w / cell) + 3, int(h / cell) + 3
        g = RNG.random((gh, gw))
        ys, xs = np.arange(h) / cell, np.arange(w) / cell
        yi, xi = ys.astype(int), xs.astype(int)
        fy, fx = (ys - yi)[:, None], (xs - xi)[None, :]
        fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
        a, b = g[yi][:, xi], g[yi][:, xi + 1]
        c, d = g[yi + 1][:, xi], g[yi + 1][:, xi + 1]
        out += amp * ((a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy)
        total += amp
        amp, cell = amp * 0.55, max(cell / 2, 1.0)
    return out / total


def mix(img, color, a):
    img[:] = img * (1 - a[..., None]) + color * a[..., None]


def metal(w, h, base=IRON, hi=IRON_HI, lo=IRON_LO, edges="tblr", rust=0.5, shade=(1.0, 1.0), scratches=8):
    n = noise(w, h, 14)
    img = base * (0.72 + 0.56 * n)[..., None]
    v = np.linspace(shade[0], shade[1], h)[:, None, None]
    img = img * v
    mix(img, RUST, np.clip((noise(w, h, 10) - 0.56) * 4, 0, 1) * rust)
    mix(img, lo, np.clip((noise(w, h, 5) - 0.62) * 4, 0, 1) * 0.55)
    y, x = np.mgrid[0:h, 0:w]
    dist = {"t": y, "b": h - 1 - y, "l": x, "r": w - 1 - x}
    if edges:
        d = np.min([dist[e] for e in edges], axis=0)
        wear = np.clip(noise(w, h, 6) * 1.9 - 0.35, 0, 1)
        mix(img, lo, np.where((d >= 2) & (d < 4), 0.45, 0.0))
        mix(img, hi, np.where(d < 1, 0.85, np.where(d < 2, 0.55, 0.0)) * wear)
    for _ in range(scratches):
        scratch(img, hi, lo)
    return img


def scratch(img, hi, lo):
    """A thin nick, splatted between pixels so it stays fine at this resolution."""
    h, w = img.shape[:2]
    x, y = RNG.random() * w, RNG.random() * h
    a, ln = RNG.normal(0.25, 0.45), RNG.uniform(3, 12)
    k = RNG.uniform(0.10, 0.32)
    for t in np.arange(0, ln, 0.5):
        px, py = x + math.cos(a) * t, y + math.sin(a) * t
        fade = math.sin(math.pi * (t + 0.25) / ln)
        for ix in (int(px), int(px) + 1):
            for iy in (int(py), int(py) + 1):
                if 0 <= ix < w and 0 <= iy < h:
                    q = k * fade * (1 - abs(px - ix)) * (1 - abs(py - iy))
                    img[iy, ix] = img[iy, ix] * (1 - q) + hi * q


def dent(img, cx, cy, r):
    """Painted hollow: dark at its upper left, a worn bright lip at its lower right."""
    h, w = img.shape[:2]
    y, x = np.mgrid[0:h, 0:w]
    dx, dy = (x - cx) / r, (y - cy) / r
    d = np.hypot(dx, dy)
    mix(img, IRON_LO, np.clip(1 - d, 0, 1) * 0.6)
    mix(img, IRON_HI, np.clip(1 - np.abs(d - 0.95) * 4, 0, 1) * np.clip((dx + dy) * 0.4, 0, 0.35))


def paint():
    atlas = np.zeros((TEX, TEX, 3))
    atlas[:] = IRON_LO

    def put(name, img):
        x, y, w, h = RECT[name]
        assert img.shape[:2] == (h, w), name
        atlas[y : y + h, x : x + w] = np.clip(img, 0, 1)

    img = metal(256, 64, edges="", rust=0.55, shade=(1.12, 0.80), scratches=34)
    mix(img, IRON_LO, np.repeat(np.clip((np.arange(64) - 54) / 10, 0, 1)[:, None], 256, 1) * 0.6)
    dent(img, 38, 47, 9)
    dent(img, 166, 36, 11)
    put("bowl", img)

    img = metal(128, 28, edges="b", shade=(0.72, 1.18))
    put("brow", img)

    img = metal(128, 64, edges="tb", rust=0.6, shade=(1.08, 0.78), scratches=12)
    for side in (-1, 1):  # breaths: staggered slots either side of the prow
        for k in range(4):
            cx = 64 + side * (13 + 7 * k)
            y0, y1 = 25 + k * 2, 41 - k * 2 + (k % 2)
            img[y0:y1, cx - 1 : cx + 2] = IRON_LO * 0.35
            img[y0:y1, cx + 2] = lerp(img[y0:y1, cx + 2], IRON_HI, 0.55)
            img[y1, cx - 1 : cx + 2] = lerp(IRON, IRON_HI, 0.6)
    put("bevor", img)

    for name in ("cheek_l", "cheek_r"):
        img = metal(64, 72, edges="blr", shade=(0.85, 1.05), scratches=10)
        y, x = np.mgrid[0:72, 0:64]
        d = np.min([71 - y, x, 63 - x], axis=0)
        mix(img, IRON_LO, np.where(d == 6, 0.7, 0.0))  # an engraved border line
        mix(img, IRON_HI, np.where(d == 7, 0.25, 0.0))
        if name == "cheek_r":
            dent(img, 26, 46, 10)
        put(name, img)

    for k in range(3):
        img = metal(128, 20, edges="b", shade=(0.55, 1.12), scratches=6)
        for j in range(7):  # sliding rivets
            cx = 8 + j * 18
            img[11:14, cx : cx + 3] = IRON_LO
            img[11:13, cx : cx + 2] = IRON_HI * 0.95
        put(f"lame{k}", img)

    img = metal(128, 28, edges="t", rust=0.35, shade=(1.15, 0.62), scratches=8)
    mix(img, IRON_HI, np.repeat((np.arange(28) < 4)[:, None], 128, 1) * 0.6 * np.clip(noise(128, 28, 6) * 1.6 - 0.3, 0, 1))
    img[9] *= 0.4
    put("comb", img)

    img = metal(128, 12, BRASS, BRASS_HI, BRASS_LO, "tb", 0.25, scratches=5)
    mix(img, BRASS_LO, np.clip((noise(128, 12, 9) - 0.42) * 3, 0, 1) * 0.7)  # soot and tarnish
    put("trim", img)

    img = metal(128, 32, LEATHER, LEATHER_HI, LEATHER_LO, "b", 0.0, (0.55, 1.05), 8)
    img[26, ::4] = LEATHER_HI
    img[26, 1::4] = LEATHER_HI * 0.8
    put("leather", img)

    y, x = np.mgrid[0:32, 0:32]
    d = np.hypot(x - 15.5, y - 15.5) / 15.5
    img = metal(32, 32, edges="", scratches=2)
    brass = metal(32, 32, BRASS, BRASS_HI, BRASS_LO, "", 0.2, scratches=2)
    img[d > 0.62] = brass[d > 0.62]
    img[(d > 0.56) & (d < 0.66)] = BRASS_LO * 0.7
    mix(img, BRASS_HI, np.where(d > 0.88, 0.3, 0.0))
    mix(img, IRON_HI, np.where(d < 0.2, 0.5, 0.0))
    put("rondel", img)

    put("brass", metal(24, 24, BRASS, BRASS_HI, BRASS_LO, "tb", 0.2, scratches=2))
    img = metal(24, 24, TEAL, hexc("3d8580"), TEAL_LO, "", 0.0, scratches=2)
    mix(img, IRON, np.clip((noise(24, 24, 5) - 0.63) * 9, 0, 1) * 0.9)  # chipped enamel
    put("teal", img)
    img = metal(16, 32, edges="", shade=(0.9, 0.95), scratches=1)
    img[:, 7:9] = lerp(img[:, 7:9], IRON_HI, 0.7)
    put("nasal", img)
    put("rivet_b", np.full((8, 8, 3), BRASS_HI * 0.85))
    put("rivet_i", np.full((8, 8, 3), IRON_HI * 0.9))
    put("dark", np.full((16, 16, 3), hexc("14110f")))
    put("lip_i", metal(128, 8, lerp(IRON, IRON_HI, 0.35), edges="t", rust=0.0, shade=(1.0, 0.45), scratches=3))
    put("lip_b", metal(128, 8, BRASS, BRASS_HI, BRASS_LO, "t", 0.1, (0.95, 0.5), 2))
    put("lip_l", metal(128, 8, LEATHER_HI, LEATHER_HI, LEATHER_LO, "", 0.0, (1.0, 0.5), 0))
    return atlas


# ---------------------------------------------------------------- output


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = Mesh()
    build(m)

    me = bpy.data.meshes.new("Helmet")
    me.from_pydata([v - HEAD_BONE for v in m.verts], [], m.faces)
    layer = me.uv_layers.new(name="UVMap")
    for i, t in enumerate(m.uvs):  # from_pydata keeps one loop per vertex, in order
        layer.data[i].uv = t
    ob = bpy.data.objects.new("Helmet", me)
    bpy.context.scene.collection.objects.link(ob)

    import bmesh

    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.validate()
    for p in me.polygons:
        p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(30))
    tris = len(me.polygons)
    assert tris <= MAX_TRIS, f"{tris} triangles, over {MAX_TRIS}"

    rgb = paint()
    img = bpy.data.images.new("helmet_albedo", TEX, TEX, alpha=False)
    px = np.ones((TEX, TEX, 4), dtype=np.float32)
    px[..., :3] = rgb[::-1]
    img.pixels.foreach_set(px.ravel())
    img.pack()

    mat = bpy.data.materials.new("helmet")
    mat.use_nodes = True
    mat.use_backface_culling = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    me.materials.append(mat)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", export_yup=True, export_animations=False)
    lo = [min(v.co[i] for v in me.vertices) for i in range(3)]
    hi = [max(v.co[i] for v in me.vertices) for i in range(3)]
    print("HELMET", tris, "tris", "bounds", [round(x, 3) for x in lo], [round(x, 3) for x in hi], OUT)


main()
