"""Shared body: everyone's hair. The shapes are the packs' (catalog.py); this paints them, and what no mesh can show: the
strands, the hairline, the skin of a cropped scalp, and the eyebrows. Hair of our own shape is own_hair.py's.

The packs paint a flat colour with soft lumps, which reads as clay, and their hair ends in a hard cut edge. Here:
- The form comes from broad light and shade: what the artist painted, and how closed in each spot is (baked).
- Strands follow growth. Every point has a direction (`flow`): out from the crown and down the back and sides, along the wave on
  top, into the knot on pinned hair. A strand is noise smeared along it, so strands bend with the hair, vary in width and
  strength, and never meet in a seam.
- At its edge the hair breaks up into strands over skin, and strands reach a little way past it.

Axes are the build's: x across (their left is +), -y out of the face, z up, metres in the rest pose.
"""
import numpy as np

CENTRE = {"female": (0.0, 0.012, 1.690), "male": (0.0, 0.012, 1.733)}  # inside the skull, where its directions start
RADIUS = 0.095  # turns an angle on the skull into metres of scalp
TALK_PIXEL = 0.0048  # metres of head behind one game pixel when talking to them (hair_photos.gd prints it)
# (azimuth from the front, elevation) in degrees on the female head, on one side; the other is its mirror
HAIRLINES = {
    "female": ((0, 26), (14, 26), (26, 24), (36, 19), (44, 12), (51, 4), (58, -3), (66, -8), (73, -8), (81, -1), (90, 3), (101, 3),
               (114, -4), (126, -26), (140, -42), (158, -48), (180, -46)),
    "male": ((0, 21), (12, 22), (24, 23), (33, 20), (41, 13), (48, 5), (54, 0), (57, -6), (61, -17), (66, -20), (71, -8), (78, 0),
             (87, 2), (102, 1), (114, -6), (126, -21), (140, -34), (158, -40), (180, -40)),
}
# The middle of an eyebrow (x, z) on the female head, and how tall it is there
BROW = {"male": ((0.008, 1.6705, 0.0030), (0.020, 1.6740, 0.0042), (0.036, 1.6770, 0.0036), (0.050, 1.6785, 0.0028), (0.061, 1.6745, 0.0012)),
        "female": ((0.010, 1.6735, 0.0022), (0.022, 1.6760, 0.0028), (0.036, 1.6795, 0.0024), (0.050, 1.6805, 0.0018), (0.060, 1.6765, 0.0008))}

# How each style grows. crown: (azimuth, elevation) on the skull that strands run away from, or `ties` (x, y, z), metres from the
# skull's middle on their left, that they run into. artist: how much of the way each lock is laid in the pack's texture to keep, by
# (front, top, low): 1 in front of the head's middle, on top, or below the ears. strand: metres long. weak: against full strength. rim, past:
# metres over which its edge thins out into skin, and past which its strands reach over the skin (RIM and PAST if left out)
GROWTH = {
    "parted": dict(crown=(180, 58), artist=(1.0, 1.0, 0.0), strand=0.026),
    "buzzed": dict(crown=(180, 58), artist=(0.0, 0.0, 0.0), strand=0.007, weak=0.65, rim=0.013, past=0.013),
    "long": dict(crown=(180, 70), artist=(1.0, 0.3, 1.0), strand=0.034),
    "up": dict(ties=(0.075, 0.075, 0.020), artist=(1.0, 0.0, 1.0), strand=0.030),
    "beard": dict(down=True, artist=(0.0, 0.0, 0.0), strand=0.016, past=0.013),
}
STRAND, CLUMP = 0.0008, 0.0026  # metres: the grain of single strands, and of the bunches they lie in
STRENGTH = 0.10  # how far strands move the light, as its standard deviation
GAIN = 1.30  # brings the dye to the pack's hair colour
SHUT = np.array([1.02, 1.16, 1.24])  # how much a fully closed-in spot loses of red, green and blue
DARKEST = 0.44  # of the lit colour, so nothing in the hair is ever a black dot
RIM = 0.0085  # metres from the edge of the hair where its paint breaks up into strands
PAST = 0.0095  # and how far past it the longest reach over the skin
TEXELS = 1.2  # its texture density against the rest of them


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


def ripple(x, seed):
    """An uneven wave from 0 to 1 along x, the same every time: value noise with a knot at every whole number."""
    knot = np.floor(x)
    s = x - knot
    s = s * s * (3 - 2 * s)

    def at(k):
        h = np.sin(k * 127.1 + seed * 311.7) * 43758.5453
        return h - np.floor(h)

    return at(knot) * (1 - s) + at(knot + 1) * s


# ---------- which way it grows ----------


