#!/usr/bin/env python3
"""Numeric checks for scripted props (scripts/scripted_props/). Stdlib only, so CI can run it.

    python3 scripts/scripted_props/check.py [asset-id ...] [--dir DIR]   # default: the shipped GLBs, assets/meshes/
    python3 scripts/scripted_props/check.py --rebuild                    # also rebuild in Blender and require
                                                                         # byte-identical GLBs
Reads each GLB against its brief (assets/briefs/<id>.yaml, `source: scripted`) and its atlas's named rectangles
(assets/atlases/scripted/<atlas>.json, in pixels). The pipeline's validate stage and ci/validate_assets.py run the same
checks through scripted_errors() in scripts/pipeline.py. Exit code: 0 all pass, 2 a check failed. What it can't judge is
whether a thing looks good.
"""
import argparse
import hashlib
import json
import math
import struct
import sys
import tempfile
import zlib
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MESHES = ROOT / "assets" / "meshes"
ATLASES = ROOT / "assets" / "atlases" / "scripted"
WELD = 1e-5
TOUCH = 0.003  # m: how far each edge is stretched when testing whether two parts touch
DENSITY_RATIO_MAX = 8.0  # 95th over 5th percentile of texels per metre, by surface area
UV_COLLAPSED_SHARE_MAX = 0.005
PALETTE_DE_MAX = 25.0
FLAT = {"dark"}  # one colour: no texels to stretch, so left out of texel density
JOIN_GAP_MAX = 0.03  # m: how far a tile's edge may miss its neighbour's, course by course
EFFECT = {"flame"}  # fire, drawn unshaded: not a surface colour, so left out of the palette check
PALETTE = {"Saddle Leather": "4A2A10", "Barrow Oak": "8C5933", "Old Bone": "CCB484", "Wet Slate": "736B66",
           "Rain Stone": "4D4740", "Peat Black": "2E2926", "Blackened Iron": "242424", "Torch Amber": "FFCC80",
           "Tarnished Gold": "9C7A2E"}


# ── GLB in and out ───────────────────────────────────────────────────────────
def write_glb(path, positions, uvs, indices, image=None, extra_map=None):
    """A one-mesh GLB, for the tests' fixtures only (the assets are exported by Blender)."""
    blobs = [b"".join(struct.pack("<3f", *p) for p in positions), b"".join(struct.pack("<2f", *t) for t in uvs),
             struct.pack(f"<{len(indices)}I", *indices), image or b""]
    data, views = b"", []
    for b in blobs:
        views.append({"buffer": 0, "byteOffset": len(data), "byteLength": len(b)})
        data += b + b"\0" * (-len(b) % 4)
    mat = {"pbrMetallicRoughness": {"baseColorTexture": {"index": 0}}}
    if extra_map:
        mat[extra_map] = {"index": 0}
    doc = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}],
           "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "TEXCOORD_0": 1}, "indices": 2, "material": 0}]}],
           "accessors": [{"bufferView": 0, "componentType": 5126, "count": len(positions), "type": "VEC3"},
                         {"bufferView": 1, "componentType": 5126, "count": len(uvs), "type": "VEC2"},
                         {"bufferView": 2, "componentType": 5125, "count": len(indices), "type": "SCALAR"}],
           "bufferViews": views, "buffers": [{"byteLength": len(data)}], "materials": [mat],
           "textures": [{"source": 0}], "images": [{"bufferView": 3, "mimeType": "image/png"}]}
    js = json.dumps(doc).encode()
    js += b" " * (-len(js) % 4)
    Path(path).write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(data))
                           + struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(data), b"BIN\0") + data)


def read_glb(path):
    raw = Path(path).read_bytes()
    n = struct.unpack_from("<I", raw, 12)[0]
    return json.loads(raw[20:20 + n]), raw[28 + n:]


