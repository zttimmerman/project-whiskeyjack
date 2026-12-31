"""Shared body: one albedo for the whole character. Keeps the artist's painted light and shade, replaces the colours with
the brief's dyes, and adds quilting, a mantle, stubble and wear by position. Aimed at concept A (dark, worn, earthy)."""
import importlib

import aging
import bakekit as bk
import catalog
import faces
import hair as strands
import numpy as np
import own_hair
import skin as skins

SLEEVE_HEM = 0.40  # metres from the middle: the short quilted sleeve ends here
SKIRT_TOP = 1.035  # the vest's leather flaps start below this height
ELBOW = (0.50, 0.55)  # metres from the middle: the shade under a sleeve's end fades out between these
SHORTS_TOP = 1.03  # his shorts end here, under a trousers' waistband
MANTLE = (1.375, 0.28)  # the painted mantle's edge: its height in the middle, and how it rises to the sides
LEATHER_RED = {"peasant": 1.3}  # red over green that counts as leather; the peasant cloth's shaded seams reach 1.2
LASHES = np.array([0.17, 0.115, 0.095])
MUD = np.array([0.16, 0.135, 0.11])


def sharp_angle(name):
    if "made" in catalog.PARTS[name]:
        return 100
    return 180 if catalog.PARTS[name]["kind"] in ("skin", "hair") else 50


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


def bake(parts, recipe, texture_path, size, face=None, body="female", shifted=False, build=0, first=0):
    """The painted atlas, `size` px square, as sRGB floats. `face` is the brief's, for the skin;
    `shifted` says the parts carry how far the face and `build` moved them. The empty atlas counts as part 0, whose median
    tone it pulls to black: harmless for a head, but an atlas of clothes alone needs `first` = 1 or its metal comes out white."""
    baker = bk.Baker(parts, None, size)
    ids = {o.name: i for i, o in enumerate(parts, first)}

    def color(tree, name):
        if "made" in catalog.PARTS[name]:  # painted from its own coordinates
            return bk.constant(tree, (0, 0, 0))
        return bk.texture(tree, bk.image(texture_path(name), "sRGB"))

    def part_id(tree, name):
        return bk.constant(tree, (ids[name] / 32, 0, 0))

    def detail(tree, _name):
        return bk.combine(tree, bk.noise(tree, 7, 5), bk.noise(tree, 60, 3), bk.noise(tree, 420, 2))

    def positive(tree, socket):  # metres, moved so nothing is negative
        add = tree.nodes.new("ShaderNodeVectorMath")
        add.inputs[1].default_value = (2, 2, 2)
        tree.links.new(socket, add.inputs[0])
        return add.outputs[0]

    def place(tree, _name):
        return positive(tree, tree.nodes.new("ShaderNodeNewGeometry").outputs["Position"])

    def shift(tree, _name):
        return positive(tree, bk.attribute(tree, "shift"))

    px = bk.to_srgb(baker.run("EMIT", color))
    which = np.rint(baker.run("EMIT", part_id)[:, :, 0] * 32).astype(int)
    noise = baker.run("EMIT", detail)
    where = baker.run("EMIT", place) - 2
    quilt = baker.run("EMIT", lambda tree, _n: bk.attribute(tree, "quilt"))
    if shifted:  # back to where each point was before they were shaped, which is where its paint goes
        where = where - (baker.run("EMIT", shift) - 2)
    hair = next((p.get("dye", "dark_hair") for n, p in recipe.items() if "hair_" in n or n in catalog.GROWN), None)
    grown = next((recipe[n]["style"] for n in catalog.GROWN if n in recipe), None)
    painted = bool((face or {}).get("painted_hair"))
    way = baker.run("EMIT", lambda tree, _n: positive(tree, bk.attribute(tree, "flow"))) - 2 if painted else None
    hooded = any("hood" in n for n in recipe)
    grounded = bool((face or {}).get("grounded"))
    openness = baker.occlusion(skins.REACH, skins.SAMPLES) if grounded else np.ones(px.shape[:2])
    out = np.zeros_like(px)
    for name, i in ids.items():
        m = which == i
        if catalog.PARTS[name]["kind"] == "skin":
            out[m] = skin(name, recipe[name], px[m], noise[m], where[m], face or {}, body, None if painted else hair, hooded, openness[m])
            if name in catalog.HEADS and (painted or grown):
                at = faces.to_reference(where[m], body)
                bare = strands.forehead(out[m], at)
                if grown:
                    out[m] = own_hair.on_skin(out[m], noise[m], at, body, catalog.DYES[hair], grown)
                if painted:
                    edges = {n: faces.to_reference(strands.rim(where, quilt[:, :, 0], which == ids[n]), body)
                             for n in ids if "grows" in catalog.PARTS[n]}
                    out[m] = strands.on_head(out[m], at, noise[m], body, {n: s for n, s in recipe.items() if not grown or "brows" not in n},
                                             edges)
        elif catalog.PARTS[name]["kind"] == "eyes":
            out[m] = eyes(px[m], (face or {}).get("eye_color"))
            if grounded:
                out[m] = skins.closed_in(out[m], openness[m] + (1 - openness[m]) * skins.HOODED * hooded, young=1)
        elif painted and "grows" in catalog.PARTS[name]:
            out[m] = strands.paint(where[m], way[m], quilt[m][:, 0], luma(px[m]), openness[m], noise[m], dye_of(recipe[name]),
                                   catalog.PARTS[name]["grows"], bare)
        elif name in catalog.GROWN:
            out[m] = own_hair.paint_part(recipe[name], quilt[m], openness[m], noise[m], dye_of(recipe[name]))
        else:
            out[m] = paint(name, recipe[name], px[m], noise[m], where[m], quilt[m], body, build)
            if grounded and catalog.PARTS[name]["kind"] == "hair":
                out[m] = skins.strands(out[m], px[m] @ np.array([0.299, 0.587, 0.114]), openness[m])
            if name == "f_brows" and aging.lashes(face or {}):  # her lashes are on the brow mesh
                lashes = m.copy()
                lashes[m] = where[m][:, 2] < aging.LASHES_BELOW
                out[lashes] = LASHES
    return out