def growth(p, style, body):
    """The way hair at `p` grows, as unit vectors that needn't lie along the surface."""
    spec, out = GROWTH[style], p - np.array(CENTRE[body])
    if spec.get("down"):
        return np.broadcast_to([0.0, -0.25, -1.0], p.shape) / np.hypot(0.25, 1)
    if "ties" in spec:
        tie = np.where(out[:, :1] < 0, [[-1, 1, 1]], [[1, 1, 1]]) * np.array(spec["ties"])
        return unit(tie - out)
    d, pole = unit(out), direction(*spec["crown"])
    away = unit((d @ pole)[:, None] * d - pole)
    low = smooth(-out[:, 2], 0.0, 0.05)[:, None]  # below the skull it hangs
    return unit(away * (1 - low) + np.array([0.0, 0.0, -1.0]) * low)


def kept(p, style, body):
    """How much of the artist's own direction to keep at `p`, 0 to 1."""
    front, top, low = GROWTH[style]["artist"]
    out = p - np.array(CENTRE[body])
    ahead, over, under = smooth(-out[:, 1], 0.0, 0.035), smooth(out[:, 2], 0.045, 0.070), smooth(-out[:, 2], 0.005, 0.030)
    return np.clip(np.maximum.reduce([front * ahead, top * over * smooth(-out[:, 1], -0.030, 0.010), low * under]), 0, 1)


def flow(v, tris, uv, style, body, even=8):
    """Per point, the way its strands run along the surface. The artist laid every lock upright in the texture, which is one
    direction; growth is the other. Which end is which doesn't matter, so they're mixed and evened out as v v^T."""
    _, same = np.unique(np.round(v, 5), axis=0, return_inverse=True)
    same = same.ravel()
    n = same.max() + 1
    p = np.zeros((n, 3))
    p[same] = v
    t = same[tris]
    one, two = p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]
    a, b = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    face = np.cross(one, two)
    area = np.linalg.norm(face, axis=1)
    up = one * -b[:, :1] + two * a[:, :1]  # where the texture's v rises, but for its sign
    up = unit(up)
    normal, artist = np.zeros((n, 3)), np.zeros((n, 3, 3))
    for k in range(3):
        np.add.at(normal, t[:, k], face)
        np.add.at(artist, t[:, k], area[:, None, None] * up[:, :, None] * up[:, None, :])
    normal = unit(normal)
    artist /= np.maximum(np.trace(artist, axis1=1, axis2=2), 1e-12)[:, None, None]
    grow = growth(p, style, body)
    grow = unit(grow - normal * (grow * normal).sum(axis=1, keepdims=True))
    keep = kept(p, style, body)[:, None, None]
    lean = keep * artist + (1 - keep) * grow[:, :, None] * grow[:, None, :]
    edges = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    edges = np.concatenate([edges, edges[:, ::-1]])
    for _ in range(even):
        total, count = np.zeros_like(lean), np.zeros(n)
        np.add.at(total, edges[:, 0], lean[edges[:, 1]])
        np.add.at(count, edges[:, 0], 1)
        lean = 0.5 * lean + 0.5 * total / np.maximum(count, 1)[:, None, None]
    flat = np.eye(3) - normal[:, :, None] * normal[:, None, :]
    way = np.linalg.eigh(flat @ lean @ flat)[1][:, :, -1]
    way = way * np.where((way * grow).sum(axis=1, keepdims=True) < 0, -1, 1)  # one sign, so it can be interpolated
    return way[same]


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


def on_skin(points, skin, body, beard=False):
    """Which of these edge points lie where hair meets bare skin, not on more hair and not at the tip of a hanging lock.
    `skin`: the head's (points, triangles)."""
    from mathutils.bvhtree import BVHTree

    import faces

    tree = BVHTree.FromPolygons(skin[0].tolist(), skin[1].tolist())
    near = np.array([tree.find_nearest(p)[3] for p in points.tolist()]) < 0.013
    behind = behind_hairline(faces.to_reference(points, body), body)
    return near if beard else near & (behind > -0.045) & (behind < 0.016)


