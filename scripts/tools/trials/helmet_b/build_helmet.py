"""Helmet trial B: rebuilds assets/trials/helmet_b/helmet.glb from nothing.

    scripts/tools/godot_timeout.sh BLENDER_TIMEOUT 300 helmet /Applications/Blender.app/Contents/MacOS/Blender \\
        --background --factory-startup --python scripts/tools/trials/helmet_b/build_helmet.py -- [--out <helmet.glb>]

An iron sallet with a great-helm face for the Line officer, shaped live through the Blender MCP and written down here.
Units are metres, the origin is the Head bone's bind position in line_soldier.glb, and -Y is forward. Every plate is a
closed solid; the 256 px albedo is painted from each texel's 3D position, normal and baked occlusion. No downloads.
"""
import math

import bpy
import numpy as np
V, F, UV, TAG = [], [], [], []

def reset():
    for l in (V, F, UV, TAG):
        l.clear()

def lerp_table(t, a):
    a = abs(a)
    for (a0, v0), (a1, v1) in zip(t, t[1:]):
        if a0 <= a <= a1:
            k = (a - a0) / (a1 - a0)
            return v0 + (v1 - v0) * k
    return t[-1][1] if a > t[-1][0] else t[0][1]

def add(points, faces, uvs, tag, flip=False):
    b = len(V)
    if flip:
        faces = [tuple(reversed(f)) for f in faces]; uvs = [list(reversed(u)) for u in uvs]
    V.extend(points)
    for f, u in zip(faces, uvs):
        F.append([b + i for i in f]); UV.append(u); TAG.append(tag)

def grid_solid(outer, inner, tag, closed, uvf, apex=None):
    """outer/inner: rows (bottom to top) of points going round the head (+angle = +x).
    Inner may have fewer rows; both are tied at the bottom and top edges into one watertight plate."""
    n = len(outer[0]); m = n if closed else n - 1
    pts, idx, faces, uvs = [], {}, [], []
    for s, rows in (('o', outer), ('i', inner)):
        for r, row in enumerate(rows):
            for c, p in enumerate(row):
                idx[s, r, c] = len(pts); pts.append(p)
    R, I = len(outer) - 1, len(inner) - 1
    O = lambda r, c: idx['o', r, c % n]
    N = lambda r, c: idx['i', r, c % n]
    dark = lambda k: [('dark', 0, 0)] * k
    edge = lambda k: [('edge', 0, 0)] * k
    for r in range(R):
        for c in range(m):
            faces.append((O(r, c), O(r, c + 1), O(r + 1, c + 1), O(r + 1, c)))
            uvs.append([uvf(r, c), uvf(r, c + 1), uvf(r + 1, c + 1), uvf(r + 1, c)])
    for r in range(I):
        for c in range(m):
            faces.append((N(r, c + 1), N(r, c), N(r + 1, c), N(r + 1, c + 1))); uvs.append(dark(4))
    for c in range(m):
        faces.append((O(0, c + 1), O(0, c), N(0, c), N(0, c + 1))); uvs.append(edge(4))
        if apex is None:
            faces.append((O(R, c), O(R, c + 1), N(I, c + 1), N(I, c))); uvs.append(edge(4))
    if apex is not None:
        a = len(pts); pts.append(apex[0]); b = len(pts); pts.append(apex[1])
        for c in range(m):
            faces.append((O(R, c), O(R, c + 1), a)); uvs.append([uvf(R, c), uvf(R, c + 1), uvf(R + 1, c + .5)])
            faces.append((N(I, c + 1), N(I, c), b)); uvs.append(dark(3))
    if not closed:
        for c, flip in ((0, False), (n - 1, True)):
            loop = [O(r, c) for r in range(R + 1)] + [N(r, c) for r in range(I, -1, -1)]
            faces.append(tuple(reversed(loop)) if flip else tuple(loop)); uvs.append(edge(len(loop)))
    add(pts, faces, uvs, tag, flip=True)

