"""Shared-body trial: how each part is coloured, aimed at concept A (dark, worn, earthy).

Colours are sRGB, sampled from the approved concept, a little under it because the player's fill light is close and warm.
Parts are named <kind>_<what>; the kind picks the treatment.
"""
import bakekit as bk
import numpy as np

TEAL = (0.085, 0.135, 0.145)  # quilted gambeson
LEATHER = (0.17, 0.115, 0.105)  # mantle, belt, boots
OLIVE = (0.145, 0.137, 0.115)  # sleeves and trousers
IRON = (0.15, 0.15, 0.16)  # bracers and plate
HAIR = (0.13, 0.115, 0.105)

# Share of triangles each part may keep before the whole character is scaled to the limit
REDUCE = {
    "ranger_boots": 0.42, "ranger_bracers": 0.45, "ranger_belts": 0.4, "ranger_plate": 0.5, "ranger_cowl": 0.7, "brows": 0.35, "eyes": 0.6,
    "peasant_boots": 0.6, "beard": 0.6,
}
PLAIN = {
    "cloth_shirt": TEAL, "cloth_trousers": OLIVE, "leather_mantle": LEATHER, "leather_belt": LEATHER,
    "iron_bracers": IRON, "hair": HAIR, "beard": HAIR, "brows": HAIR,
}


def importance(name):
    if name in ("skin_head", "eyes"):
        return 1.7
    return {"hair": 0.8, "beard": 0.8, "brows": 0.7, "skin_hands": 0.9, "skin_hands2": 0.9}.get(name, 1.0)


def sharp_angle(name):
    return 180 if name.startswith(("skin", "hair", "cloth", "beard")) else 50


def quilt_coordinates(o):
    """Per-corner (u, v) in metres for the diamond stitching: around and along the torso, or the sleeve."""
    me = o.data
    layer = me.attributes.new("quilt", "FLOAT_VECTOR", "CORNER")
    co = np.array([v.co[:] for v in me.vertices])
    values = np.zeros((len(me.loops), 3), dtype=np.float32)
    turn = np.linspace(-np.pi, np.pi, 721)  # arc length around the torso, an ellipse 17 cm by 11 cm
    arc = np.concatenate([[0], np.cumsum(np.hypot(0.17 * np.cos(turn[1:]), 0.11 * np.sin(turn[1:])) * np.diff(turn))])
    for p in me.polygons:
        pts = co[list(p.vertices)]
        mid = pts.mean(axis=0)
        if abs(mid[0]) > 0.2 and mid[2] > 1.3:  # sleeve: around the arm axis (x)
            ang, along, r = np.arctan2(pts[:, 2] - 1.46, pts[:, 1] - 0.07), pts[:, 0], 0.055
            centre = np.arctan2(mid[2] - 1.46, mid[1] - 0.07)
        else:
            ang, along, r = np.arctan2(pts[:, 0] / 0.17, -(pts[:, 1] - 0.03) / 0.11), pts[:, 2], None
            centre = np.arctan2(mid[0] / 0.17, -(mid[1] - 0.03) / 0.11)
        ang = centre + (ang - centre + np.pi) % (2 * np.pi) - np.pi
        around = ang * r if r else np.interp(ang, turn, arc)
        for k, li in enumerate(p.loop_indices):
            values[li] = (around[k], along[k], 0)
    layer.data.foreach_set("vector", values.ravel())


def source_textures(name, src):
    outfits, base = src.outfits / "Textures", src.base / "Base Characters/Textures"
    if name in ("skin_head", "skin_hands2"):
        return base / "T_Superhero_Male_Dark.png", base / "T_Superhero_Male_Normal.png", base / "T_Superhero_Male_Roughness.png"
    if name == "skin_hands":
        return tuple(outfits / f"Base/T_Regular_Male_{k}.png" for k in ("Dark_BaseColor", "Normal", "Roughness"))
    if name in ("hair", "beard", "brows"):
        return base / "T_Hair_1_BaseColor.png", base / "T_Hair_1_Normal.png", 0.8
    if name == "eyes":
        return base / "T_Eye_Brown.png", base / "T_Eye_Normal.png", 0.35
    if name.startswith(("ranger", "peasant")):
        kit = name.split("_")[0].capitalize()
        return tuple(outfits / f"{kit}/T_{kit}_{k}.png" for k in ("BaseColor", "Normal", "ORM"))
    return None, None, 0.85


