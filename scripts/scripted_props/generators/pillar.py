"""A 4 m pillar of stacked blocks: two footing stones, four worn drums knocked slightly out of line, and a capital of
three stepped slabs, the Keepers' three lines in stone."""
import numpy as np


def build(b, variant):
    rng = b.rng
    drums = np.linspace(0.62, 3.30, 5)
    drums[1:-1] += rng.uniform(-0.10, 0.10, 3)
    blocks = [(0.0, 0.36, 0.70, 0.02), (0.36, 0.62, 0.58, 0.03)]
    blocks += [(drums[i], drums[i + 1], 0.455 - 0.008 * i, 0.05) for i in range(4)]
    blocks += [(3.30, 3.50, 0.52, 0.03), (3.50, 3.72, 0.62, 0.03), (3.72, 4.0, 0.74, 0.03)]
    b.beam((0, 0, 0.05), (0, 0, 3.95), 0.5, 0.5, (0, -1, 0), "dark", wobble=0, wear=0.02, ends=("dark", "dark"), jag=0)
    ruin = 1.0 if variant == "worn" else 0.0
    chipped = set(rng.permutation(4)[:1 + int(2 * ruin)] + 2)
    for k, (z0, z1, half, chamfer) in enumerate(blocks):
        shaft = 2 <= k <= 5
        slip = rng.uniform(-0.018, 0.018, 2) * shaft * (1 + ruin)
        turn = rng.uniform(-0.05, 0.05) * shaft * (1 + ruin)
        block(b, z0 + (0.006 if k else 0), z1 - (0.006 if k < 8 else 0), half, chamfer + 0.02, slip, turn, k in chipped or (k in (0, 8) and rng.random() < 0.7))


def block(b, z0, z1, half, cut, slip, turn, chipped):
    rng = b.rng
    cuts = np.full(4, cut) * rng.uniform(0.7, 1.5, 4)
    if chipped:
        cuts[rng.integers(4)] = half * rng.uniform(0.35, 0.5)
    base = []
    for k, (sx, sy) in enumerate(((1, -1), (1, 1), (-1, 1), (-1, -1))):
        c = cuts[k]
        pair = [(sx * (half - c), sy * half), (sx * half, sy * (half - c))]
        base += pair if k % 2 == 0 else pair[::-1]
    base = np.array(base) + rng.uniform(-0.008, 0.008, (8, 2))
    c, s = np.cos(turn), np.sin(turn)
    base = base @ np.array([[c, s], [-s, c]]) + slip
    worn = min(0.035, (z1 - z0) * 0.16)
    rings = []
    for z, k in ((z0, 1 - worn / half), (z0 + worn, 1.0), (z1 - worn, 1.0), (z1, 1 - worn / half)):
        rings.append([(x * k, y * k, z) for x, y in base])
    # Each broad side wears its own stone; the narrow chamfers take a strip from the edge of the next one
    faces, coords, verts = [], [], [p for r in rings for p in r]
    names = [b.pick("stone", 8) for _ in range(4)]
    up = [0.0, worn / (z1 - z0), 1 - worn / (z1 - z0), 1.0]
    squash = min(1.0, (z1 - z0) / 0.55)  # shallow blocks show part of a stone, not a squeezed one
    for i in range(3):
        for k in range(8):
            q = (k + 1) % 8
            name = names[(k // 2 + k % 2) % 4]
            a = np.linalg.norm(base[q] - base[k]) / (2 * half)
            s0, s1 = (0.0, min(1.0, a * 0.95)) if k % 2 == 0 else ((1 - a) / 2, (1 + a) / 2)
            faces.append([i * 8 + k, i * 8 + q, (i + 1) * 8 + q, (i + 1) * 8 + k])
            coords.append([b.uv(name, s0, 1 - up[i] * squash), b.uv(name, s1, 1 - up[i] * squash),
                           b.uv(name, s1, 1 - up[i + 1] * squash), b.uv(name, s0, 1 - up[i + 1] * squash)])
    faces += [list(range(8)), [24 + k for k in range(8)]]
    coords += [[b.uv("flag0", 0.5 + x / 2 / half, 0.5 + y / 2 / half) for x, y in base]] * 2
    b._part(verts, faces, coords)