# --- the skull bowl: angle 0 = back, 180 = front; +angle = +x
HALF = [0, 22, 45, 68, 90, 110, 128, 144, 158, 170, 175, 180]
COLS = HALF + [-a for a in HALF[-2:0:-1]]
RIM = [(0,.112),(22,.112),(45,.110),(68,.106),(90,.101),(110,.098),(128,.100),(144,.1105),(158,.1115),(170,.104),(175,.074),(180,.066)]
SIDE, BACK, FRONT, Z0, ZTOP = .114, .130, .122, .130, .275

def section(a, side, back, front, keel=0.0, cy=-.018):
    r = math.radians(a)
    s, c = math.sin(r), math.cos(r)
    y = c * (back if c > 0 else front)
    if c < 0:
        y -= keel * max(0, -c) ** 14
    return side * s, cy + y

def bowl(a, phi, grow=0.0):
    k = math.cos(math.radians(phi)) ** .68
    h = math.sin(math.radians(phi))
    x, y = section(a, (SIDE + grow) * k, (BACK + grow) * k, (FRONT + grow) * k, .010 * k, -.018 + .012 * h)
    return x, y, Z0 + (ZTOP + grow - Z0) * h

def bowl_low(a, z, grow=0.0):
    # below the equator: nearly straight, flaring a touch towards the rim at the back
    t = max(0, (Z0 - z)) / .03
    f = .004 * t if abs(a) < 100 else .001 * t
    x, y = section(a, SIDE + grow + f, BACK + grow + f, FRONT + grow + f, .010)
    return x, y, z

def build_bowl():
    band = .0035
    rim = [lerp_table(RIM, a) for a in COLS]
    top = [max(r + .016, .124) if abs(a) < 172 else .126 for r, a in zip(rim, COLS)]
    outer = [[bowl_low(a, z, band) for a, z in zip(COLS, rim)],
             [bowl_low(a, z, band) for a, z in zip(COLS, top)],
             [bowl_low(a, z + .003, 0) for a, z in zip(COLS, top)]]
    outer += [[bowl(a, p) for a in COLS] for p in (20, 38, 55, 72)]
    inner = [[bowl_low(a, z, -.004) for a, z in zip(COLS, rim)]] + [[bowl(a, p, -.005) for a in COLS] for p in (12, 50)]
    n = len(HALF) - 1
    vs = [0, .1, .13, .3, .5, .7, .87, 1]
    uvf = lambda r, c: ('bowl', (c if c <= n else 2 * n - c) / n, vs[r])
    grid_solid(outer, inner, 'bowl', True, uvf, (bowl(0, 90)[:1] + (-.006, ZTOP), (0, -.006, ZTOP - .005)))

FCOLS = [-104, -116, -130, -145, -158, -170, 180, 170, 158, 145, 130, 116, 104]
def build_face():
    TOP = [(104,.106),(116,.106),(130,.104),(145,.090),(158,.085),(170,.086),(180,.090)]
    def ring(z, side, front, keel, g=0): return [section(a, side + g, .12, front + g, keel) + (z,) for a in FCOLS]
    def rows(g):
        top = [section(a, .106 + g, .12, .117 + g, .010) + (lerp_table(TOP, a),) for a in FCOLS]
        mid = ring(.045, .107, .126, .014, g)
        low = ring(.030, .102, .122, .013, g)
        bot = [section(a, .094 + g, .12, .106 + g, .010) + (lerp_table([(104, .026), (130, .010), (158, -.012), (180, -.028)], a),) for a in FCOLS]
        return [bot, low, mid, top]
    o, i = rows(0), rows(-.0035)
    vs = [0, .3, .62, 1]
    uvf = lambda r, c: ('face', abs(c - 6) / 6, vs[r])
    # columns run from -x round the front to +x, i.e. the angle keeps decreasing: flip to keep normals out
    o = [list(reversed(r)) for r in o]; i = [list(reversed(r)) for r in i]
    grid_solid(o, i, 'face', False, uvf)