def accessor(doc, data, i):
    a = doc["accessors"][i]
    v = doc["bufferViews"][a["bufferView"]]
    width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
    fmt = {5121: "B", 5123: "H", 5125: "I", 5126: "f"}[a["componentType"]]
    size = struct.calcsize(fmt) * width
    start = v.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = v.get("byteStride", size)
    out = [struct.unpack_from(f"<{width}{fmt}", data, start + k * stride) for k in range(a["count"])]
    return [x[0] for x in out] if width == 1 else out


def geometry(doc, data):
    """(positions, uvs, triangles) over every mesh. The generators export at the identity transform."""
    pos, uvs, tris = [], [], []
    for node in doc["nodes"]:
        if any(k in node for k in ("matrix", "translation", "rotation", "scale")):
            raise ValueError(f"node {node.get('name')} has a transform; apply it before export")
        if "mesh" not in node:
            continue
        for prim in doc["meshes"][node["mesh"]]["primitives"]:
            base = len(pos)
            pos += accessor(doc, data, prim["attributes"]["POSITION"])
            uvs += accessor(doc, data, prim["attributes"]["TEXCOORD_0"])
            idx = accessor(doc, data, prim["indices"])
            tris += [tuple(base + k for k in idx[t:t + 3]) for t in range(0, len(idx), 3)]
    return pos, uvs, tris


def png_pixels(png):
    """(width, height, rows of (r, g, b)) of an 8-bit RGB or RGBA PNG."""
    pos, idat, head = 8, b"", None
    while pos < len(png):
        n, tag = struct.unpack_from(">I4s", png, pos)
        body = png[pos + 8:pos + 8 + n]
        head = body if tag == b"IHDR" else head
        idat += body if tag == b"IDAT" else b""
        pos += 12 + n
    w, h, depth, ctype = struct.unpack_from(">IIBB", head)
    bpp = {2: 3, 6: 4}[ctype]
    assert depth == 8
    raw, prev, rows, stride = zlib.decompress(idat), bytearray(w * bpp), [], w * bpp
    for y in range(h):
        f, line = raw[y * (stride + 1)], bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0
            b, c = prev[x], prev[x - bpp] if x >= bpp else 0
            if f == 4:
                p = a + b - c
                pred = min((abs(p - a), 0, a), (abs(p - b), 1, b), (abs(p - c), 2, c))[2]
            else:
                pred = (0, a, b, (a + b) // 2)[f]
            line[x] = (line[x] + pred) & 255
        rows.append([tuple(line[x * bpp:x * bpp + 3]) for x in range(w)])
        prev = line
    return w, h, rows


# ── Small vector maths ───────────────────────────────────────────────────────
def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def segment_hits(p, q, tri):
    """Whether segment p-q, stretched by TOUCH at each end, crosses the triangle (Moller-Trumbore)."""
    d = sub(q, p)
    n = math.sqrt(dot(d, d))
    if n == 0:
        return False
    d = (d[0] / n, d[1] / n, d[2] / n)
    e1, e2 = sub(tri[1], tri[0]), sub(tri[2], tri[0])
    h = cross(d, e2)
    det = dot(e1, h)
    if abs(det) < 1e-12:
        return False
    s = sub(p, tri[0])
    u = dot(s, h) / det
    if not 0 <= u <= 1:
        return False
    k = cross(s, e1)
    v = dot(d, k) / det
    return v >= 0 and u + v <= 1 and -TOUCH <= dot(e2, k) / det <= n + TOUCH


def bounds(points):
    return [min(p[i] for p in points) for i in range(3)], [max(p[i] for p in points) for i in range(3)]


def parts_touch(a, b):
    (alo, ahi), (blo, bhi) = a["box"], b["box"]
    if any(alo[i] > bhi[i] + TOUCH or blo[i] > ahi[i] + TOUCH for i in range(3)):
        return False
    return (any(segment_hits(p, q, t) for t in b["tris"] for p, q in a["edges"])
            or any(segment_hits(p, q, t) for t in a["tris"] for p, q in b["edges"]))


def percentile(weighted, share):
    """The value at `share` of the total weight, over (value, weight) pairs."""
    weighted = sorted(weighted)
    goal, run = share * sum(w for _, w in weighted), 0.0
    for v, w in weighted:
        run += w
        if run >= goal:
            return v
    return weighted[-1][0]


def lab(rgb):
    lin = [c / 255 / 12.92 if c / 255 <= 0.04045 else ((c / 255 + 0.055) / 1.055) ** 2.4 for c in rgb]
    xyz = [(0.4124 * lin[0] + 0.3576 * lin[1] + 0.1805 * lin[2]) / 0.95047,
           0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2],
           (0.0193 * lin[0] + 0.1192 * lin[1] + 0.9505 * lin[2]) / 1.08883]
    f = [t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116 for t in xyz]
    return 116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])