def prepare(o, style, body, head):
    """Give a pack's hair what `paint` reads at each corner: `flow`, and `quilt`: metres from the hair's open edge."""
    import meshkit as mk

    me = o.data
    v, tris = mk.positions(o), mk.triangles(o)
    src = np.empty(len(me.loops) * 2)
    me.uv_layers["src"].data.foreach_get("uv", src)
    me.calc_loop_triangles()
    loops = np.array([t.loops[:] for t in me.loop_triangles])
    way = flow(v, tris, src.reshape(-1, 2)[loops], style, body)
    edge = open_edge(v, tris)
    edge = edge[on_skin(edge, (mk.positions(head), mk.triangles(head)), body, style == "beard")]
    if not len(edge):
        edge = np.full((1, 3), 9.0)
    far = np.sqrt(((v[:, None] - edge[None]) ** 2).sum(axis=2)).min(axis=1)
    corner = np.empty(len(me.loops), dtype=np.int64)
    me.loops.foreach_get("vertex_index", corner)
    out = np.column_stack([far[corner], np.zeros((len(corner), 2))]).astype(np.float32)
    me.attributes.new("quilt", "FLOAT_VECTOR", "CORNER").data.foreach_set("vector", out.ravel())
    me.attributes.new("flow", "FLOAT_VECTOR", "CORNER").data.foreach_set("vector", way[corner].astype(np.float32).ravel())


# ---------- paint ----------


def grain(p, cell, seed):
    """Smooth noise in space, 0 to 1, with a knot every `cell` metres."""
    p = p / cell
    low = np.floor(p)
    s = p - low
    s = s * s * (3 - 2 * s)
    low = low.astype(np.int64)
    out = np.zeros(len(p))
    for k in range(8):
        step = np.array([k & 1, k >> 1 & 1, k >> 2 & 1])
        a = low + step
        h = (a[:, 0] * 73856093 ^ a[:, 1] * 19349663 ^ a[:, 2] * 83492791 ^ seed * 2654435761) & 0xFFFFFFFF
        h = ((h ^ h >> 15) * 2246822519) & 0xFFFFFFFF
        h = ((h ^ h >> 13) * 3266489917) & 0xFFFFFFFF
        out += (h ^ h >> 16) / 0xFFFFFFFF * np.prod(np.where(step, s, 1 - s), axis=1)
    return out


def strands(p, way, long):
    """How light each point's strand is, about 0 with a standard deviation of 1: noise averaged along `way` for `long` metres, bent
    round the head. Two widths, each fading in and out over the head."""
    way = unit(way)
    out = p - np.array([0, 0.012, 0]) - p * [0, 0, 1]  # level, from the middle
    inwards = -unit(out)

    def smeared(cell, seed):  # in steps no longer than the noise's own grain, or it comes out as dots
        steps = np.linspace(-0.5, 0.5, int(np.ceil(long / cell)) + 1) * long
        out = sum(grain(p + way * s + inwards * (s * s / (2 * RADIUS)), cell, seed) for s in steps)
        return (out - out.mean()) / max(out.std(), 1e-9)

    fine, broad = smeared(STRAND, 1), smeared(CLUMP, 2)
    share = grain(p, 0.014, 3)  # some places show single strands, some bunches
    strong = 0.35 + 1.3 * grain(p, 0.022, 4)
    mixed = strong * (fine * (0.35 + 0.65 * share) + broad * (1 - 0.65 * share) * 0.8)
    return np.clip(mixed / max(mixed.std(), 1e-9), -2.5, 2.5)


def paint(p, way, far, painted, openness, noise, dye, style, bare):
    """sRGB. `far`: metres from the hair's edge. `painted`: the light and shade the artist painted. `bare`: the skin the edge
    breaks up into."""
    thin = 0.75 if style == "beard" else 0.35  # the skin beside it has strands too, so clean skin here reads as pale dots
    bare = (1 - thin) * bare + thin * np.asarray(dye) * GAIN * 0.75
    strand = strands(p, way, GROWTH[style]["strand"])
    relief = smooth(np.clip(painted / max(np.median(painted), 0.01), 0, 2), 0.35, 1.55)
    light = (0.72 + 0.50 * relief) * (0.94 + 0.12 * noise[:, 1])
    shut = np.clip(1 - np.clip(openness, 0, 1), 0, 1)[:, None] * SHUT * 0.83
    shade = np.maximum(light[:, None] * (1 - shut), DARKEST * np.array([1.06, 1.0, 0.94]))
    shade = shade * (1 + STRENGTH * GROWTH[style].get("weak", 1.0) * strand)[:, None]
    out = np.clip(np.asarray(dye) * GAIN * shade, 0.02, 1)
    hair_ = smooth(far / GROWTH[style].get("rim", RIM) + 0.30 * strand, 0.10, 0.55)[:, None]
    bare = bare * (0.86 - 0.6 * np.clip(1 - openness, 0, 1))[:, None]
    return bare * (1 - hair_) + out * hair_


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