# --- neck lames: each emerges from under the plate above and flares out
def build_lame(tag, ztop, zbot, rtop, rbot, span, dip):
    cols = [-span + 2 * span * i / 10 for i in range(11)]
    def row(z, r, g, d):
        out = []
        for a in cols:
            e = abs(a) / span
            x, y = section(a, r[0] + g, r[1] + g, r[0] + g)
            out.append((x, y, z + d * (e ** 2) - (.006 if abs(a) < 1 and d else 0)))
        return out
    mid = [(p + q) / 2 - .004 for p, q in zip(rtop, rbot)]
    o = [row(zbot, rbot, 0, dip), row((zbot * .55 + ztop * .45), mid, 0, dip * .6), row(ztop, rtop, 0, 0)]
    i = [row(zbot + .001, rbot, -.0035, dip), row(ztop, rtop, -.0035, 0)]
    grid_solid(o, i, tag, False, lambda r, c: (tag, abs(c - 5) / 5, (0, .5, 1)[r]))

def build_neck():
    build_lame('lame', .124, .083, (.110, .121), (.119, .138), 100, .004)
    build_lame('lame2', .098, .056, (.106, .124), (.108, .127), 97, .004)
    build_lame('lame3', .070, .032, (.099, .115), (.100, .119), 94, .004)

# --- cheek plates: hinged over the joint between bowl, face plate and lames
def build_cheek(side):
    A = [88, 100, 113, 127, 139]
    TOP = [.106, .107, .107, .101, .070]
    BOT = [.056, .040, .026, .010, .044]
    def pt(a, z, g):
        sd = lerp_table([(0, .1065), (.045, .1130), (.106, .1115)], max(z, 0)); fr = lerp_table([(0, .1265), (.045, .1320), (.106, .1230)], max(z, 0))
        x, y = section(a, sd + g, .125, fr + g, .013)
        return side * x, y, z
    rows = [0, .5, 1]
    o = [[pt(a, b + (t - b) * r, .0015 if r == .5 else 0) for a, t, b in zip(A, TOP, BOT)] for r in rows]
    i = [[pt(a, b + (t - b) * r, -.004) for a, t, b in zip(A, TOP, BOT)] for r in (0, 1)]
    if side < 0:
        o = [list(reversed(r)) for r in o]; i = [list(reversed(r)) for r in i]
    f = (lambda c: c) if side > 0 else (lambda c: 4 - c)
    grid_solid(o, i, 'cheek', False, lambda r, c: ('cheek', f(c) / 4, rows[r]))

# --- comb: a blade over the crown, tallest behind the crown
def build_comb():
    st = [(180, 4, .004, .007), (180, 20, .010, .008), (180, 38, .013, .009), (180, 58, .017, .010), (180, 78, .023, .011),
          (0, 80, .030, .012), (0, 66, .035, .012), (0, 61, .024, .012), (0, 57, .0375, .012), (0, 46, .041, .0115), (0, 33, .044, .010), (0, 21, .024, .009), (0, 5, .006, .007)]
    pts, faces, uvs = [], [], []
    for a, p, h, w in st:
        x, y, z = bowl(a, p, -.003); r = math.radians(p); d = -1 if a == 180 else 1
        ny, nz = d * math.cos(r), math.sin(r)
        H = h + .003
        pts += [(-w, y, z), (-w * .45, y + ny * H, z + nz * H), (w * .45, y + ny * H, z + nz * H), (w, y, z)]
    n = len(st)
    for i in range(n - 1):
        a, b = 4 * i, 4 * i + 4; u0, u1 = i / (n - 1), (i + 1) / (n - 1)
        faces += [(a, a + 1, b + 1, b), (a + 1, a + 2, b + 2, b + 1), (a + 2, a + 3, b + 3, b + 2), (a + 3, a, b, b + 3)]
        uvs += [[('comb', u0, 0), ('comb', u0, .85), ('comb', u1, .85), ('comb', u1, 0)],
                [('comb', u0, .85), ('comb', u0, 1), ('comb', u1, 1), ('comb', u1, .85)],
                [('comb', u0, .85), ('comb', u0, 0), ('comb', u1, 0), ('comb', u1, .85)], [('dark', 0, 0)] * 4]
    e = 4 * (n - 1)
    faces += [(3, 2, 1, 0), (e, e + 1, e + 2, e + 3)]; uvs += [[('edge', 0, 0)] * 4] * 2
    add(pts, faces, uvs, 'comb')