def bake(parts, src, size, rich):
    baker = bk.Baker(parts, None, size)
    ids = {o.name: i for i, o in enumerate(parts)}
    tex = {o.name: source_textures(o.name, src) for o in parts}

    def color(tree, name):
        return bk.texture(tree, bk.image(tex[name][0], "sRGB")) if tex[name][0] else bk.constant(tree, (0.5, 0.5, 0.5))

    def part_id(tree, name):
        return bk.constant(tree, (ids[name] / 32, 0, 0))

    def detail(tree, _name):
        return bk.combine(tree, bk.noise(tree, 7, 5), bk.noise(tree, 60, 3), bk.height(tree))

    px = bk.to_srgb(baker.run("EMIT", color))
    which = np.rint(baker.run("EMIT", part_id)[:, :, 0] * 32).astype(int)
    noise = baker.run("EMIT", detail)
    quilt = baker.run("EMIT", lambda tree, _n: bk.attribute(tree, "quilt"))
    ao = shell_occlusion(baker, parts, which, ids)
    out = np.zeros_like(px)
    for name, i in ids.items():
        m = which == i
        out[m] = paint(name, px[m], noise[m], quilt[m], ao[m])
    maps = {"albedo": out}
    if rich:

        def orm(tree, name):
            rough = tex[name][2]
            if not isinstance(rough, float) and "ORM" in rough.name:
                return bk.texture(tree, bk.image(rough, "Non-Color"))
            if isinstance(rough, float):
                return bk.constant(tree, (1, rough, 0))
            sep = tree.nodes.new("ShaderNodeSeparateColor")
            tree.links.new(bk.texture(tree, bk.image(rough, "Non-Color")), sep.inputs[0])
            one, zero = tree.nodes.new("ShaderNodeValue"), tree.nodes.new("ShaderNodeValue")
            one.outputs[0].default_value, zero.outputs[0].default_value = 1, 0
            return bk.combine(tree, one.outputs[0], sep.outputs[0], zero.outputs[0])

        maps["normal"] = baker.run("NORMAL", lambda t, n: bk.normal_map(t, bk.image(tex[n][1], "Non-Color")) if tex[n][1] else None)
        maps["orm"] = baker.run("EMIT", orm)
    return maps


def shell_occlusion(baker, parts, which, ids):
    """Each scripted garment's own folds, baked alone: the packs' textures already have theirs painted in, and
    another part's shadow in the T-pose would be wrong in every other pose."""
    ao = np.ones(which.shape, dtype=np.float32)
    for o in parts:
        if o.name in PLAIN and o.name != "brows":
            for other in parts:
                other.hide_render = other != o
            only = bk.Baker([o], None, baker.size)
            m = which == ids[o.name]
            ao[m] = only.run("AO", None, samples=48)[:, :, 0][m]
    for o in parts:
        o.hide_render = False
    return ao


def luma(px):
    return px @ np.array([0.299, 0.587, 0.114])


def tint(px, target, contrast=0.8):
    """Replace a region's colour but keep its painted light and shade."""
    y = luma(px)
    shade = np.power(np.maximum(y, 0.01) / max(np.median(y), 0.01), contrast)
    return np.array(target)[None, :] * np.clip(shade, 0.35, 2.2)[:, None]


def paint(name, px, noise, quilt, ao):
    kind = name.split("_")[0]
    if kind == "skin":
        grey = luma(px)[:, None]
        px = (px * 0.62 + grey * 0.38) * np.array([0.86, 0.84, 0.85])
    elif name == "eyes":
        px = px * 0.8
    elif kind in ("ranger", "peasant"):
        px = outfit(name, px)
    else:
        px = np.array(PLAIN[name])[None, :] * (0.75 + 0.5 * luma(px)[:, None] * 2) * (1.5 if name == "brows" else 1)
    if name in ("cloth_shirt", "ranger_body"):
        cloth = px[:, 2] > px[:, 0] * 1.15
        px = px * np.where(cloth, stitching(quilt), 1)[:, None]
    if kind not in ("skin", "eyes"):
        px = px * wear(noise, kind)[:, None]
        mud = np.clip((0.42 - noise[:, 2]) / 0.42, 0, 1) * np.clip(noise[:, 0] * 2.2 - 0.6, 0, 1) * 0.45
        px = px * (1 - mud[:, None]) + np.array([0.16, 0.135, 0.11]) * mud[:, None]
    return px * (0.4 + 0.6 * np.clip(ao, 0, 1))[:, None]


def outfit(name, px):
    r, g, b = px.T
    out = px.copy()
    green = (g > r * 1.12) & (g > b * 1.05)
    brown = (r > g * 1.12) & ~green
    metal = ~green & ~brown
    if green.any():
        cloth = {"ranger_sleeves": OLIVE, "ranger_legs": OLIVE, "ranger_cowl": LEATHER}.get(name, TEAL)
        out[green] = tint(px[green], cloth)
    if brown.any():
        out[brown] = tint(px[brown], LEATHER)
    if metal.any():
        out[metal] = tint(px[metal], IRON, 1.0)
    return out


def stitching(quilt, cell=0.075):
    """Diamond quilting: a dark stitched seam with the padding lifting between seams."""
    p, q = (quilt[:, 0] + quilt[:, 1]) / cell, (quilt[:, 0] - quilt[:, 1]) / cell
    d = np.minimum(np.abs(p - np.rint(p)), np.abs(q - np.rint(q)))
    return 0.62 + 0.5 * np.clip(d / 0.28, 0, 1) ** 0.6


def wear(noise, kind):
    broad = np.clip((noise[:, 0] - 0.5) * 1.6, -0.5, 0.5)
    fine = (noise[:, 1] - 0.5) * (0.5 if kind in ("leather", "iron", "ranger", "peasant") else 0.3)
    return 1 + broad + fine