def edge_profile(pos, tris, pivot, levels=48):
    """The x extent of the piece's face at `levels` heights (a wall) or depths (a floor, or a ceiling's underside):
    [(left, right) or None, ...]. Only the face counts: the core behind the stones is cut square, and never shows."""
    if pivot == "soffit":  # a ceiling is a floor hung upside down, with deeper joints
        pos = [(p[0], -p[1], p[2]) for p in pos]
    up, out_axis = (2, 1) if pivot in ("surface", "soffit") else (1, 2)
    face = {"surface": -0.045, "soffit": -0.16}.get(pivot) or 0.5 * max(p[2] for p in pos)
    lo, hi = min(p[up] for p in pos), max(p[up] for p in pos)
    out = []
    for k in range(levels):
        at = lo + (hi - lo) * (k + 0.5) / levels
        xs = []
        for t in tris:
            for i in range(3):
                p, q = pos[t[i]], pos[t[(i + 1) % 3]]
                if (p[up] - at) * (q[up] - at) < 0:
                    s = (at - p[up]) / (q[up] - p[up])
                    if p[out_axis] + (q[out_axis] - p[out_axis]) * s >= face:
                        xs.append(p[0] + (q[0] - p[0]) * s)
        out.append((min(xs), max(xs)) if xs else None)
    return out


def profile_gap(a, b, tile_a, tile_b):
    """How far (m) a's right edge misses b's left edge when b stands beside it: the 95th percentile over the levels, so
    a level that falls in a mortar bed doesn't decide it."""
    miss = sorted(abs((right - tile_a / 2) - (left + tile_b / 2)) for p, q in zip(a, b) if p and q for right, left in ((p[1], q[0]),))
    return miss[int(0.95 * (len(miss) - 1))] if miss else math.inf


def join_errors(briefs, folder=MESHES):
    """Pieces of one join_family interlock in any order: each one's right edge meets every other's left edge."""
    families, errs = defaultdict(list), []
    for b in briefs:
        if "join_family" in b:
            pos, _, tris = geometry(*read_glb(folder / f"{b['asset_id']}.glb"))
            families[b["join_family"]].append((b["asset_id"], edge_profile(pos, tris, b["pivot"]), b["joins_x_m"]))
    for pieces in families.values():
        for name_a, a, tile_a in pieces:
            for name_b, b, tile_b in pieces:
                gap = profile_gap(a, b, tile_a, tile_b)
                if gap > JOIN_GAP_MAX:
                    errs.append(f"{name_a} and {name_b} miss by {gap * 100:.1f} cm where they join")
    return errs