# --- the motif: a jay's wing swept back from each temple, three layered feathers and a boss
def bowl_z(a, z, grow):
    if z <= Z0: return bowl_low(a, z, grow)
    return bowl(a, math.degrees(math.asin(min(1, (z - Z0) / (ZTOP + grow - Z0)))), grow)

FEATHERS = [ # start angle/z, end angle/z, half width, base offset, tip lift
    ((118, .153), (30, .214), .0175, .0045, .016),
    ((118, .145), (38, .187), .0170, .0065, .013),
    ((117, .138), (50, .158), .0145, .0085, .010)]
def build_wing(side):
    for k, ((a0, z0), (a1, z1), w, off, lift) in enumerate(FEATHERS):
        T = [0, .35, .74, 1]; W = [.5, .95, 1, 0]
        pts, faces, uvs = [], [], []
        for t, q in zip(T, W):
            a = a0 + (a1 - a0) * t; z = z0 + (z1 - z0) * t ** 1.25; g = off + lift * t ** 2.5
            for dz, dg in ((q * w, 0), (q * w * .1, .0045 * (q > 0)), (-q * w, -.001)):
                x, y, zz = bowl_z(a, z + dz, g + dg); pts.append((side * x, y, zz))
                if q == 0: break
        tip = 9
        for i in range(2):
            a, b = 3 * i, 3 * i + 3
            for j, (v0, v1) in enumerate(((1, .5), (.5, 0))):
                faces.append((a + j, a + j + 1, b + j + 1, b + j)); uvs.append([('feather', T[i], v0), ('feather', T[i], v1), ('feather', T[i + 1], v1), ('feather', T[i + 1], v0)])
            faces.append((a + 2, a, b, b + 2)); uvs.append([('feather', .5, .72)] * 4)  # plain worn brass behind
        for j, (v0, v1) in enumerate(((1, .5), (.5, 0))):
            faces.append((6 + j, 7 + j, tip)); uvs.append([('feather', T[2], v0), ('feather', T[2], v1), ('feather', 1, .5)])
        faces.append((8, 6, tip)); uvs.append([('feather', .5, .72)] * 3)
        faces.append((2, 1, 0)); uvs.append([('edge', 0, 0)] * 3)
        add(pts, faces, uvs, 'feather', flip=side < 0)

def stud(p, n, r, h, sides, tag, flat):
    import mathutils
    n = mathutils.Vector(n).normalized(); p = mathutils.Vector(p)
    t = n.cross((0, 0, 1)).normalized(); b = n.cross(t)
    ring = lambda rr, hh: [tuple(p + n * hh + (t * math.cos(2 * math.pi * (i + .5) / sides) + b * math.sin(2 * math.pi * (i + .5) / sides)) * rr) for i in range(sides)]
    pts = ring(r, -.003); S = sides; faces, uvs = [], []
    if flat:
        pts += ring(r * .72, h); pts.append(tuple(p + n * (h * 1.25)))
        for i in range(S):
            j = (i + 1) % S
            faces += [(i, j, S + j, S + i), (S + i, S + j, 2 * S)]
            c = lambda q, rr: (tag, .5 + rr * math.cos(2 * math.pi * (q + .5) / S), .5 + rr * math.sin(2 * math.pi * (q + .5) / S))
            uvs += [[c(i, .5), c(i + 1, .5), c(i + 1, .36), c(i, .36)], [c(i, .36), c(i + 1, .36), (tag, .5, .5)]]
    else:
        pts.append(tuple(p + n * h))
        for i in range(S):
            faces.append((i, (i + 1) % S, S)); uvs.append([(tag, 0, 0), (tag, 1, 0), (tag, .5, 1)])
    faces.append(tuple(range(S - 1, -1, -1))); uvs.append([('dark', 0, 0)] * S)
    add(pts, faces, uvs, tag)

def outward(a):
    return section(a, 1, 1, 1, 0, 0) + (0,)

def build_studs():
    for s in (1, -1):
        for a, z in ((102, .088), (107, .056)):
            x, y = section(a, .1125, .125, .128, .013)
            stud((s * x, y, z), (s * outward(a)[0], outward(a)[1], 0), .0054, .0040, 4, 'rivet', False)
        x, y, z = bowl_z(118, .141, .006); stud((s * x, y, z), (s * outward(118)[0], outward(118)[1], 0), .0165, .010, 6, 'boss', True)
        for a in (152, 134, 96, 74, 52, 30, 9):
            x, y, z = bowl_low(a, lerp_table(RIM, a) + .0085, .003)
            stud((s * x, y, z), (s * outward(a)[0], outward(a)[1], 0), .0054, .0040, 4, 'rivet', False)