def scalp_cover(where, noise, body, further=0.0):
    """How much of the scalp's paint is hair, from 0 to 1. `where` is on the female head. At the hairline it breaks up into
    single strands of uneven length, so skin and hair meet the way they do on a head, and it never stops in a line. `further`:
    metres it starts in front of the hairline, where a fringe hides it."""
    behind = behind_hairline(where, body) + further
    az, _ = angles(unit(where - np.array(CENTRE["female"])))
    strand = 0.6 * ripple(az * 0.95, 3) + 0.4 * ripple(az * 0.31, 11)
    reach = behind + 0.009 * (strand - 0.55)
    return smooth(reach, -0.0045, 0.0060) * (0.80 + 0.20 * smooth(behind, 0, 0.02)) * (0.9 + 0.2 * noise[:, 2])


def rim(where, far, pack):
    """Points along the edge of the pack's hair, from its own texels."""
    edge = where[pack & (far < 0.0012)]
    return edge[:: max(len(edge) // 700, 1)]


def past_pack(where, rim, noise, past=PAST, shortest=0.0):
    """How much of the skin's paint is hair just outside the pack's edge: strands of uneven length, up to `past` metres and at
    least the share `shortest` of it. `where` and `rim`: points and the hair's edge, in the same place."""
    out = np.zeros(len(where))
    near = np.nonzero((where > rim.min(axis=0) - 0.02).all(axis=1) & (where < rim.max(axis=0) + 0.02).all(axis=1))[0]
    for part in np.array_split(near, max(len(near) // 4000, 1)):
        far = np.sqrt(((where[part, None] - rim[None]) ** 2).sum(axis=2)).min(axis=1)
        az, _ = angles(unit(where[part] - np.array(CENTRE["female"])))
        strand = 0.6 * ripple(az * 0.95, 3) + 0.4 * ripple(az * 0.31, 11)
        strand = shortest + (1 - shortest) * strand
        out[part] = (1 - smooth(far, 0.0005 + 0.004 * strand, 0.002 + (past - 0.002) * strand)) * (0.85 + 0.2 * noise[part, 2])
    return np.clip(out, 0, 1)


def brow_cover(where, body):
    """Eyebrows painted hair by hair: short slanting strokes, thickest in the middle, instead of a strip stuck on."""
    x, y, z = np.abs(where[:, 0]), where[:, 1], where[:, 2]
    along, middle, half = np.array(BROW[body]).T
    off = (z - np.interp(x, along, middle)) / np.interp(x, along, half)
    hairs = 0.65 * ripple((x - 0.55 * (z - 1.67)) / 0.0017, 5) + 0.35 * ripple((x - 0.9 * (z - 1.67)) / 0.0009, 8)
    ends = smooth(x, along[0] - 0.003, along[0] + 0.006) * (1 - smooth(x, along[-1] - 0.008, along[-1] + 0.002))
    return (1 - smooth(np.abs(off) + 0.55 * (hairs - 0.5), 0.45, 1.25)) * ends * (0.55 + 0.6 * hairs) * (y < -0.03)


def lips(where):
    """1 on the lips, which no beard covers."""
    return 1 - smooth(np.hypot(where[:, 0] / 0.031, (where[:, 2] - 1.5840) / 0.0135), 0.9, 1.15)


def with_brows(px, where, body, dye):
    cover = np.clip({"male": 1.2, "female": 1.0}[body] * brow_cover(where, body), 0, 0.95)[:, None]
    return px * (1 - cover) + np.array(dye) * 0.95 * cover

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


def forehead(px, where):
    """The bare forehead's colour. `where`: on the female head."""
    at = (np.abs(where[:, 0]) < 0.03) & (where[:, 1] < -0.05) & (where[:, 2] > 1.690) & (where[:, 2] < 1.706)
    return np.median(px[at], axis=0)


def on_head(px, where, noise, body, recipe, edges):
    """The head's paint with strands reaching out of the hair and beard, a hairy scalp under the hair, and eyebrows. `where`, and
    `edges` ({part: points along its edge}): on the female head. `recipe`: {part: its line in the brief}."""
    import catalog

    def dyed(name):
        return np.array(catalog.DYES[recipe[name].get("dye", "dark_hair")])

    for name, edge in edges.items():
        style = catalog.PARTS[name]["grows"]
        cover = past_pack(where, edge, noise, GROWTH[style].get("past", PAST), 0.55 * (style == "beard"))
        if style == "beard":
            cover = cover * (1 - lips(where))
        if "hair_" in name:  # where a bent neck shows what's under it
            cover = np.maximum(cover, np.clip(scalp_cover(where, noise, body, -0.012), 0, 1))
        px = px * (1 - cover[:, None]) + dyed(name) * GAIN * (0.72 + 0.35 * noise[:, 2:3]) * cover[:, None]
    brows = next((n for n in recipe if n in ("brows", "f_brows")), None)
    return with_brows(px, where, body, dyed(brows)) if brows else px
