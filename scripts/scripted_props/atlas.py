"""Paints the shared 256 px albedo atlases, stone, clutter, wares and arms (numpy, seeded). Colours are mixes of art-bible palette values.

Every surface is a small height field with a fixed top-left light rubbed into the colour, the way a hand-painted
texture is shaded, then quantised softly so it reads as brush patches. Painted at 4x and box-filtered down.
"""
import numpy as np

SIZE = 256
SS = 4
# region: [x, y, width, height, seed key], in pixels from the top left. The seed key fixes a region's random stream, so
# moving, adding or repainting one region leaves the others as they are.
ATLASES = {
    "stone": {  # masonry and what lies on it: walls, floors, pillars, stairs, the burial niches
        **{f"stone{i}": [64 * (i % 2), 40 * (i // 2), 64, 40, i] for i in range(8)},
        "rubble": [0, 160, 56, 48, 8], "slab0": [56, 160, 56, 96, 9], "stone_side": [112, 160, 16, 96, 10],
        "dark": [0, 208, 28, 20, 13], "wax": [28, 208, 28, 20, 14], "levy_blade": [0, 228, 56, 14, 40],
        "bone": [0, 242, 28, 14, 41], "wrap": [28, 242, 28, 14, 42],
        **{f"flag{i}": [128 + 64 * (i % 2), 64 * (i // 2), 64, 64, 43 + i] for i in range(4)},
        "slab1": [128, 128, 56, 96, 47], "slab2": [184, 128, 56, 96, 48], "grit": [240, 128, 16, 96, 49],
        "lintel": [128, 224, 128, 32, 50],
    },
    "clutter": {  # wood, iron and fire: crates, barrels, braziers, weapons
        **{f"stave{i}": [0, 20 * i, 128, 20, 60 + i] for i in range(4)},
        **{f"post{i}": [0, 80 + 16 * i, 128, 16, 64 + i] for i in range(3)},
        "flame": [0, 128, 64, 80, 28], "head": [64, 128, 64, 64, 68],
        "end0": [0, 208, 28, 28, 11], "end1": [28, 208, 28, 28, 12], "dark": [0, 236, 28, 20, 13],
        **{f"plank{i}": [128, 16 * i, 128, 16, 15 + i] for i in range(5)},
        "plank5": [128, 204, 128, 16, 20], "plank6": [128, 220, 128, 16, 21],
        "iron": [128, 80, 64, 64, 22], "soot": [192, 80, 64, 32, 23], "embers": [192, 112, 64, 32, 24],
        "strap": [128, 144, 128, 12, 25], "blade": [128, 156, 128, 24, 26], "leather": [128, 180, 64, 24, 27],
        "brass": [192, 180, 32, 24, 29], "steel": [224, 180, 32, 24, 30],
    },
    "wares": {  # small things picked up and carried: bottles, their stoppers and labels
        "vial": [0, 0, 160, 128, 80], "glass": [160, 0, 64, 64, 81], "cork": [224, 0, 32, 64, 82],
        "sealwax": [160, 64, 64, 64, 83], "cord": [0, 128, 128, 16, 84], "tag": [128, 128, 64, 64, 85],
        "dark": [224, 64, 32, 32, 13],
    },
    "arms": {  # shields with something painted on them: the face, upright boards for the back, and fittings
        "line_face": [0, 0, 144, 216, 90], **{f"upright{i}": [144 + 36 * i, 0, 36, 216, 91 + i] for i in range(3)},
        "iron": [0, 216, 128, 40, 94], "leather": [128, 216, 64, 24, 27], "post0": [128, 240, 128, 16, 95],
        "steel": [192, 216, 32, 24, 30], "dark": [224, 216, 32, 24, 13],
    },
}


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float) / 255


SLATE, RAIN, PEAT, IRON = rgb("736B66"), rgb("4D4740"), rgb("2E2926"), rgb("242424")
OAK, LEATHER, BONE = rgb("8C5933"), rgb("4A2A10"), rgb("CCB484")
AMBER, GOLD, RED, TEAL = rgb("FFCC80"), rgb("9C7A2E"), rgb("C71F14"), rgb("0C5454")
BLACK = PEAT * 0.45


def mix(a, b, t):
    t = np.clip(t, 0, 1)
    return a + (b - a) * (t[..., None] if np.ndim(t) else t)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def value_noise(rng, h, w, ch, cw):
    g = rng.random((ch + 2, cw + 2))
    y, x = np.linspace(0, ch, h, endpoint=False), np.linspace(0, cw, w, endpoint=False)
    yi, xi = y.astype(int), x.astype(int)
    fy, fx = y - yi, x - xi
    fy, fx = (fy * fy * (3 - 2 * fy))[:, None], (fx * fx * (3 - 2 * fx))[None, :]
    a, b = g[np.ix_(yi, xi)], g[np.ix_(yi, xi + 1)]
    c, d = g[np.ix_(yi + 1, xi)], g[np.ix_(yi + 1, xi + 1)]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(rng, h, w, ch, cw, octaves=3):
    out, amp, total = np.zeros((h, w)), 1.0, 0.0
    for o in range(octaves):
        out += amp * value_noise(rng, h, w, max(1, ch << o), max(1, cw << o))
        total += amp
        amp *= 0.5
    return out / total


def soft_steps(t, n):
    """Quantise to n levels with short ramps between them: brush patches, not smooth gradients."""
    k = np.clip(t, 0, 1) * n
    f = np.floor(k)
    return (f + step(0.3, 0.7, k - f)) / n


def light(height, k):
    """Painted light from the top left on a height field in final pixels (y runs down)."""
    gy, gx = np.gradient(height * SS)
    return np.clip(k * (0.5 * gx + 0.85 * gy), -1, 1)


def worley(rng, h, w, n):
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.full((2, h, w), 1e9)
    for _ in range(n):
        e = np.hypot(yy - rng.random() * h, xx - rng.random() * w)
        d[1] = np.where(e < d[0], d[0], np.minimum(d[1], e))
        d[0] = np.minimum(d[0], e)
    return d[0] / SS, d[1] / SS


def crack(rng, h, w, start, heading, length, wander=0.5):
    """Distance in final pixels to a wandering line."""
    yy, xx = np.mgrid[0:h, 0:w]
    d, p, a = np.full((h, w), 1e9), np.array(start, float) * SS, heading
    seg = 3.0 * SS
    for _ in range(int(length / 3)):
        a += rng.normal(0, wander)
        q = p + seg * np.array([np.cos(a), np.sin(a)])
        v = q - p
        t = np.clip(((xx - p[0]) * v[0] + (yy - p[1]) * v[1]) / (v @ v), 0, 1)
        d = np.minimum(d, np.hypot(xx - p[0] - t * v[0], yy - p[1] - t * v[1]))
        p, a = q, a * 0.8 + heading * 0.2
    return d / SS


def edge_distance(h, w):
    yy, xx = np.mgrid[0:h, 0:w]
    return np.minimum(np.minimum(yy, h - 1 - yy), np.minimum(xx, w - 1 - xx)) / SS


def stone(rng, h, w, tone, rim=True, cracks=1, streaks=True):
    big, fine = fbm(rng, h, w, 3, 4, 3), fbm(rng, h, w, 12, 18, 2)
    height = big * 5 + fine * 1.6
    worn = np.ones((h, w))
    if rim:  # an irregular, broken arris: the mortar shadow bites into it unevenly
        d = edge_distance(h, w) + (fbm(rng, h, w, 6, 9, 2) - 0.55) * 7
        worn = step(-2.5, 4.0, d)
        height += worn * 3
    near, _ = worley(rng, h, w, int(h * w / SS / SS / 22))
    pits = (1 - step(0.5, 1.5, near + fine * 1.2)) * step(0.40, 0.55, big)
    height -= pits * 1.3
    seam = np.zeros((h, w))
    for _ in range(cracks):
        c = crack(rng, h, w, (rng.uniform(0.15, 0.85) * w / SS, 0), np.pi / 2 + rng.normal(0, 0.5), rng.uniform(0.35, 0.8) * h / SS, 0.22)
        seam = np.maximum(seam, 1 - step(0.4, 1.3, c))
        height += step(0.3, 2.5, c) * 1.2
    t = 0.42 + (big - 0.5) * 1.0 + light(height, 0.38) * 0.6
    col = mix(mix(PEAT, RAIN, 0.55), mix(RAIN, SLATE, 0.10 + 1.05 * tone), soft_steps(t, 6))
    col = mix(col, SLATE * 1.22, step(0.72, 1.0, t) * 0.55)
    streak = step(0.55, 0.8, fbm(rng, h, w, 1, 14, 2)) * np.linspace(1, 0.25, h)[:, None]
    col = mix(col, PEAT, streak * 0.38 * streaks)
    lichen = step(0.66, 0.74, fbm(rng, h, w, 5, 8, 3)) * step(0.45, 0.6, big)
    col = mix(col, mix(BONE, RAIN, 0.55), lichen * 0.40)
    if rim:
        arris = np.exp(-((d - 3.6) / 1.5) ** 2) * step(0.42, 0.62, fbm(rng, h, w, 7, 10, 2))
        col = mix(col, mix(SLATE, BONE, 0.25), arris * 0.40)
    col = mix(col, PEAT * 0.6, (1 - worn) * 0.82)
    return mix(col, BLACK, np.maximum(seam * 0.85, pits * 0.30))


def plank(rng, h, w, age, wet=0.0, nails=True):
    yy, xx = np.mgrid[0:h, 0:w] / SS
    ph, pw = h / SS, w / SS
    warp = (fbm(rng, h, w, 2, 5, 2) - 0.5) * 5
    knots, ring = np.zeros((h, w)), np.zeros((h, w))
    for _ in range(rng.integers(0, 3)):
        cx, cy = rng.uniform(0.15, 0.85) * pw, rng.uniform(0.3, 0.7) * ph
        r = np.hypot((xx - cx) / 2.2, yy - cy)
        warp += np.sign(yy - cy) * 3.5 * np.exp(-(r / 3.5) ** 2)
        knots = np.maximum(knots, 1 - step(1.0, 2.0, r))
        ring = np.maximum(ring, (1 - step(2.0, 3.2, r)) * step(1.2, 2.0, r))
    # Grain: noise that is fine across the board and long along it, read through the knot warp
    lines = fbm(rng, 4 * h, w, 26, 5, 2)
    row = np.clip(((yy + warp) / ph * 0.5 + 0.25) * 4 * h, 0, 4 * h - 1).astype(int)
    grain = lines[row, np.arange(w)[None, :]]
    groove = step(0.56, 0.68, grain)
    height = grain * -7 + fbm(rng, h, w, 2, 6, 2) * 3
    d = np.minimum(yy, ph - yy) + (fbm(rng, h, w, 2, 16, 2) - 0.5) * 3.5
    ends = np.minimum(xx, pw - xx) + (fbm(rng, h, w, 6, 3, 2) - 0.5) * 9
    t = 0.45 + (fbm(rng, h, w, 1, 3, 2) - 0.5) * 0.45 + light(height, 0.3) * 0.45
    base = mix(mix(LEATHER, PEAT, 0.45), mix(mix(OAK, LEATHER, 0.45), SLATE, 0.15 + age), soft_steps(t, 6))
    col = mix(base, mix(OAK, SLATE, 0.6) * 1.12, step(0.72, 1.0, t) * 0.5)
    col = mix(col, BLACK, groove * 0.50)
    col = mix(col, BLACK, np.maximum(knots * 0.75, ring * 0.35))
    col = mix(col, PEAT * 0.8, (1 - step(0.0, 2.6, d)) * 0.75)
    col = mix(col, BLACK, (1 - step(-1.0, 7.0, ends)) * 0.60)
    for x0, side in ((0, 1), (pw, -1)):  # checks (drying splits) running in from the ends
        for _ in range(2):
            c = crack(rng, h, w, (x0, rng.uniform(0.2, 0.8) * ph), 0 if side > 0 else np.pi, rng.uniform(8, 26), 0.08)
            col = mix(col, BLACK, (1 - step(0.3, 0.9, c)) * 0.9)
    for x0 in (6.5, pw - 6.5) if nails else ():  # hand-forged nails and the rust they weep
        for y0 in (ph * 0.3, ph * 0.72):
            nx, ny = x0 + rng.normal(0, 0.8), y0 + rng.normal(0, 0.7)
            weep = np.exp(-((xx - nx) / 1.3) ** 2) * step(ny - 1, ny, yy) * np.exp(-np.maximum(yy - ny, 0) / 5)
            col = mix(col, LEATHER * 0.8, weep * 0.7)
            r = np.hypot(xx - nx, yy - ny)
            col = mix(col, IRON * 0.8, 1 - step(0.9, 1.5, r))
            col = mix(col, SLATE, (1 - step(0.2, 0.7, np.hypot(xx - nx + 0.4, yy - ny + 0.4))) * 0.7)
    return mix(col, BLACK, wet * (0.3 + 0.4 * fbm(rng, h, w, 1, 3, 2)) * 0.8)


def end_grain(rng, h, w):
    yy, xx = np.mgrid[0:h, 0:w] / SS
    r = np.hypot(xx - rng.uniform(0.2, 0.8) * w / SS, yy - h / SS * 1.1) + fbm(rng, h, w, 4, 4, 2) * 4
    t = 0.45 + 0.35 * np.sin(r * 2.1) + (fbm(rng, h, w, 6, 6, 2) - 0.5) * 0.6
    col = mix(mix(LEATHER, PEAT, 0.6), mix(OAK, SLATE, 0.45), soft_steps(t, 4))
    return mix(col, BLACK, (1 - step(0, 4, edge_distance(h, w))) * 0.6)


def iron(rng, h, w, rust=0.35, bright=0.0, dents=26):
    near, second = worley(rng, h, w, dents)
    height = np.minimum(near, 5) * 0.9 + fbm(rng, h, w, 14, 14, 2) * 2.0
    big = fbm(rng, h, w, 4, 4, 3)
    t = 0.40 + bright + (big - 0.5) * 0.6 + light(height, 0.5) * 0.5
    col = mix(IRON * 0.62, mix(SLATE.mean() * np.array([0.93, 0.99, 1.06]), IRON, 0.15), soft_steps(t, 5) * 0.85)
    patch = step(0.62 - 0.22 * rust, 0.72 - 0.16 * rust, fbm(rng, h, w, 4, 5, 4))
    scale = mix(mix(LEATHER, IRON, 0.75), mix(mix(OAK, LEATHER, 0.6), IRON, 0.45), soft_steps(t * 0.9 + (fbm(rng, h, w, 16, 16, 1) - 0.5) * 0.7, 4))
    return mix(col, scale, patch * 0.7)


def strap(rng, h, w):
    yy, xx = np.mgrid[0:h, 0:w] / SS
    ph = h / SS
    col = iron(rng, h, w, 0.55, 0.05, 30)
    d = np.minimum(yy, ph - yy) + (fbm(rng, h, w, 2, 20, 2) - 0.5) * 2
    col = mix(col, SLATE * 0.95, (1 - step(0.3, 1.5, np.abs(d - 0.9))) * 0.55)
    col = mix(col, BLACK, (1 - step(-0.4, 0.5, d)) * 0.8)
    for x0 in range(8, 128, 16):
        nx, ny = x0 + rng.normal(0, 0.9), ph / 2 + rng.normal(0, 0.5)
        r = np.hypot(xx - nx, yy - ny)
        col = mix(col, BLACK, (1 - step(2.4, 3.6, r)) * 0.8)
        lit = 0.45 - 0.16 * (xx - nx) - 0.26 * (yy - ny)
        col = mix(col, mix(np.broadcast_to(IRON * 0.8, col.shape), SLATE * 1.1, lit), 1 - step(1.9, 2.5, r))
    return col


def blade(rng, h, w):
    """Along x from the guard to the point, across y from edge to edge; the fuller is the middle third."""
    yy, xx = np.mgrid[0:h, 0:w] / SS
    a, along = np.abs(yy / (h / SS) - 0.5) * 2, xx / (w / SS)
    scratch = fbm(rng, h, w, 26, 4, 2)
    big = fbm(rng, h, w, 2, 9, 3)
    t = 0.50 + (big - 0.5) * 0.85 + (scratch - 0.5) * 0.7 + 0.14 * np.sign(0.5 - yy / (h / SS)) * (a > 0.3)
    col = mix(mix(IRON, RAIN, 0.45), SLATE.mean() * np.array([1.02, 1.10, 1.19]), soft_steps(t, 6))
    fuller_end = 1 - step(0.60, 0.68, along)
    col = mix(col, IRON * 0.8, (1 - step(0.20, 0.32, a)) * fuller_end * 0.72)
    col = mix(col, SLATE.mean() * np.array([1.38, 1.46, 1.54]), step(0.84, 0.92, a + (value_noise(rng, h, w, 2, 40) - 0.5) * 0.16) * 0.8)
    pit = step(0.63, 0.72, fbm(rng, h, w, 6, 30, 3)) * step(0.0, 0.25, 1.05 - along * 0.55)
    col = mix(col, mix(LEATHER, IRON, 0.65), pit * 0.7)
    rust = step(0.60, 0.78, fbm(rng, h, w, 3, 14, 3) + 0.30 * (1 - step(0.0, 0.16, along)))
    return mix(col, mix(LEATHER, RAIN, 0.45) * 0.85, rust * 0.5)


def leather(rng, h, w):
    yy, xx = np.mgrid[0:h, 0:w] / SS
    s = (xx + yy * 0.33 + (fbm(rng, h, w, 3, 6, 2) - 0.5) * 2.4) / 8.0
    f = s - np.floor(s)
    t = 0.30 + 0.55 * np.sin(np.pi * np.clip(f, 0, 1)) + (fbm(rng, h, w, 8, 20, 2) - 0.5) * 0.8
    col = mix(mix(LEATHER, PEAT, 0.8) * 0.75, mix(LEATHER, RAIN, 0.25) * 1.05, soft_steps(t, 5))
    return mix(col, BLACK, (1 - step(0.06, 0.2, np.minimum(f, 1 - f))) * 0.85)


def embers(rng, h, w):
    near, second = worley(rng, h, w, 34)
    gap, heat = second - near, fbm(rng, h, w, 3, 5, 2)
    col = mix(np.broadcast_to(BLACK, (h, w, 3)), PEAT * 1.25, soft_steps(1 - near / 5, 3))
    glow = (1 - step(0.2, 1.9, gap)) * step(0.34, 0.60, heat)
    col = mix(col, mix(RED, AMBER, 0.38), glow)
    col = mix(col, AMBER, (1 - step(0.1, 0.9, gap)) * step(0.50, 0.66, heat))
    return mix(col, mix(SLATE, RAIN, 0.3), step(0.62, 0.75, fbm(rng, h, w, 6, 10, 2)) * 0.45)


# The burial slab's outline, (fraction from the top, fraction of the half width): head, neck, shoulders, straight down
SLAB_OUTLINE = [(0.0, 0.20), (0.035, 0.38), (0.105, 0.43), (0.175, 0.40), (0.225, 0.70), (0.285, 0.93), (0.62, 0.90), (1.0, 0.98)]


def slab(rng, h, w, crack_at=0.70, lines=(0.385, 0.46, 0.54)):
    """A sealed burial slab in worn relief: a shrouded figure inside a raised edge, and the Keepers' three stacked lines
    cut straight across its chest and rubbed with soot."""
    yy, xx = np.mgrid[0:h, 0:w] / SS
    ph, pw = h / SS, w / SS
    x, y = xx / pw - 0.5, yy / ph
    rough = (fbm(rng, h, w, 9, 6, 2) - 0.5) * 0.05
    half = np.interp(y, *zip(*SLAB_OUTLINE)) / 2
    inside = (half - np.abs(x)) * pw + rough * 30  # px in from the slab's edge
    groove = np.exp(-((inside - 5.0) / 1.3) ** 2) * step(0.03, 0.08, y)
    body = np.clip((inside - 6.0) / 9.0, 0, 1)
    face = np.hypot(x / 0.115, (y - 0.115) / 0.060)
    hollow = 1 - step(0.55, 1.05, face + rough * 5)
    sweep = x * 34 + np.abs(x) * 26 * (1 - y) + rough * 26  # the shroud hangs from the shoulders and gathers at the feet
    folds = (0.5 + 0.5 * np.sin(sweep)) ** 2 * step(0.56, 0.72, y) * body
    cut, below, soot = np.zeros((h, w)), np.zeros((h, w)), np.zeros((h, w))
    for at in lines:
        tilt, thick = rng.uniform(-0.035, 0.035), rng.uniform(0.0105, 0.0135)
        d = y - at - tilt * x + (value_noise(rng, h, w, 1, 9) - 0.5) * 0.012
        reach = 1 - step(-0.01, 0.02, np.abs(x) - 0.335 + rng.uniform(-0.03, 0.02) * np.sign(x))
        cut = np.maximum(cut, (1 - step(thick * 0.6, thick * 1.35, np.abs(d))) * reach)
        below = np.maximum(below, np.exp(-((d - thick * 1.9) / 0.006) ** 2) * reach)
        soot = np.maximum(soot, np.exp(-(d / 0.030) ** 2) * reach)
    height = np.sqrt(body) * 5 - groove * 3 - hollow * 5 + folds * 2.2 - cut * 4 + fbm(rng, h, w, 14, 9, 3) * 3.5
    c = crack(rng, h, w, (0, ph * crack_at), -0.35, 70, 0.35)
    height += step(0.3, 2.0, c) * 1.6
    big = fbm(rng, h, w, 5, 3, 3)
    t = 0.44 + (big - 0.5) * 0.7 + light(height, 0.32) * 0.75 + body * 0.08
    col = mix(PEAT * 0.9, mix(SLATE, BONE, 0.22), soft_steps(t, 6))
    col = mix(col, BLACK, np.maximum(groove * 0.55, hollow * 0.60))
    col = mix(col, BLACK, soot * step(0.30, 0.65, fbm(rng, h, w, 12, 5, 2)) * 0.55)
    col = mix(col, mix(SLATE, BONE, 0.35), below * 0.55)
    col = mix(col, BLACK * 0.8, np.maximum(cut * 0.92, (1 - step(0.4, 1.2, c)) * 0.75))
    col = mix(col, PEAT * 0.6, (1 - step(0.0, 3.0, inside)) * 0.5)
    return mix(col, PEAT * 0.8, step(0.70, 1.0, y) * 0.45 + step(0.55, 0.75, fbm(rng, h, w, 1, 9, 2)) * 0.22)


def lintel(rng, h, w):
    """The long stone over a doorway, with the three lines running its length."""
    y = np.mgrid[0:h, 0:w][0] / h
    col = stone(rng, h, w, 0.6, cracks=0)
    wander = (fbm(rng, h, w, 1, 9, 2) - 0.5) * 0.10
    x = np.mgrid[0:h, 0:w][1] / w
    for at in (0.30, 0.50, 0.70):  # stopping short of the ends, and worn away in places
        reach = step(0.09, 0.115, x + rng.uniform(-0.02, 0.02)) * step(0.09, 0.115, 1 - x + rng.uniform(-0.02, 0.02))
        worn = step(0.22, 0.40, fbm(rng, h, w, 1, 7, 2)) * reach
        d = y + wander * 0.45 - at
        col = mix(col, SLATE * 1.12, np.exp(-((d - 0.075) / 0.025) ** 2) * 0.55 * worn)
        col = mix(col, BLACK, (1 - step(0.026, 0.050, np.abs(d))) * 0.95 * worn)
    return col


def levy_blade(rng, h, w):
    """Black, pitted iron with a paler ragged edge, along x from the shoulders to the point."""
    a = np.abs(np.mgrid[0:h, 0:w][0] / h - 0.5) * 2
    col = iron(rng, h, w, 0.55, 0.06, 10)
    return mix(col, SLATE * 1.15, step(0.62, 0.95, a + (value_noise(rng, h, w, 2, 18) - 0.5) * 0.5) * 0.75)


def barrel_head(rng, h, w):
    """Four boards across a round lid."""
    parts = [plank(rng, h // 4, w, 0.35 + 0.1 * (i % 2), 0.3, nails=False) for i in range(4)]
    return np.concatenate(parts)


def flame(rng, h, w):
    """Along x from the root to the tip, across y from the hot heart to the edge."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    lick = (fbm(rng, h, w, 5, 3, 3) - 0.5) * 0.5
    heat = np.clip(xx * 0.75 + yy * 0.45 + lick * (0.3 + xx), 0, 1)
    col = mix(np.broadcast_to(np.minimum(AMBER * 1.05, 1), (h, w, 3)), mix(AMBER, RED, 0.45), step(0.20, 0.55, heat))
    return mix(col, mix(RED, LEATHER, 0.35), step(0.60, 0.95, heat))


def vial(rng, h, w):
    """Dark bottle glass, along x from the foot to the lip and across y once round: a deep red draught to just over the
    shoulder, lit through from the side away from the light, with a hard streak where the glass catches it."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    swirl = (fbm(rng, h, w, 3, 3, 3) - 0.5)
    turn = np.cos(4 * np.pi * (yy - 0.36 + swirl * 0.05))  # two lit sides, so one faces the camera from anywhere
    level = 0.60 + 0.006 * np.sin(4 * np.pi * yy)
    empty = mix(BLACK, mix(PEAT, SLATE, 0.45), soft_steps(0.42 + 0.35 * turn + swirl * 0.7, 5))
    depth = np.clip(0.40 + 0.42 * turn + swirl * 0.8 - 0.55 * np.abs(xx / level - 0.42), 0, 1)
    draught = mix(mix(RED, BLACK, 0.88), mix(RED, LEATHER, 0.10), soft_steps(depth ** 1.25, 6))
    col = mix(draught, empty, step(level - 0.006, level + 0.006, xx))
    col = mix(col, mix(RED, BONE, 0.35) * 0.62, np.exp(-((xx - level + 0.012) / 0.008) ** 2) * 0.7)  # the draught's rim
    col = mix(col, BLACK, (1 - step(0.0, 0.07, xx)) * 0.7)  # thick glass at the foot
    for at, wide, k in ((0.13, 0.020, 0.85), (0.63, 0.020, 0.85), (0.19, 0.008, 0.45), (0.69, 0.008, 0.45)):
        streak = np.exp(-(((yy - at) + 0.012 * np.sin(7 * xx)) / wide) ** 2)
        run = step(0.10, 0.16, xx) * (1 - step(0.50, 0.56, xx)) + step(0.70, 0.74, xx) * (1 - step(0.86, 0.90, xx)) * 0.7
        col = mix(col, mix(SLATE, BONE, 0.65), step(0.35, 0.75, streak) * run * k)
    grime = step(0.55, 0.75, fbm(rng, h, w, 6, 8, 3))
    return mix(col, mix(PEAT, RAIN, 0.5), grime * 0.30)


def sealwax(rng, h, w):
    """Dull oxblood wax, scuffed paler on its high spots."""
    big = fbm(rng, h, w, 4, 4, 3)
    t = 0.45 + (big - 0.5) * 0.9 + light(big * 6, 0.4) * 0.5
    col = mix(mix(LEATHER, BLACK, 0.72), mix(RED, LEATHER, 0.80) * 0.85, soft_steps(t, 5))
    return mix(col, mix(LEATHER, BONE, 0.45), step(0.74, 0.95, t) * 0.5)


def cork(rng, h, w):
    pits = step(0.62, 0.72, fbm(rng, h, w, 9, 6, 2))
    col = mix(mix(OAK, PEAT, 0.45), mix(OAK, BONE, 0.40), soft_steps(fbm(rng, h, w, 3, 3, 3) * 1.5 - 0.25, 4))
    return mix(col, BLACK, pits * 0.6)


def cord(rng, h, w):
    """Twisted hemp, along x."""
    yy, xx = np.mgrid[0:h, 0:w] / SS
    s = (xx + yy * 0.8) / 5.0
    f = s - np.floor(s)
    col = mix(mix(LEATHER, PEAT, 0.4), mix(BONE, OAK, 0.40), soft_steps(np.sin(np.pi * f) * 0.8 + (fbm(rng, h, w, 3, 20, 2) - 0.5) * 0.6, 4))
    return mix(col, BLACK, (1 - step(0.05, 0.22, np.minimum(f, 1 - f))) * 0.6)


def tag(rng, h, w):
    """A scrap of vellum with a few uneven lines of faded ink."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    rough = fbm(rng, h, w, 6, 6, 3) - 0.5
    col = mix(mix(BONE, LEATHER, 0.50), mix(BONE, SLATE, 0.12), soft_steps(0.55 + rough * 1.4, 4))
    broken = step(0.30, 0.42, fbm(rng, h, w, 9, 14, 2))
    for at, end in ((0.32, 0.82), (0.46, 0.68), (0.60, 0.78), (0.76, 0.46)):
        line = (1 - step(0.010, 0.024, np.abs(yy - at + rough * 0.04))) * step(0.16, 0.20, xx) * (1 - step(end - 0.04, end, xx))
        col = mix(col, PEAT, line * broken * 0.7)
    return mix(col, mix(LEATHER, PEAT, 0.4), (1 - step(0.5, 5.0, edge_distance(h, w) + rough * 6)) * 0.65)


def bone(rng, h, w):
    t = 0.55 + (fbm(rng, h, w, 3, 8, 3) - 0.5) * 1.1
    return mix(mix(BONE, LEATHER, 0.55), BONE * 1.02, soft_steps(t, 4))


def flagstone(rng, h, w, tone, cracks):
    """Paving: trodden smooth and paler in the middle, dirt in the hollows and along the edges."""
    col = stone(rng, h, w, tone, cracks=cracks, streaks=False)
    d = edge_distance(h, w) / (min(h, w) / SS / 2)
    col = mix(col, mix(RAIN, SLATE, 0.75), step(0.25, 0.9, d) * step(0.35, 0.6, fbm(rng, h, w, 3, 3, 3)) * 0.75)
    return mix(col, mix(PEAT, LEATHER, 0.15), step(0.52, 0.72, fbm(rng, h, w, 4, 4, 3)) * 0.30)


def grit(rng, h, w):
    return mix(BLACK, mix(PEAT, RAIN, 0.4), soft_steps(fbm(rng, h, w, 30, 5, 2), 4))


def upright(rng, h, w, age, nails=False):
    """A board standing on end."""
    return plank(rng, w, h, age, nails=nails).transpose(1, 0, 2)


def line_face(rng, h, w):
    """Five upright boards with the Notch on them: a teal square, one corner cut away, laid over older coats that show
    where it has chipped. The paint is thin on the grain and gone along the joints."""
    n = 5
    col = np.concatenate([upright(rng, h, w * (i + 1) // n - w * i // n, [0.45, 0.7, 0.35, 0.6, 0.5][i], True) for i in range(n)], 1)
    yy, xx = np.mgrid[0:h, 0:w] / SS
    pw, ph = w / SS, h / SS
    half, cut = 0.39 * pw, 0.27 * pw
    x, y = xx - pw / 2, yy - ph / 2

    def square(dx, dy, size):
        """How far inside the notched square, in pixels: the top right corner is cut away on the slant."""
        a, c = x - dx, y - dy
        return np.minimum(size - np.maximum(np.abs(a), np.abs(c)), (2 * size - cut - (a - c)) / 1.414)
    rough = (fbm(rng, h, w, 40, 26, 3) - 0.5) * 5
    wear = fbm(rng, h, w, 9, 6, 4)
    joint = np.abs((xx / pw * n + 0.5) % 1 - 0.5) * pw / n
    grain = fbm(rng, h, w, 5, 60, 2)
    # Chips: worst at the joints, on the raised grain and low down, where it stood on the ground
    gone = wear + 0.20 * (1 - step(0.3, 2.0, joint)) + 0.28 * (grain - 0.5) + 0.10 * y / ph
    old, new = square(2.5, 3.0, half * 1.03) + rough, square(0, 0, half) + rough * 0.6
    ground = mix(mix(BONE, SLATE, 0.7), TEAL, 0.25)
    col = mix(col, ground * (0.8 + 0.3 * wear[..., None]), step(0, 1.2, old) * (1 - step(0.63, 0.67, gone)) * 0.8)
    t = 0.5 + (fbm(rng, h, w, 6, 5, 3) - 0.5) * 0.9 + (grain - 0.5) * 0.35
    paint = mix(mix(TEAL, PEAT, 0.35) * 0.8, mix(TEAL, SLATE, 0.38) * 0.95, soft_steps(t, 6))
    col = mix(col, paint, step(0, 1.0, new) * (1 - step(0.575, 0.605, gone)) * 0.96)
    for _ in range(5):  # blows: a pale cut with a dark edge under it
        at = rng.uniform(0.2, 0.8) * pw, rng.uniform(0.15, 0.8) * ph
        c = crack(rng, h, w, at, rng.uniform(0.6, 2.4), rng.uniform(8, 20), 0.12)
        col = mix(col, mix(OAK, SLATE, 0.45), (1 - step(0.2, 0.8, c)) * 0.7)
        col = mix(col, BLACK, (1 - step(0.2, 0.6, np.abs(c - 1.0))) * 0.4)
    return mix(col, BLACK, (1 - step(0.0, 9.0, edge_distance(h, w))) * 0.45)


def makers():
    """name -> painter(rng, h, w), for every atlas."""
    tones = [0.85, 0.55, 0.30, 0.70, 0.45, 0.95, 0.15, 0.60]
    out = {f"stone{i}": lambda r, h, w, i=i: stone(r, h, w, tones[i], cracks=0) for i in range(8)}
    out |= {f"plank{i}": lambda r, h, w, i=i: plank(r, h, w, [0.35, 0.55, 0.2, 0.7, 0.45, 0.3, 0.5][i], [0, 0, 0.3, 0, 0, 0.8, 0.9][i])
            for i in range(7)}
    out |= {f"stave{i}": lambda r, h, w, i=i: plank(r, h, w, [0.25, 0.45, 0.15, 0.6][i], [0.2, 0, 0.5, 0][i], nails=False) for i in range(4)}
    out |= {f"post{i}": lambda r, h, w, i=i: plank(r, h, w, [0.3, 0.5, 0.2][i], nails=False) for i in range(3)}
    out |= {f"flag{i}": lambda r, h, w, i=i: flagstone(r, h, w, [0.75, 0.5, 0.9, 0.6][i], [0, 1, 0, 0][i]) for i in range(4)}
    out |= {f"upright{i}": lambda r, h, w, i=i: upright(r, h, w, [0.45, 0.65, 0.3][i]) for i in range(3)}
    return out | {
        "line_face": line_face,
        "rubble": rubble, "slab0": slab, "slab1": lambda r, h, w: slab(r, h, w, 0.86), "slab2": lambda r, h, w: slab(r, h, w, 0.66),
        "stone_side": lambda r, h, w: stone(r, h, w, 0.2, False, 0) * 0.8, "lintel": lintel, "levy_blade": levy_blade, "bone": bone,
        "wrap": leather, "grit": grit, "end0": end_grain, "end1": end_grain, "head": barrel_head,
        "dark": lambda r, h, w: np.broadcast_to(BLACK, (h, w, 3)),
        "wax": lambda r, h, w: mix(mix(BONE, SLATE, 0.55), mix(BONE, SLATE, 0.1), soft_steps(fbm(r, h, w, 2, 8, 3) * 1.5 - 0.25, 4)),
        "iron": iron, "soot": lambda r, h, w: iron(r, h, w, 0.15, -0.2) * 0.75, "embers": embers, "strap": strap, "blade": blade,
        "leather": leather, "steel": lambda r, h, w: iron(r, h, w, 0.25, 0.28, 12),
        "brass": lambda r, h, w: mix(LEATHER * 0.55, GOLD * 0.85, soft_steps(fbm(r, h, w, 5, 6, 3) * 1.7 - 0.35, 5)), "flame": flame,
        "vial": vial, "glass": lambda r, h, w: mix(BLACK, mix(PEAT, RAIN, 0.5), soft_steps(fbm(r, h, w, 3, 3, 3), 4)),
        "cork": cork, "sealwax": sealwax, "cord": cord, "tag": tag,
    }


def paint(atlas, seed=1):
    """(SIZE, SIZE, 3) floats, top row first."""
    out = np.empty((SIZE, SIZE, 3))
    out[:] = PEAT
    paint_region = makers()
    for name, (x, y, w, h, key) in ATLASES[atlas].items():
        big = np.clip(paint_region[name](np.random.default_rng([seed, key]), h * SS, w * SS), 0, 1)
        out[y:y + h, x:x + w] = big.reshape(h, SS, w, SS, 3).mean((1, 3))
    return np.round(out * 255) / 255


def rubble(rng, h, w):
    near, second = worley(rng, h, w, 38)
    gap = second - near
    t = 0.45 + (fbm(rng, h, w, 6, 7, 3) - 0.5) + light(np.minimum(gap, 4) * 1.5, 0.4) * 0.4
    col = mix(PEAT * 0.8, mix(RAIN, SLATE, 0.3), soft_steps(t, 5))
    return mix(col, BLACK, (1 - step(0.3, 1.6, gap)) * 0.85)
