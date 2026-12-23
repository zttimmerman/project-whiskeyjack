"""Shared geometry helper for the scripted prop generators (generators/). Runs inside Blender.

Everything is built from closed lofts (rings of points joined in order and capped), so no generator can leave a
hole, and every side of a loft names the atlas strip it wears. Irregularity comes from the seeded generator.
Blender axes: Z up, front towards -Y.
"""
import math

import numpy as np

from atlas import ATLASES, SIZE

INSET = 0.6  # px kept clear of each region's border, so filtering doesn't pull in the neighbour


def fold(t):
    """0 to 1 and back: walks a strip forwards then backwards, so a long piece repeats it without a seam."""
    t = t % 2
    return 2 - t if t > 1 else t


class Builder:
    def __init__(self, seed, atlas):
        self.rng = np.random.default_rng(seed)
        self.regions = ATLASES[atlas]
        self.verts, self.faces, self.uvs = [], [], []

    def uv(self, region, a, b):
        """Atlas UV (Blender's origin is bottom left) of a point at fractions a (across x) and b (down y) of a region."""
        x, y, w, h = self.regions[region][:4]
        a, b = min(max(a, 0.0), 1.0), min(max(b, 0.0), 1.0)
        return ((x + INSET + a * (w - 2 * INSET)) / SIZE, 1 - (y + INSET + b * (h - 2 * INSET)) / SIZE)

    def jit(self, s, n=3):
        """Bounded noise: a uniform draw in [-s, s] per axis."""
        return self.rng.uniform(-s, s, n)

    def pick(self, prefix, n):
        return f"{prefix}{self.rng.integers(n)}"

    def _part(self, verts, faces, uvs):
        """Adds one closed part, its faces turned to agree with each other and then all outward."""
        v = np.array(verts, float)
        owners = {}
        for n, f in enumerate(faces):
            for i in range(len(f)):
                owners.setdefault(frozenset((f[i - 1], f[i])), []).append((n, f[i - 1]))
        turned, queue = {0: False}, [0]
        while queue:
            n = queue.pop()
            for i in range(len(faces[n])):
                for m, start in owners[frozenset((faces[n][i - 1], faces[n][i]))]:
                    if m not in turned:
                        turned[m] = turned[n] ^ (start == faces[n][i - 1])
                        queue.append(m)
        faces = [f[::-1] if turned[n] else f for n, f in enumerate(faces)]
        uvs = [u[::-1] if turned[n] else u for n, u in enumerate(uvs)]
        volume = 0.0
        for f in faces:
            for i in range(1, len(f) - 1):
                volume += np.dot(v[f[0]], np.cross(v[f[i]], v[f[i + 1]]))
        if volume < 0:
            faces, uvs = [f[::-1] for f in faces], [u[::-1] for u in uvs]
        base = len(self.verts)
        self.verts += [tuple(p) for p in v]
        self.faces += [[base + i for i in f] for f in faces]
        self.uvs += uvs

    def loft(self, rings, sides, caps=("dark", "dark"), along=(0.0, 1.0), closed=False, step=None, drape=None, scatter=None):
        """rings: same-length lists of points. sides: one strip per ring side, (region, a, b): the side covers the
        region's height from fraction a to b, while the loft's length covers its width over `along`. A single
        region name spreads the whole ring over its height. closed joins the last ring to the first (a hoop). step: each ring
        advances this fraction of the strip, folding back at its ends. drape: map every face from above onto a region.
        scatter: give each face its own patch of a region, so a small lump isn't wrapped in one squeezed picture."""
        rings = [np.array(r, float) for r in rings]
        n, m = len(rings[0]), len(rings)
        if isinstance(sides, str):
            lengths = [np.linalg.norm(rings[0][(k + 1) % n] - rings[0][k]) + 1e-9 for k in range(n)]
            cut = np.concatenate([[0], np.cumsum(lengths)]) / sum(lengths)
            sides = [(sides, cut[k], cut[k + 1]) for k in range(n)]
        spans = m if closed else m - 1
        run = [0.0]
        for i in range(spans):
            run.append(run[-1] + np.linalg.norm(rings[(i + 1) % m].mean(0) - rings[i].mean(0)) + 1e-9)
        at = [along[0] + (along[1] - along[0]) * r / run[-1] for r in run]
        verts = [p for r in rings for p in r]
        faces, uvs = [], []
        ends = [(fold(i * step), fold((i + 1) * step) if (i + 1) * step % 1 else round((i + 1) * step) % 2) for i in range(spans)] if step else [
            (at[i], at[i + 1]) for i in range(spans)]
        for i in range(spans):
            j = (i + 1) % m
            for k in range(n):
                q = (k + 1) % n
                region, a, b = sides[k]
                faces.append([i * n + k, i * n + q, j * n + q, j * n + k])
                s, e = ends[i]
                uvs.append([self.uv(region, s, a), self.uv(region, s, b), self.uv(region, e, b), self.uv(region, e, a)])
        if not closed:
            for ring, region, base in ((rings[0], caps[0], 0), (rings[-1], caps[1], (m - 1) * n)):
                faces.append([base + k for k in range(n)])
                uvs.append(self._planar(ring, region))
        if drape:
            v = np.array(verts)[:, :2]
            v = (v - v.min(0)) / np.ptp(v, 0)
            uvs = [[self.uv(drape, *v[i]) for i in f] for f in faces]
        if scatter:
            uvs = []
            for f in faces:
                s, t = self.rng.uniform(0, 0.6), self.rng.uniform(0, 0.5)
                uvs.append([self.uv(scatter, s + 0.4 * a, t + 0.5 * c) for a, c in ([(0, 0), (1, 0), (1, 1), (0, 1)] if len(f) == 4 else [
                    (0.5 + 0.5 * math.cos(2 * math.pi * k / len(f)), 0.5 + 0.5 * math.sin(2 * math.pi * k / len(f))) for k in range(len(f))])])
        self._part(verts, faces, uvs)

    def _planar(self, points, region):
        """A flat face spread over a region, its longer side along the region's longer side."""
        p = np.array(points)
        c = p - p.mean(0)
        _, _, axes = np.linalg.svd(c)
        s = c @ axes[:2].T
        s = (s - s.min(0)) / np.maximum(np.ptp(s, 0), 1e-9)
        w, h = self.regions[region][2:4]
        return [self.uv(region, a, b) if w >= h else self.uv(region, b, a) for a, b in s]

    # ── Shapes ──
    def beam(self, a, b, width, thick, face, region, wobble=0.004, segs=1, wear=0.18, ends=("end0", "end1"), jag=0.02, taper=1.0, square=False):
        """A board or bar from a to b. `face` is the direction its broad front looks. The front's two long corners are
        worn off, the ends are cut out of square, and each section drifts, so no two boards match. square: a post, whose
        four sides each wear the strip at full width."""
        a, b, face = np.array(a, float), np.array(b, float), np.array(face, float)
        d = (b - a) / np.linalg.norm(b - a)
        f = face - d * (face @ d)
        f /= np.linalg.norm(f)
        s = np.cross(d, f)
        w, t = width / 2, thick / 2
        c = min(width, thick) * wear
        shape = [(-w, -t), (w, -t), (w, t - c), (w - c, t), (-w + c, t), (-w, t - c)]
        rings = []
        for i in range(segs + 1):
            u = i / segs
            k = 1 + (taper - 1) * u
            centre = a + (b - a) * u + f * self.rng.uniform(-wobble, wobble) + s * self.rng.uniform(-wobble, wobble)
            slip = self.jit(jag, 2) if i in (0, segs) else (0, 0)
            rings.append([centre + s * (x * k + self.rng.uniform(-wobble, wobble)) + f * (y * k)
                          + d * (slip[0] * x / w + slip[1] * 0.5) for x, y in shape])
        front = 0.0, 1.0
        sides = [(region, 0.96, 0.04), (region, 0.80, 0.98), (region, 0.86, 1.0), (region, front[1], front[0]),
                 (region, 0.14, 0.0), (region, 0.02, 0.20)]
        if square:
            sides = [(region, 0, 1), (region, 0, 0.82), (region, 0.82, 1), (region, 0.86, 0.14), (region, 0, 0.18), (region, 0.18, 1)]
        start = self.rng.uniform(0, 0.02)
        self.loft(rings, sides, ends, (start, 1 - start))

    def tube(self, path, radii, sides, region, caps=("iron", "iron"), closed=False, along=(0, 1), rough=0.0, up=(0, 0, 1), flat=1.0, step=None, density=None):
        """A bar swept along a path. flat < 1 squashes it against `up`. density (px per m) lays the texture at one
        scale both ways, folding it back at the strip's ends; otherwise it stretches once over the whole bar."""
        path = [np.array(p, float) for p in path]
        rings, m = [], len(path)
        for i, p in enumerate(path):
            before = path[i - 1] if i > 0 or closed else p
            after = path[(i + 1) % m] if i < m - 1 or closed else p
            d = (after - before) / np.linalg.norm(after - before)
            u = np.array(up, float) - d * (np.array(up, float) @ d)
            u /= np.linalg.norm(u)
            s = np.cross(d, u)
            r = radii[i] if np.ndim(radii) else radii
            rings.append([p + (s * math.cos(q) + u * math.sin(q) * flat) * r * (1 + self.rng.uniform(-rough, rough))
                          for q in (2 * math.pi * (k + 0.5) / sides for k in range(sides))])
        strips = region
        if density:
            w, h = self.regions[region][2:4]
            length = sum(np.linalg.norm(q - p) for p, q in zip(path, path[1:])) / (m - 1)
            step = 1 / max(1, round(w / (length * density)))
            f = min(1.0, 2 * math.sin(math.pi / sides) * float(np.mean(radii)) * density / h)
            strips = [(region, fold(k * f), fold((k + 1) * f)) for k in range(sides)]
        self.loft(rings, strips, caps, along, closed, step)

    def lathe(self, profile, sides, region, dent=0.0, centre=(0, 0), along=(0, 1), caps=("iron", "iron"), wrap=None, drape=None):
        """(radius, z) rings around a vertical axis, dented the same way all the way up so walls stay parallel.
        wrap: the fraction of the region's height each side covers, folding back, instead of one stretch all round."""
        push = 1 + self.rng.uniform(-dent, dent, sides)
        rings = [[(centre[0] + r * push[k] * math.cos(2 * math.pi * k / sides), centre[1] + r * push[k] * math.sin(2 * math.pi * k / sides), z)
                  for k in range(sides)] for r, z in profile]
        strips = [(region, fold(k * wrap), fold((k + 1) * wrap)) for k in range(sides)] if wrap else region
        self.loft(rings, strips, caps, along, drape=drape)

    def lump(self, centre, size, region, sides=5):
        """A rough stone or coal: two uneven rings and two caps."""
        c, size = np.array(centre, float), np.array(size, float) / 2
        turn = self.rng.uniform(0, 2 * math.pi)
        rings = [[c + size * [k * math.cos(turn + 2 * math.pi * i / sides), k * math.sin(turn + 2 * math.pi * i / sides), z]
                  * self.rng.uniform(0.78, 1.12, 3) for i in range(sides)] for k, z in ((0.75, -0.9), (1.0, 0.1), (0.5, 0.9))]
        self.loft(rings, region, (region, region), scatter=region)

    def deform(self, fn):
        self.verts = [tuple(fn(np.array(p))) for p in self.verts]

    def ground(self):
        low = min(p[2] for p in self.verts)
        self.verts = [(x, y, z - low) for x, y, z in self.verts]