def damage():
    import mathutils
    def dent(c, r, d):
        c = mathutils.Vector(c)
        for i, p in enumerate(V):
            v = mathutils.Vector(p); k = max(0, 1 - (v - c).length / r)
            if k: V[i] = tuple(v - mathutils.Vector((v.x, v.y, (v.z - .13) * .7)).normalized() * d * k * k * (3 - 2 * k))
    dent(bowl(150, 36), .055, .009)     # a blow over his right... +x brow
    dent(bowl(-60, 24), .055, .008)     # and one behind the other ear

def triangulate():
    """Fan every face here, so the mesh, the texture bake and the export share the same triangles."""
    f, u, t = [], [], []
    for face, uv, tag in zip(F, UV, TAG):
        for k in range(1, len(face) - 1):
            f.append([face[0], face[k], face[k + 1]]); u.append([uv[0], uv[k], uv[k + 1]]); t.append(tag)
    F[:], UV[:], TAG[:] = f, u, t

def build_all():
    reset()
    build_bowl(); build_face(); build_neck()
    for s in (1, -1): build_cheek(s); build_wing(s)
    build_comb(); build_studs(); damage(); triangulate()

def commit(name="HT_Helmet", scene=None):
    """The part lists as one mesh object, replacing the last one of that name (for live work)."""
    import bmesh
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F)
    assert not me.validate(), "invalid geometry"
    o = bpy.data.objects.get(name)
    if o is None:
        o = bpy.data.objects.new(name, me); (scene or bpy.data.scenes["HelmetTrial"]).collection.objects.link(o)
    else:
        old = o.data; o.data = me; bpy.data.meshes.remove(old)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(33))
    b = bmesh.new(); b.from_mesh(me)
    bad = sum(1 for e in b.edges if not e.is_manifold); b.free()
    vol = {}
    for f, t in zip(F, TAG):
        a, q, c = (V[i] for i in f)
        vol[t] = vol.get(t, 0) + sum(a[i] * (q[i - 2] * c[i - 1] - q[i - 1] * c[i - 2]) for i in range(3)) / 6
    assert len(F) <= 1500 and not bad and min(vol.values()) > 0, (len(F), bad, vol)  # budget, holes, inverted parts
    print("%s: %d triangles, 0 open edges, every part faces out" % (name, len(F)))
    return o

SIZE = 256
PAD = 2
# island name: x, y, w, h in texels; (u, v) of a face corner fills the rectangle
ISLANDS = {'bowl': (0, 0, 176, 112), 'face': (0, 114, 112, 74), 'cheek': (114, 114, 62, 74),
           'lame': (0, 190, 112, 20), 'lame2': (0, 212, 112, 20), 'lame3': (0, 234, 112, 20),
           'comb': (114, 190, 142, 34), 'feather': (114, 226, 104, 28),
           'boss': (178, 0, 40, 40), 'rivet': (178, 42, 16, 16), 'edge': (178, 60, 16, 16), 'dark': (178, 78, 16, 16)}

def texel(t):
    n, u, v = t; x, y, w, h = ISLANDS[n]
    if n in ('edge', 'dark'): u = v = .5
    return x + PAD + u * (w - 2 * PAD), y + PAD + v * (h - 2 * PAD)

def noise(p, seed, octaves=4, scale=1.0):
    """Value noise on 3D points, so wear runs unbroken over island borders and the mirrored sides."""
    out = np.zeros(len(p)); amp = 1; tot = 0
    for o in range(octaves):
        q = p * scale * 2 ** o + 100 + 17 * o; i = np.floor(q).astype(np.int64); f = q - i; f = f * f * (3 - 2 * f)
        def h(dx, dy, dz):
            n = (i[:, 0] + dx) * 374761393 + (i[:, 1] + dy) * 668265263 + (i[:, 2] + dz) * 2147483647 + (seed + o) * 1274126177
            n = (n ^ (n >> 13)) * 1103515245 & 0xffffffff; n = (n ^ (n >> 16)) * 12345 & 0xffffffff
            return (n & 0xffff) / 65535
        a = [h(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)]
        for ax in (2, 1, 0):
            t = f[:, ax]; a = [a[k] * (1 - t) + a[k + 1] * t for k in range(0, len(a), 2)]
        out += amp * a[0]; tot += amp; amp *= .55
    return out / tot