def dye_of(spec):
    return np.array(catalog.DYES[spec.get("dye", "dark_hair")])


def luma(px):
    return px @ np.array([0.299, 0.587, 0.114])


def tint(px, dye, contrast=0.8):
    """Replace a region's colour but keep its painted light and shade."""
    y = luma(px)
    shade = np.power(np.maximum(y, 0.01) / max(np.median(y), 0.01), contrast)
    return np.array(catalog.DYES[dye])[None, :] * np.clip(shade, 0.35, 1.7)[:, None]


def smooth(x, low, high):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def paint(name, spec, px, noise, where, quilt, body, build):
    kind = catalog.PARTS[name]["kind"]
    if "made" in catalog.PARTS[name]:
        return importlib.import_module(catalog.PARTS[name]["made"]).paint(spec, noise, quilt, catalog.DYES, body, build)
    if kind == "hair":
        if spec.get("dye") == "grey_hair":  # the pale strands need more contrast than dark ones
            px = tint(px, "grey_hair", 1.6) * (0.75 + 0.5 * noise[:, 2:3])
        else:
            px = np.array(catalog.DYES[spec.get("dye", "dark_hair")])[None, :] * (0.75 + luma(px)[:, None])
        px = px * (1.5 if name == "brows" and spec.get("dye", "dark_hair") == "dark_hair" else 1)
    else:
        px = garment(spec, px, where, quilt, name)
    px = px * wear(noise, 0.5 if kind == "hard" else 0.35)[:, None]
    mud = np.clip((0.42 - where[:, 2]) / 0.42, 0, 1) * np.clip(noise[:, 0] * 2.2 - 0.6, 0, 1) * 0.45
    return px * (1 - mud[:, None]) + MUD * mud[:, None]


def eyes(px, color):
    """The pack's brown eyes, or their irises in another colour, keeping the painted ring and glint."""
    if color:
        iris = smooth(px.max(axis=1) - px.min(axis=1), 0.06, 0.16)[:, None]
        light = luma(px)[:, None] / max(np.median(luma(px)[iris[:, 0] > 0.5]), 0.01)
        px = px * (1 - iris) + np.array(catalog.EYES[color]) * np.clip(light, 0, 2.2) * iris
    return px * 0.8


def skin(name, spec, px, noise, where, face, body, hair, hooded, openness):
    """Their own skin: tone, age, scar, stubble, and the hair's colour on the scalp under it (`hair`, a dye or None)."""
    px = (px * 0.62 + luma(px)[:, None] * 0.38) * np.array([0.84, 0.84, 0.87])
    if name == "bare_body":
        px = low_shorts(px, where)
    elif name == "bare_arms":
        px = plain_elbow(px, where)
    if "skin" in face:
        px = px * np.array(catalog.SKINS[face["skin"]])
    on_reference = faces.to_reference(where, body)
    # The male head's painted hairline and the age paint both stop in a hard edge on the skull. Only a hood hides it
    bare_skull = face and not hooded
    if bare_skull and name in catalog.HEADS:
        px = aging.plain_skull(px, noise, on_reference)
    age = face.get("age", 0)
    if name == "f_head" and face and age < aging.LASHES_UNTIL and not face.get("eyeshadow"):  # the age paint covers it later
        px = aging.bare_lids(px, on_reference)
    if face.get("grounded"):
        px = skins.ground(px, noise, on_reference, openness, body, face, name in catalog.HEADS, hooded)
    if age:
        old = aging.paint(px, noise, on_reference, fade=bare_skull)
        px = old if age == 1 else px + (old - px) * age
    if name not in catalog.HEADS:
        return px
    if "scar" in face:
        px = aging.scar(px, noise, on_reference, face["scar"])
    if body == "male" and skins.beard_shadow(face, spec.get("stubble")):
        px = stubble(px, noise, where, skins.beard_shadow(face, spec.get("stubble")))
    if hair and body == "female":
        px = aging.scalp(px, noise, on_reference, np.array(catalog.DYES[hair]))
    elif hair:
        px = scalp(px, noise, where, hair)
    return px


