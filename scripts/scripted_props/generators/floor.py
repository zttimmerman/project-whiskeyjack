"""A 4 m floor tile of worn flagstones in five rows, its surface at the origin. The rows' ends step in and out so a tile
interlocks with any other of the family, also turned half round; some flags are cracked, sunk or lost to the grit. half: a
tile 2 m long. sill: a 4 m strip that covers the joint where two floors meet across an opening."""
import numpy as np

ROWS = [-2.0, -1.22, -0.36, 0.36, 1.22, 2.0]  # symmetric, so a half turn lands on the same rows
TEETH = [0.24, -0.18, 0.0, 0.18, -0.24]  # row r and its opposite cancel, for the same reason
GAP = 0.013


def build(b, variant):
    if variant == "sill":
        return sill(b)
    rng = b.rng
    half = 1 if variant == "half" else 2
    b.loft([[(x, y, z) for x, y in ((-half, -2), (half, -2), (half, 2), (-half, 2))] for z in (-0.16, -0.05)], "dark")
    lost = (int(rng.integers(0, 5)), int(rng.integers(1, 3))) if variant == "broken" else None
    cracked = {(int(r), int(rng.integers(0, 4))) for r in rng.permutation(5)[:3 if variant == "broken" else 2]}
    for r in range(5):
        x0, x1 = -half + TEETH[r], half + TEETH[r]
        n = 2 if half == 1 else int(rng.integers(3, 6))
        cuts = np.linspace(x0, x1, n + 1)
        cuts[1:-1] += rng.uniform(-0.24, 0.24, n - 1) * 2 * half / n
        skew = np.r_[0, rng.uniform(-0.05, 0.05, n - 1), 0]
        for i in range(n):
            a, c, e = cuts[i] + GAP, cuts[i + 1] - GAP, (skew[i], skew[i + 1])
            quad = [np.array(p) for p in ((a - e[0], ROWS[r] + GAP), (c - e[1], ROWS[r] + GAP), (c + e[1], ROWS[r + 1] - GAP), (a + e[0], ROWS[r + 1] - GAP))]
            turn = rng.random(2) < 0.5
            if (r, i) == lost:
                flag(b, quad, quad, "rubble", turn, -0.028)
                for _ in range(5):
                    s = rng.uniform(0.10, 0.22)
                    x, y = (quad[0] + (quad[2] - quad[0]) * rng.uniform(0.25, 0.75, 2))
                    b.lump((x, y, -0.02), (s * 1.3, s, 0.07), b.pick("stone", 8))
                continue
            drop = rng.uniform(-0.010, 0.012) - (0.012 if rng.random() < 0.15 else 0)
            region = b.pick("flag", 4)
            if (r, i) in cracked:  # split across, one half settled lower
                s, t = rng.uniform(0.3, 0.7, 2)
                p, q = quad[0] + (quad[1] - quad[0]) * s, quad[3] + (quad[2] - quad[3]) * t
                g = np.array([0.007, 0])
                flag(b, [quad[0], p - g, q - g, quad[3]], quad, region, turn, drop)
                flag(b, [p + g, quad[1], quad[2], q + g], quad, region, turn, drop - rng.uniform(0.004, 0.008))
            else:
                flag(b, quad, quad, region, turn, drop)


def sill(b):
    """Four long stones across the opening, a finger proud of the floors on either side."""
    rng = b.rng
    b.loft([[(x, y, z) for x, y in ((-1.98, -0.26), (1.98, -0.26), (1.98, 0.26), (-1.98, 0.26))] for z in (-0.12, -0.04)], "dark")
    cuts = np.linspace(-2, 2, 5) + np.r_[0, rng.uniform(-0.22, 0.22, 3), 0]
    for i in range(4):
        a, c = cuts[i] + GAP / 2, cuts[i + 1] - GAP / 2
        deep = 0.31 + rng.uniform(-0.02, 0.02, 4)
        quad = [np.array(p) for p in ((a, -deep[0]), (c, -deep[1]), (c, deep[2]), (a, deep[3]))]
        flag(b, quad, quad, b.pick("flag", 4), rng.random(2) < 0.5, 0.018 + rng.uniform(-0.004, 0.004))


def flag(b, ring, picture, region, turn, drop):
    """One flagstone: a flat top inside a worn arris. The picture is laid over the whole stone, so halves still match."""
    rng = b.rng
    lo, hi = np.min(picture, 0), np.max(picture, 0)
    mid = sum(ring) / len(ring)
    tilt = rng.uniform(-0.006, 0.006, 2)
    top = [p + (mid - p) / np.linalg.norm(mid - p) * rng.uniform(0.03, 0.06) for p in ring]
    rings = [[(*p, -0.10) for p in ring], [(*p, drop - 0.016) for p in ring], [(*p, drop + tilt @ np.sign(p - mid)) for p in top]]
    n = len(ring)

    def pic(p):
        s, t = (np.array(p[:2]) - lo) / (hi - lo)
        return b.uv(region, 1 - s if turn[0] else s, 1 - t if turn[1] else t)
    faces = [[n * i + k, n * i + (k + 1) % n, n * (i + 1) + (k + 1) % n, n * (i + 1) + k] for i in range(2) for k in range(n)]
    verts = [p for r in rings for p in r]
    coords = [[b.uv("dark", 0, 0), b.uv("dark", 1, 0), b.uv("dark", 1, 1), b.uv("dark", 0, 1)] if f[0] < n else [pic(verts[i]) for i in f] for f in faces]
    faces += [list(range(n)), [2 * n + k for k in range(n)]]
    coords += [[b.uv("dark", k % 2, k // 2) for k in range(n)], [pic(p) for p in rings[2]]]
    b._part(verts, faces, coords)