def raster():
    """Position, normal and island of each texel, from the +x half where sides share texels."""
    pos = np.zeros((SIZE, SIZE, 3)); nrm = np.zeros((SIZE, SIZE, 3)); own = np.full((SIZE, SIZE), '', dtype=object)
    loc = np.zeros((SIZE, SIZE, 2))
    order = sorted(range(len(F)), key=lambda i: sum(V[k][0] for k in F[i]) / len(F[i]))
    for fi in order:
        f, uv, tag = F[fi], UV[fi], uv_tag(fi)
        if tag in ('edge', 'dark'): continue
        P = np.array([V[k] for k in f]); T = np.array([texel(t) for t in uv]); L = np.array([t[1:] for t in uv])
        for k in range(1, len(f) - 1):
            a, b, c = 0, k, k + 1; n = np.cross(P[b] - P[a], P[c] - P[a]); ln = np.linalg.norm(n)
            M = np.array([T[b] - T[a], T[c] - T[a]]).T; det = np.linalg.det(M)
            if ln < 1e-12 or abs(det) < 1e-9: continue
            lo = np.maximum(np.floor(T[[a, b, c]].min(0) - 1), 0).astype(int); hi = np.minimum(np.ceil(T[[a, b, c]].max(0) + 1), SIZE).astype(int)
            X, Y = np.meshgrid(np.arange(lo[0], hi[0]) + .5, np.arange(lo[1], hi[1]) + .5)
            w = np.linalg.solve(M, np.stack([X.ravel() - T[a][0], Y.ravel() - T[a][1]])); s, t = w
            ok = (s > -.02) & (t > -.02) & (s + t < 1.02); s, t = s[ok, None], t[ok, None]
            xi, yi = X.ravel()[ok].astype(int), Y.ravel()[ok].astype(int)
            pos[yi, xi] = P[a] + s * (P[b] - P[a]) + t * (P[c] - P[a]); nrm[yi, xi] = n / ln; own[yi, xi] = tag
            loc[yi, xi] = L[a] + s * (L[b] - L[a]) + t * (L[c] - L[a])
    return pos, nrm, own, loc

def uv_tag(fi):
    return UV[fi][0][0]

def occlusion(P, N, rays=40, reach=.05):
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    bvh = BVHTree.FromPolygons([Vector(v) for v in V], F)
    out = np.zeros(len(P)); ga = math.pi * (3 - 5 ** .5)
    dirs = [Vector((math.cos(i * ga) * math.sqrt(1 - z * z), math.sin(i * ga) * math.sqrt(1 - z * z), z)) for i in range(rays * 2) for z in [1 - (i + .5) / rays]]
    for k, (p, n) in enumerate(zip(P, N)):
        n = Vector(n); o = Vector(p) + n * .0012; hit = tot = 0
        for d in dirs:
            c = d.dot(n)
            if c > .05:
                tot += c; h = bvh.ray_cast(o, d, reach)
                if h[0] is not None: hit += c * (1 - h[3] / reach) ** .5
        out[k] = 1 - hit / tot
    return out

IRON, IRON_HI, RUST = (.225, .218, .212), (.47, .455, .43), (.245, .160, .105)
BRASS, BRASS_HI, SOOT = (.385, .310, .180), (.62, .53, .35), (.060, .055, .051)