# ── Checks ───────────────────────────────────────────────────────────────────
def palette_check(png, regions):
    """Every atlas region's median colour sits near a palette colour (CIE76, art-bible.md -> Palette)."""
    _, _, rows = png_pixels(png)
    targets = {n: lab([int(h[i:i + 2], 16) for i in (0, 2, 4)]) for n, h in PALETTE.items()}
    worst = (0.0, "")
    for name, (x, y, w, h) in regions.items():
        if name in EFFECT:
            continue
        px = [rows[j][i] for j in range(y, y + h) for i in range(x, x + w)]
        med = lab([sorted(p[c] for p in px)[len(px) // 2] for c in range(3)])
        de, near = min((math.dist(med, t), n) for n, t in targets.items())
        worst = max(worst, (de, f"{name} is {de:.1f} from {near}"))
    return {"check": "palette", "ok": worst[0] <= PALETTE_DE_MAX, "detail": f"worst: {worst[1] or 'none'}"}


def check_asset(path, spec, regions, texture_size):
    doc, data = read_glb(path)
    pos, uvs, tris = geometry(doc, data)
    out = []

    def add(name, ok, detail):
        out.append({"check": name, "ok": bool(ok), "detail": detail})

    add("triangles", len(tris) <= spec["triangle_budget"], f"{len(tris)} of {spec['triangle_budget']}")

    lo, hi = bounds(pos)
    size, tol = [hi[i] - lo[i] for i in range(3)], spec["size_tolerance_m"]
    add("size", all(abs(size[i] - spec["size_m"][i]) <= tol for i in range(3)),
        " x ".join(f"{s:.3f}" for s in size) + " m")
    # base: on the floor, centred (the centre may drift with the silhouette, by at most the size tolerance). edge: the
    # same, but its back lies on the tile edge (z 0). surface: a floor, its walking surface at y 0. soffit: a ceiling, its
    # lowest stone at y 0
    placed = {"soffit": abs(lo[1]) <= 0.002 and abs(lo[2] + hi[2]) / 2 <= tol, "base": abs(lo[1]) <= 0.002 and abs(lo[2] + hi[2]) / 2 <= tol, "edge": abs(lo[1]) <= 0.002 and abs(lo[2]) <= 0.06,
              "surface": abs(hi[1]) <= 0.03 and abs(lo[2] + hi[2]) / 2 <= tol}[spec["pivot"]]
    add("pivot", placed and abs(lo[0] + hi[0]) / 2 <= tol,
        f"y {lo[1]:.4f} to {hi[1]:.3f}, centre x {(lo[0] + hi[0]) / 2:.3f} z {(lo[2] + hi[2]) / 2:.3f}")

    # Welded topology: UV and normal seams arrive split
    key = [tuple(round(c / WELD) for c in p) for p in pos]
    ids = {}
    vid = [ids.setdefault(k, len(ids)) for k in key]
    points = {vid[i]: pos[i] for i in range(len(pos))}
    faces = [tuple(vid[i] for i in t) for t in tris]
    edge_faces = Counter(frozenset(e) for f in faces for e in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])))
    boundary = sum(1 for n in edge_faces.values() if n == 1)
    nonmanifold = sum(1 for e, n in edge_faces.items() if n > 2 or len(e) == 1)
    add("holes", boundary == 0 and nonmanifold == 0, f"{boundary} open edges, {nonmanifold} non-manifold")
    used = {i for t in tris for i in t}
    add("loose", len(used) == len(pos), f"{len(pos) - len(used)} unused vertices")

    def area(t):
        c = cross(sub(pos[t[1]], pos[t[0]]), sub(pos[t[2]], pos[t[0]]))
        return math.sqrt(dot(c, c)) / 2
    areas = [area(t) for t in tris]
    degenerate = sum(1 for a in areas if a < 1e-8)
    add("degenerate", degenerate == 0, f"{degenerate} zero-area triangles")

    # Connected parts: outward winding (positive volume), and everything joined into one object
    parent = list(range(len(ids)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for f in faces:
        parent[find(f[0])] = parent[find(f[1])] = find(f[2])
    groups = defaultdict(list)
    for f in faces:
        groups[find(f[0])].append(f)
    parts = []
    for fs in groups.values():
        t = [tuple(points[i] for i in f) for f in fs]
        edges = {tuple(sorted(e)) for f in fs for e in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0]))}
        parts.append({"tris": t, "edges": [(points[a], points[b]) for a, b in edges], "box": bounds([p for x in t for p in x]),
                      "volume": sum(dot(x[0], cross(x[1], x[2])) for x in t) / 6})
    inverted = sum(1 for p in parts if p["volume"] <= 0)
    # Two faces that agree on which way is out cross their shared edge in opposite directions
    directed = Counter(e for f in faces for e in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])))
    split = sum(1 for n in directed.values() if n > 1)
    add("winding", (inverted == 0 or boundary > 0) and split == 0,
        f"{inverted} of {len(parts)} parts inside out, {split} edges between faces that face opposite ways")
    joined, queue = {0}, [0]
    while queue:
        cur = queue.pop()
        for j in range(len(parts)):
            if j not in joined and parts_touch(parts[cur], parts[j]):
                joined.add(j)
                queue.append(j)
    loose_at = [[round((p["box"][0][k] + p["box"][1][k]) / 2, 2) for k in range(3)]
                for j, p in enumerate(parts) if j not in joined]
    add("floating_parts", not loose_at, f"{len(parts)} parts, {len(loose_at)} not attached {loose_at[:4]}")

    # UVs: each triangle inside one atlas region, no collapsed triangles, an even texel density
    bleeding, collapsed, density, upside_down, mirrored = 0, 0.0, [], 0, 0
    for t, a in zip(tris, areas):
        uv = [(uvs[i][0] * texture_size, uvs[i][1] * texture_size) for i in t]
        home = next((n for n, (x, y, w, h) in regions.items()
                     if all(x - 0.01 <= u <= x + w + 0.01 and y - 0.01 <= v <= y + h + 0.01 for u, v in uv)), None)
        bleeding += home is None
        if home in spec.get("upright", ()):
            # Texture v runs down, so on a face that isn't flat it must fall as the surface rises
            order = sorted(range(3), key=lambda k: pos[t[k]][1])
            lo_i, hi_i = order[0], order[2]
            rise = pos[t[hi_i]][1] - pos[t[lo_i]][1]
            upside_down += rise > 0.05 and uv[hi_i][1] >= uv[lo_i][1]
            # Triangles wind counter-clockwise seen from outside; with v running down, so does a picture that reads right
            turn = (uv[1][0] - uv[0][0]) * (uv[2][1] - uv[0][1]) - (uv[2][0] - uv[0][0]) * (uv[1][1] - uv[0][1])
            mirrored += turn > 0.05
        px = abs((uv[1][0] - uv[0][0]) * (uv[2][1] - uv[0][1]) - (uv[2][0] - uv[0][0]) * (uv[1][1] - uv[0][1])) / 2
        if px < 0.05:
            collapsed += a
        elif a > 0 and home not in FLAT:
            density.append((math.sqrt(px / a), a))
    add("uv_regions", bleeding == 0, f"{bleeding} triangles outside or across atlas regions")
    if "upright" in spec:
        add("upright", upside_down == 0, f"{upside_down} triangles with their picture upside down")
        add("mirrored", mirrored == 0, f"{mirrored} triangles with their picture mirrored")
    share = collapsed / sum(areas)
    add("uv_area", share <= UV_COLLAPSED_SHARE_MAX, f"{share:.2%} of the surface has collapsed UVs")
    if density:
        p5, p50, p95 = (percentile(density, s) for s in (0.05, 0.5, 0.95))
        add("texel_density", p95 / p5 <= DENSITY_RATIO_MAX, f"median {p50:.0f} px/m, 5-95% {p5:.0f} to {p95:.0f}")

    sizes = []
    for im in doc.get("images", []):
        v = doc["bufferViews"][im["bufferView"]]
        sizes.append(struct.unpack_from(">II", data, v.get("byteOffset", 0) + 16))
    add("texture", sizes == [(texture_size, texture_size)], f"{sizes}")
    extras = [k for m in doc.get("materials", []) for k in ("normalTexture", "occlusionTexture", "emissiveTexture") if k in m]
    extras += ["metallicRoughnessTexture" for m in doc.get("materials", [])
               if "metallicRoughnessTexture" in m.get("pbrMetallicRoughness", {})]
    n_mat = len(doc.get("materials", []))
    add("albedo_only", not extras and n_mat == 1, f"{n_mat} material, extra maps {extras}")

    if spec.get("tip_end") == "top":
        def section(sel):
            return (max(p[0] for p in sel) - min(p[0] for p in sel)) * (max(p[2] for p in sel) - min(p[2] for p in sel))
        long_axis = size[1] == max(size)
        top = section([p for p in pos if p[1] >= hi[1] - 0.05 * size[1]])
        bottom = section([p for p in pos if p[1] <= lo[1] + 0.05 * size[1]])
        add("tip_end", (long_axis or size[1] >= max(size) - tol) and top < 0.8 * bottom,
            f"tip section {top * 1e4:.2f} cm2, pommel {bottom * 1e4:.2f} cm2")
    if "joins_x_m" in spec:
        edge = edge_profile(pos, tris, spec["pivot"])
        gap = profile_gap(edge, edge, spec["joins_x_m"], spec["joins_x_m"])
        add("joins", gap <= JOIN_GAP_MAX, f"misses its copy one tile along by {gap * 100:.1f} cm")
    return out


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def scripted_briefs(names=()):
    """The briefs of these assets, or of every scripted one."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import pipeline
    briefs = [pipeline.load_brief(n) for n in names or sorted(p.stem for p in pipeline.BRIEFS.glob("*.yaml"))]
    other = [b["asset_id"] for b in briefs if not pipeline.is_scripted(b)]
    if names and other:
        raise SystemExit(f"not scripted: {', '.join(other)}")
    return [b for b in briefs if pipeline.is_scripted(b)]


def atlas_regions(name):
    return json.loads((ATLASES / f"{name}.json").read_text())["regions"]


def check_brief(brief, folder=MESHES, atlases=ATLASES):
    """Every check on one asset, its atlas's palette included."""
    regions = json.loads((atlases / f"{brief['atlas']}.json").read_text())["regions"]
    return check_asset(folder / f"{brief['asset_id']}.glb", brief, regions, brief["texture_size"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("assets", nargs="*")
    ap.add_argument("--dir", type=Path, help="check GLBs and atlases built here (build.py --out) instead of the shipped ones")
    ap.add_argument("--rebuild", action="store_true")
    ap.add_argument("--verbose", action="store_true", help="print the checks that pass too")
    args = ap.parse_args()
    briefs = scripted_briefs(args.assets)
    meshes, atlases = args.dir or MESHES, args.dir or ATLASES
    report = {b["asset_id"]: check_brief(b, meshes, atlases) for b in briefs}
    for name in sorted({b["atlas"] for b in briefs}):
        regions = json.loads((atlases / f"{name}.json").read_text())["regions"]
        report[f"atlas {name}"] = [palette_check((atlases / f"{name}.png").read_bytes(), regions)]
    joins = join_errors(briefs, meshes)
    report["joins"] = [{"check": "families", "ok": not joins, "detail": "; ".join(joins) or "every piece meets every other of its family"}]
    if args.rebuild:
        import build
        with tempfile.TemporaryDirectory() as d:
            build.run_blender(briefs, Path(d), Path(d))
            files = {b["asset_id"]: f"{b['asset_id']}.glb" for b in briefs} | {f"atlas {n}": f"{n}.png" for n in {b["atlas"] for b in briefs}}
            for name, file in files.items():
                same = sha256(Path(d) / file) == sha256((atlases if name.startswith("atlas ") else meshes) / file)
                report[name].append({"check": "deterministic", "ok": same, "detail": "the rebuild " + ("is byte-identical" if same else "differs")})
    ok = True
    for name, checks in report.items():
        bad = [r for r in checks if not r["ok"]]
        ok = ok and not bad
        print(f"{name}: {'FAIL' if bad else 'PASS'}" + "".join(f", {r['detail']}" for r in checks if r["check"] == "triangles"))
        for r in checks if args.verbose else bad:
            print(f"  {'ok  ' if r['ok'] else 'FAIL'} {r['check']}: {r['detail']}")
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