def plain_elbow(px, where):
    """The pack paints a red shade on the bare arm where a sleeve ends. Without a sleeve it's a scar, so it takes the forearm's tone."""
    x = np.abs(where[:, 0])
    forearm = np.median(px[(x > ELBOW[1]) & (x < ELBOW[1] + 0.1)], axis=0)
    share = (1 - smooth(x, *ELBOW))[:, None]
    return px * (1 - share) + forearm * share


def low_shorts(px, where):
    """His painted shorts end under any trousers' waistband: above it, their grey becomes the skin's own median tone."""
    grey = (px.max(axis=1) - px.min(axis=1) < 0.05) & (where[:, 2] < 1.2) & (where[:, 2] > 0.7)
    skin_tone = np.median(px[~grey & (where[:, 2] > 1.1)], axis=0)
    px = px.copy()
    px[grey & (where[:, 2] > SHORTS_TOP)] = skin_tone
    return px


def garment(spec, px, where, quilt, name):
    r, g, b = px.T
    cloth = (g > r * 1.12) & (g > b * 1.05)
    leather = (r > g * LEATHER_RED.get(catalog.PARTS[name]["texture"], 1.12)) & ~cloth
    metal = ~cloth & ~leather
    out = px.copy()
    if spec.get("strapless"):
        straps = ~cloth & (where[:, 2] < MANTLE[0] + MANTLE[1] * np.abs(where[:, 0]))
        px[straps] = np.median(px[cloth], axis=0) * (luma(px[straps]) / max(np.median(luma(px[straps])), 0.01))[:, None] ** 0.3
        cloth, leather, metal = cloth | straps, leather & ~straps, metal & ~straps
    quilted = cloth & bool(spec.get("quilt"))
    for area, region in (("cloth", cloth), ("leather", leather), ("metal", metal)):
        dye = next((spec[k] for k in catalog.dye_order(name, area) if k in spec), None)
        if region.any() and dye:
            out[region] = tint(px[region], dye)
    x, z = np.abs(where[:, 0]), where[:, 2]
    if "short_sleeve" in spec:
        upper = x < SLEEVE_HEM
        out[upper] = tint(px[upper], spec["short_sleeve"], 0.5)
        out = out * (1 - 0.6 * band(x, SLEEVE_HEM, 0.007) - 0.35 * (~upper) * (1 - smooth(x, SLEEVE_HEM, SLEEVE_HEM + 0.03)))[:, None]
        quilted = quilted | upper
    if "skirt" in spec:  # the flaps under the belt become the gambeson's own skirt
        flaps = leather & (z < SKIRT_TOP)
        out[flaps] = tint(px[flaps], spec["skirt"])
        quilted = quilted | flaps
    out = out * np.where(quilted, stitching(quilt), 1)[:, None]
    if "mantle" in spec:  # a short leather mantle over the shoulders, painted, so it moves with the vest
        edge = MANTLE[0] + MANTLE[1] * x
        over = z > edge
        out[over] = tint(px[over], spec["mantle"], 0.6)
        shadow = (~over) * (1 - smooth(edge - z, 0, 0.03))
        out = out * (1 - 0.55 * shadow - 0.35 * band(z, edge + 0.008, 0.005))[:, None]
    return out


def band(x, middle, half):
    return np.clip(1 - np.abs(x - middle) / half, 0, 1)


def stubble(px, noise, where, share=1.0):
    """A few days' beard: the jaw, chin and upper lip, fading into the cheeks, darker and greyer, with grain."""
    x, y, z = np.abs(where[:, 0]), where[:, 1], where[:, 2]
    jaw = (1 - smooth(z, 1.615 + 0.45 * x, 1.645 + 0.45 * x)) * smooth(z, 1.555, 1.58) * (1 - smooth(y, 0.02, 0.05))
    amount = share * jaw * (0.6 + 0.8 * (noise[:, 2] - 0.5))
    return px * (1 - amount[:, None]) + np.array([0.17, 0.16, 0.155]) * amount[:, None]


def scalp(px, noise, where, hair):
    """Cropped hair on the back of the skull and nape, so a bent neck shows hair and not skin where it meets the hair."""
    y, z = where[:, 1], where[:, 2]
    amount = smooth(y, 0.05, 0.075) * smooth(z, 1.605, 1.635)
    dye = np.array(catalog.DYES[hair])[None, :] * (0.75 + 0.5 * noise[:, 2])[:, None]
    return px * (1 - amount[:, None]) + dye * amount[:, None]


def stitching(quilt, cell=0.075):
    """Diamond quilting: a dark stitched seam with the padding lifting between seams."""
    p, q = (quilt[:, 0] + quilt[:, 1]) / cell, (quilt[:, 0] - quilt[:, 1]) / cell
    d = np.minimum(np.abs(p - np.rint(p)), np.abs(q - np.rint(q)))
    return 0.62 + 0.5 * np.clip(d / 0.28, 0, 1) ** 0.6


def wear(noise, fine):
    broad = np.clip((noise[:, 0] - 0.5) * 1.6, -0.5, 0.5)
    return 1 + broad + (noise[:, 1] - 0.5) * fine
