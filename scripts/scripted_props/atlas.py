"""Paints the one shared 256 px albedo atlas (numpy, seeded). Colours are mixes of art-bible palette values.

Every surface is a small height field with a fixed top-left light rubbed into the colour, the way a hand-painted
texture is shaded, then quantised softly so it reads as brush patches. Painted at 4x and box-filtered down.
"""
import numpy as np

SIZE = 256
SS = 4
REGIONS = {  # name: [x, y, width, height] in pixels from the top left
    **{f"stone{i}": [64 * (i % 2), 40 * (i // 2), 64, 40] for i in range(8)},
    "rubble": [0, 160, 56, 48], "slab": [56, 160, 56, 96], "stone_side": [112, 160, 16, 96],
    "end0": [0, 208, 28, 28], "end1": [28, 208, 28, 28], "dark": [0, 236, 28, 20], "wax": [28, 236, 28, 20],
    **{f"plank{i}": [128, 16 * i, 128, 16] for i in range(5)}, "plank5": [128, 204, 128, 16], "plank6": [128, 220, 128, 16],
    "iron": [128, 80, 64, 64], "soot": [192, 80, 64, 32], "embers": [192, 112, 64, 32], "strap": [128, 144, 128, 12],
    "blade": [128, 156, 128, 24], "leather": [128, 180, 64, 24], "brass": [192, 180, 32, 24], "steel": [224, 180, 32, 24],
    "flame": [128, 236, 128, 20],
}


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float) / 255


SLATE, RAIN, PEAT, IRON = rgb("736B66"), rgb("4D4740"), rgb("2E2926"), rgb("242424")
OAK, LEATHER, BONE = rgb("8C5933"), rgb("4A2A10"), rgb("CCB484")
AMBER, GOLD, RED = rgb("FFCC80"), rgb("9C7A2E"), rgb("C71F14")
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


def stone(rng, h, w, tone, rim=True, cracks=1):
    big, fine = fbm(rng, h, w, 3, 4, 3), fbm(rng, h, w, 12, 18, 2)
    height = big * 5 + fine * 1.6
    worn = np.ones((h, w))
    if rim:  # an irregular, broken arris: the mortar shadow bites into it unevenly
        d = edge_distance(h, w) + (fbm(rng, h, w, 6, 9, 2) - 0.62) * 9
        worn = step(-0.5, 4.5, d)
        height += worn * 5
    near, _ = worley(rng, h, w, int(h * w / SS / SS / 22))
    pits = (1 - step(0.5, 1.5, near + fine * 1.2)) * step(0.40, 0.55, big)
    height -= pits * 1.3
    seam = np.zeros((h, w))
    for _ in range(cracks):
        c = crack(rng, h, w, (rng.uniform(0.15, 0.85) * w / SS, 0), np.pi / 2 + rng.normal(0, 0.5), rng.uniform(0.35, 0.8) * h / SS, 0.22)
        seam = np.maximum(seam, 1 - step(0.4, 1.3, c))
        height += step(0.3, 2.5, c) * 1.2
    t = 0.42 + (big - 0.5) * 0.9 + light(height, 0.34) * 0.5
    col = mix(mix(PEAT, RAIN, 0.55), mix(RAIN, SLATE, 0.10 + 1.05 * tone), soft_steps(t, 6))
    col = mix(col, SLATE * 1.22, step(0.72, 1.0, t) * 0.55)
    streak = step(0.55, 0.8, fbm(rng, h, w, 1, 14, 2)) * np.linspace(1, 0.25, h)[:, None]
    col = mix(col, PEAT, streak * 0.38)
    lichen = step(0.66, 0.74, fbm(rng, h, w, 5, 8, 3)) * step(0.45, 0.6, big)
    col = mix(col, mix(BONE, RAIN, 0.55), lichen * 0.40)
    col = mix(col, BLACK, (1 - worn) * 0.80)
    return mix(col, BLACK, np.maximum(seam * 0.85, pits * 0.30))


def plank(rng, h, w, age, wet=0.0):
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
    t = 0.45 + (fbm(rng, h, w, 2, 7, 3) - 0.5) * 0.9 + light(height, 0.3) * 0.45
    base = mix(mix(LEATHER, PEAT, 0.45), mix(mix(OAK, LEATHER, 0.45), SLATE, 0.15 + age), soft_steps(t, 6))
    col = mix(base, mix(OAK, SLATE, 0.6) * 1.12, step(0.72, 1.0, t) * 0.5)
    col = mix(col, BLACK, groove * 0.62)
    col = mix(col, BLACK, np.maximum(knots * 0.75, ring * 0.35))
    col = mix(col, PEAT * 0.8, (1 - step(0.0, 2.6, d)) * 0.75)
    col = mix(col, BLACK, (1 - step(-1.0, 7.0, ends)) * 0.60)
    for x0, side in ((0, 1), (pw, -1)):  # checks (drying splits) running in from the ends
        for _ in range(2):
            c = crack(rng, h, w, (x0, rng.uniform(0.2, 0.8) * ph), 0 if side > 0 else np.pi, rng.uniform(8, 26), 0.08)
            col = mix(col, BLACK, (1 - step(0.3, 0.9, c)) * 0.9)
    for x0 in (6.5, pw - 6.5):  # hand-forged nails and the rust they weep
        for y0 in (ph * 0.3, ph * 0.72):
            nx, ny = x0 + rng.normal(0, 0.8), y0 + rng.normal(0, 0.7)
            weep = np.exp(-((xx - nx) / 1.3) ** 2) * step(ny - 1, ny, yy) * np.exp(-np.maximum(yy - ny, 0) / 5)
            col = mix(col, LEATHER * 0.8, weep * 0.7)
            r = np.hypot(xx - nx, yy - ny)
            col = mix(col, IRON * 0.8, 1 - step(0.9, 1.5, r))
            col = mix(col, SLATE, (1 - step(0.2, 0.7, np.hypot(xx - nx + 0.4, yy - ny + 0.4))) * 0.7)
    return mix(col, BLACK, wet * step(0.35, 0.65, fbm(rng, h, w, 2, 6, 2)) * 0.6)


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


def slab(rng, h, w):
    """A worn tomb relief: a shrouded figure holding a sword down its middle, in a raised border."""
    yy, xx = np.mgrid[0:h, 0:w] / SS
    x, y = xx / (w / SS) - 0.5, yy / (h / SS)
    rough = (fbm(rng, h, w, 9, 6, 2) - 0.5) * 0.05
    head = np.hypot(x / 0.13, (y - 0.225) / 0.095) - 1
    half = np.interp(y, [0.27, 0.34, 0.42, 0.66, 0.90], [0.09, 0.25, 0.27, 0.20, 0.24])
    body = np.maximum(np.abs(x) - half, np.maximum(0.29 - y, y - 0.90)) / 0.12
    figure = 1 - step(-0.18, 0.12, np.minimum(head, body) + rough * 4)
    face = 1 - step(-0.35, 0.05, np.hypot(x / 0.075, (y - 0.24) / 0.062) - 1)
    sx = np.abs(x + rough * 0.3)
    sword = ((sx < 0.036 - 0.03 * step(0.74, 0.86, y)) & (y > 0.53) & (y < 0.86) | (sx < 0.085) & (np.abs(y - 0.525) < 0.013)
             | (sx < 0.018) & (y > 0.43) & (y < 0.53) | (np.hypot(x / 0.045, (y - 0.415) / 0.028) < 1))
    folds = np.sin((x * (1.6 - y) * 42) + rough * 30) * step(0.45, 0.65, y) * figure * (1 - sword)
    border = 1 - step(3.0, 4.6, edge_distance(h, w) + rough * 20)
    height = figure * 5 + border * 5 + sword * 2.2 - face * 4 + folds * 0.8 + fbm(rng, h, w, 14, 9, 3) * 3.5
    c = crack(rng, h, w, (0, h / SS * 0.62), -0.45, 70, 0.35)
    height += step(0.3, 2.0, c) * 2
    big = fbm(rng, h, w, 5, 3, 3)
    t = 0.40 + (big - 0.5) * 0.7 + light(height, 0.30) * 0.6 + figure * 0.12
    col = mix(PEAT * 0.8, mix(SLATE, BONE, 0.12), soft_steps(t, 6))
    col = mix(col, BLACK, np.maximum(face * 0.8, (1 - step(0.4, 1.2, c)) * 0.85))
    return mix(col, PEAT * 0.8, step(0.6, 1.0, y) * 0.45 + step(0.55, 0.75, fbm(rng, h, w, 1, 9, 2)) * 0.25)


def flame(rng, h, w):
    along = np.linspace(0, 1, w)[None, :] + (fbm(rng, h, w, 3, 8, 2) - 0.5) * 0.30
    col = mix(np.broadcast_to(AMBER, (h, w, 3)), mix(AMBER, RED, 0.55), step(0.15, 0.65, along))
    return mix(col, mix(RED, LEATHER, 0.5), step(0.65, 1.05, along))


def paint(seed=1):
    """(SIZE, SIZE, 3) floats, top row first. Each region has its own generator, so editing one leaves the rest."""
    out = np.empty((SIZE, SIZE, 3))
    out[:] = PEAT
    tones = [0.85, 0.55, 0.30, 0.70, 0.45, 0.95, 0.15, 0.60]
    makers = {f"stone{i}": lambda r, h, w, i=i: stone(r, h, w, tones[i], cracks=[0, 1, 0, 0, 1, 0, 0, 0][i]) for i in range(8)}
    makers |= {f"plank{i}": lambda r, h, w, i=i: plank(r, h, w, [0.35, 0.55, 0.2, 0.7, 0.45, 0.3, 0.5][i], [0, 0, 0.3, 0, 0, 0.8, 0.9][i])
               for i in range(7)}
    makers |= {
        "rubble": lambda r, h, w: rubble(r, h, w), "slab": slab, "stone_side": lambda r, h, w: stone(r, h, w, 0.2, False, 0) * 0.8,
        "end0": end_grain, "end1": end_grain, "dark": lambda r, h, w: np.broadcast_to(BLACK, (h, w, 3)),
        "wax": lambda r, h, w: mix(mix(BONE, SLATE, 0.55), mix(BONE, SLATE, 0.1), soft_steps(fbm(r, h, w, 2, 8, 3) * 1.5 - 0.25, 4)),
        "iron": iron, "soot": lambda r, h, w: iron(r, h, w, 0.15, -0.2) * 0.75, "embers": embers, "strap": strap, "blade": blade,
        "leather": leather, "steel": lambda r, h, w: iron(r, h, w, 0.25, 0.28, 12),
        "brass": lambda r, h, w: mix(LEATHER * 0.55, GOLD * 0.85, soft_steps(fbm(r, h, w, 5, 6, 3) * 1.7 - 0.35, 5)), "flame": flame,
    }
    for k, (name, (x, y, w, h)) in enumerate(REGIONS.items()):
        rng = np.random.default_rng([seed, k])
        big = np.clip(makers[name](rng, h * SS, w * SS), 0, 1)
        out[y:y + h, x:x + w] = big.reshape(h, SS, w, SS, 3).mean((1, 3))
    return np.round(out * 255) / 255


def rubble(rng, h, w):
    near, second = worley(rng, h, w, 38)
    gap = second - near
    t = 0.45 + (fbm(rng, h, w, 6, 7, 3) - 0.5) + light(np.minimum(gap, 4) * 1.5, 0.4) * 0.4
    col = mix(PEAT * 0.8, mix(RAIN, SLATE, 0.3), soft_steps(t, 5))
    return mix(col, BLACK, (1 - step(0.3, 1.6, gap)) * 0.85)