def paint():
    pos, nrm, own, loc = raster()
    m = own != ''; P, N, T = pos[m], nrm[m], own[m]; u, v = loc[m].T
    ao = occlusion(P, N)
    big, mid, fine = noise(P, 1, 3, 28), noise(P, 2, 4, 70), noise(P, 3, 3, 260)
    mix = lambda c, k, t: c + (np.array(t) - c) * np.clip(k, 0, 1)[:, None]
    step = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1)
    col = np.tile(np.array(IRON), (len(P), 1)); col = col * (.72 + .56 * big + .28 * (fine - .5))[:, None]
    is_ = lambda *t: np.isin(T.astype(str), t)
    line = lambda d, w: np.clip(1 - np.abs(d) / w, 0, 1)
    # brass: the wing, its boss and the riveted bands, dulled to iron where it has rubbed through
    ax = np.abs(P[:, 0])
    band = is_('bowl') & (v <= .135); strip = is_('bowl') & (v > .135) & (ax < .021)
    brass = is_('feather', 'boss')
    col = mix(col, brass * (.93 - .75 * step(mid, .60, .72)), BRASS); col = np.where(brass[:, None], col * (.62 + .62 * mid)[:, None], col)
    # drawn construction: strap beside the comb, its edges and rivets; feather barbs; breaths; borders
    col = np.where((strip | band)[:, None], col * 1.30, col)
    ink = np.zeros(len(P)); hi = np.zeros(len(P))
    b = is_('bowl') & (v > .135)
    ink += b * line(ax - .0225, .0022) * .9; hi += b * line(ax - .0195, .0016) * .7
    ink += b * line(v - .15, .030) * .8
    arc = np.arctan2(P[:, 2] - .13, -P[:, 1]) * 7; rv = strip & (np.hypot((arc - np.round(arc)) * .0115, ax - .0155) < .0021)
    hi += rv * .9
    ink += is_('feather') * (line((u * 13 + np.abs(v - .5) * 2.4) % 1 - .5, .22) * .55 + line(v - .5, .07) * .3)
    hi += is_('feather') * (line(v - .56, .10) * .5 + step(np.abs(v - .5), .36, .47) * .45)
    fx = is_('face')
    for uc in (.20, .31, .42, .53):      # breaths: upright slots on both sides of the keel
        ink += fx * (np.abs(u - uc) < .022) * (np.abs(v - .50 + .10 * uc) < .115) * 1.6
        hi += fx * line(u - uc - .036, .014) * (np.abs(v - .50 + .10 * uc) < .115) * .45
    hi += fx * line(u, .035) * .55 + fx * step(v, .93, .99) * .7
    ink += fx * line(v - .14, .022) * .8; hi += fx * line(v - .105, .025) * .5
    ck = is_('cheek'); bd = np.minimum(np.minimum(u, 1 - u) * 1.0, np.minimum(v, 1 - v))
    ink += ck * line(bd - .13, .035) * .75; hi += ck * step(bd, .07, .01) * .8
    lm = is_('lame', 'lame2', 'lame3'); hi += lm * step(v, .16, .02) * .9; ink += lm * line(v - .27, .10) * .5
    hi += is_('comb') * step(v, .74, .92) * (.45 + .8 * mid); ink += is_('comb') * step(v, .22, .02) * .7
    hi += band * (step(v, .035, .0) + line(v - .125, .018)) * .6 + is_('rivet') * step(v, .1, .8) * .9
    bs = np.hypot(u - .5, v - .5); ink += is_('boss') * line(bs - .30, .05) * .9; hi += is_('boss') * line(bs - .37, .05) * .7
    # wear: bare metal on edges, broken by noise; rust and soot in the recesses; scratches
    top = np.where(brass[:, None], np.array(BRASS_HI), np.array(IRON_HI))
    k = np.clip(hi * (.35 + 1.1 * step(mid, .35, .62)), 0, .9)[:, None]; col = col + (top - col) * k
    rust = step(big * .5 + mid * .5 + (1 - ao) * .22, .53, .66) * ~brass
    col = mix(col, rust * .62, RUST)
    q = P @ np.array([[.8, .1, .59], [-.3, .92, .25], [.52, .38, -.76]]).T
    for s, sc in ((11, (420, 26, 26)), (12, (30, 460, 24))):
        n = noise(q * np.array(sc) / 60, s, 1, 60); g = step(n, .90, .96) * step(noise(P, s + 5, 2, 45), .50, .62)
        col = mix(col, g * .42 * is_('bowl', 'face', 'cheek', 'comb', 'lame'), IRON_HI)
    col = mix(col, np.clip(ink, 0, 1) * .85, SOOT)
    for c, r in ((bowl(148, 46), .013), (bowl(70, 52), .015), (bowl(24, 26), .012), (bowl(100, 62), .009)):  # dings
        d = (P - np.array(c)) / r; q = np.linalg.norm(d, axis=1); on = is_('bowl') * np.clip(1.15 - q, 0, 1)
        col = mix(col, on * step(d[:, 2], -.25, .7) * .75, SOOT); col = mix(col, on * step(-d[:, 2], .1, .8) * .75, IRON_HI)
    for a, b in ((bowl(132, 44), bowl(112, 27)), (bowl(48, 58), bowl(30, 44)), ((.071, -.127, .062), (.040, -.150, .034))):  # sword cuts
        a, b = np.array(a), np.array(b); t = np.clip((P - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
        d = np.linalg.norm((P - a - t[:, None] * (b - a)) * [1, 1, 1], axis=1); w = .0026 * np.sqrt(np.clip(t * (1 - t) * 4, 0, 1))
        on = is_('bowl', 'face') * (P[:, 0] > 0)
        col = mix(col, on * np.clip(1.6 - d / (w + 1e-5), 0, 1) * .8, SOOT); col = mix(col, on * np.clip(1 - d / (w * .8 + 1e-5), 0, 1) * .9, IRON_HI)
    drip = is_('face') * step(v, .55, .95) * step(noise(P * np.array([1, 1, .12]), 21, 2, 190), .5, .7)
    col = mix(col, drip * .35, SOOT)
    col *= np.where(lm, .55 + .45 * ao, .30 + .70 * ao ** 1.15)[:, None] * (.88 + .22 * step(P[:, 2], -.03, .25))[:, None]
    img = np.zeros((SIZE, SIZE, 3)); img[m] = np.clip(col, 0, 1); full = m.copy()
    for n, c in (('edge', .55 * np.array(IRON_HI)), ('dark', .5 * np.array(SOOT))):
        x, y, w, h = ISLANDS[n]; img[y:y + h, x:x + w] = c; full[y:y + h, x:x + w] = True
    for _ in range(4):                    # bleed past island borders
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            s = np.roll(full, (dy, dx), (0, 1)) & ~full; img[s] = np.roll(img, (dy, dx), (0, 1))[s]; full |= s
    img[~full] = np.array(IRON)
    return np.round(img * 255) / 255      # sRGB values, 8 bit

def textured_material(img, name):
    im = bpy.data.images.get(name) or bpy.data.images.new(name, SIZE, SIZE, alpha=False)
    px = np.ones((SIZE, SIZE, 4), dtype=np.float32); px[..., :3] = img; im.pixels.foreach_set(px.ravel()); im.update(); im.pack()
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    t = next((n for n in nt.nodes if n.type == 'TEX_IMAGE'), None) or nt.nodes.new('ShaderNodeTexImage')
    t.image = im; t.interpolation = 'Linear'; nt.links.new(t.outputs['Color'], p.inputs['Base Color'])
    p.inputs['Metallic'].default_value = 0; p.inputs['Roughness'].default_value = 1; p.inputs['Specular IOR Level'].default_value = 0
    m.use_backface_culling = True
    return m

def apply_uv(me):
    lay = me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap'); i = 0
    for f, uv in zip(me.polygons, UV):
        assert f.loop_total == len(uv)
        for l, t in zip(f.loop_indices, uv):
            x, y = texel(t); lay.data[l].uv = (x / SIZE, y / SIZE)

def main():
    import argparse
    import hashlib
    import os
    import sys
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(here, "../../../../assets/trials/helmet_b/helmet.glb"))
    out = os.path.abspath(ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []).out)
    scene = bpy.data.scenes.new("Helmet")
    build_all()
    o = commit("Helmet", scene)
    apply_uv(o.data)
    o.data.materials.append(textured_material(paint(), "helmet"))
    with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
        bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True, export_animations=False,
                                  use_active_scene=True)
    with open(out, "rb") as f:
        print("HELMET", out, "sha256", hashlib.sha256(f.read()).hexdigest())


if __name__ == "__main__":
    main()
