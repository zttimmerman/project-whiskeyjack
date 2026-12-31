"""Shared body: every part a character can be assembled from, and the dyes for them. Pure Python (scripts/pipeline.py
checks briefs against it). A brief's `parts` list picks parts by name:

    - {part: ranger_vest, keep: 0.8, cloth: teal, quilt: true}

keep   share of the part's visible triangles it keeps before the whole character is scaled to the budget
cloth, leather, metal   dyes. On a garment `cloth` is its main colour and `leather` its trim (dye_order); boots, belts,
                        bracers and plate are mostly `leather` and `metal`

and may give the person their own face and build (limits below; what each does: the asset-pipeline skill):

    face: {head: <kind>, age: <0 at twenty to 1 at eighty>, <shape>: <-1 to 1>, skin: <tone>, scar: <where>}
    build: <-1 to 1>
"""

# Each runs from -1 to 1, 0 being the pack's own head. The numbers behind them: faces.py, make_heads.py
FACE_SHAPES = {
    "length": "short and broad .. long and narrow",
    "jaw": "narrow, small chin .. wide, strong chin",
    "cheeks": "hollow under high bones .. full",
    "nose": "short, turned up .. long, high bridge",
    "nose_width": "narrow .. broad",
    "brow": "high and soft .. low and heavy",
    "eyes": "narrow .. large",
    "lips": "thin .. full",
    "eye_spacing": "close together .. far apart",
    "forehead": "low, sloping back .. high, upright",
    "chin": "weak, set back .. long, jutting",
    "ears": "small, flat .. large, sticking out",
    "nose_hook": "dished, tip up .. humped, tip down",
    "mouth": "small .. wide",
    "broken_nose": "bent to their right .. to their left",
    "uneven": "jaw askew and one brow higher: their left .. their right",
}
# The settings whose shapes are in heads.npz with the kinds of head (make_heads.py), not in faces.py's tables
OWN_SHAPES = ("eye_spacing", "forehead", "chin", "ears", "nose_hook", "mouth", "broken_nose", "uneven")
# Whole heads to start from (`head`); the settings above then adjust them
KINDS = {
    "plain": "the pack's own: even, oval",
    "round": "wide, full and short-chinned",
    "square": "straight-sided, with a broad flat chin",
    "long": "tall and narrow, flat-cheeked, long nose",
    "wedge": "wide at the brow, down to a small pointed chin",
    "pear": "narrow at the top, heavy in the jowls, short chin",
    "craggy": "high wide cheekbones over hollows, humped nose, strong chin",
}
# Skin tones: what the packs' dark skin is multiplied by, on head and hands alike
SKINS = {
    "pale": (1.26, 1.31, 1.36),
    "fair": (1.14, 1.15, 1.14),
    "tan": (1.0, 1.0, 1.0),  # the default; torchlight makes every tone look lighter
    "brown": (0.80, 0.76, 0.72),
    "dark": (0.58, 0.54, 0.52),
}
# Iris colours (sRGB); without one they stay the pack's brown
EYES = {"brown": (0.30, 0.17, 0.09), "grey": (0.46, 0.50, 0.54), "green": (0.34, 0.45, 0.28), "blue": (0.30, 0.46, 0.62)}
SCARS = ("brow_left", "brow_right", "cheek_left", "cheek_right", "lip_left", "lip_right")  # their own left and right
HEADS = ("head", "f_head")

PACKS = {
    "quaternius_base": ".downloads/ubc/Universal Base Characters[Standard]",
    "quaternius_outfits": ".downloads/mco/Modular Character Outfits - Fantasy[Standard]",
}
_LEGACY = "Legacy/Exports/glTF (Godot-Unreal)/Outfits"
_HAIR = "Hairstyles/Rigged to Head Bone/glTF (Godot -Unreal)"
_SKIN = "Base Characters/Textures"

# The locked rest skeletons: same bone names, different joints, so a part fits only the one its file is listed for
SKELETONS = {"male": "assets/shared_body/male_skeleton.glb", "female": "assets/shared_body/female_skeleton.glb"}

# How tall each body stands as built, to the crown, and how tall a person on it may be (metres). Their height is the scale
# their model is shown at (scripts/tools/cast.py), so the mesh and its clips stay as they are
STANDS = {"male": 1.81, "female": 1.767}
HEIGHTS = {"male": (1.62, 1.98), "female": (1.48, 1.84)}

# file id -> (pack, model, refit, skeleton): refit moves a model whose rest skeleton differs onto the locked one. That
# also puts one body's clothes on the other (the men's loose tunic on her).
FILES = {
    "body": ("quaternius_base", "Base Characters/Godot - UE/Superhero_Male_FullBody.gltf", True, "male"),
    "ranger": ("quaternius_outfits", f"{_LEGACY}/Male_Ranger.gltf", False, "male"),
    "peasant": ("quaternius_outfits", f"{_LEGACY}/Male_Peasant.gltf", False, "male"),
    "hair_parted": ("quaternius_base", f"{_HAIR}/Hair_SimpleParted.gltf", False, "male"),
    "hair_buzzed": ("quaternius_base", f"{_HAIR}/Hair_Buzzed.gltf", False, "male"),
    "hair_beard": ("quaternius_base", f"{_HAIR}/Hair_Beard.gltf", False, "male"),
    "hair_long": ("quaternius_base", f"{_HAIR}/Hair_Long.gltf", True, "male"),
    "f_body": ("quaternius_base", "Base Characters/Godot - UE/Superhero_Female_FullBody.gltf", False, "female"),
    "f_ranger": ("quaternius_outfits", f"{_LEGACY}/Female_Ranger.gltf", False, "female"),
    "f_peasant": ("quaternius_outfits", f"{_LEGACY}/Female_Peasant.gltf", False, "female"),
    "f_loose": ("quaternius_outfits", f"{_LEGACY}/Male_Peasant.gltf", True, "female"),
    "f_hair_long": ("quaternius_base", f"{_HAIR}/Hair_Long.gltf", False, "female"),
    "f_hair_buns": ("quaternius_base", f"{_HAIR}/Hair_Buns.gltf", False, "female"),
    "f_hair_buzzed": ("quaternius_base", f"{_HAIR}/Hair_BuzzedFemale.gltf", False, "female"),
}
TEXTURES = {
    "head": ("quaternius_base", f"{_SKIN}/T_Superhero_Male_Dark.png"),
    "hands": ("quaternius_outfits", "Textures/Base/T_Regular_Male_Dark_BaseColor.png"),
    "hair": ("quaternius_base", f"{_SKIN}/T_Hair_1_BaseColor.png"),
    "f_head": ("quaternius_base", f"{_SKIN}/T_Superhero_Female_Dark_BaseColor.png"),
    "f_hands": ("quaternius_outfits", "Textures/Base/T_Regular_Female_Dark_BaseColor.png"),
    "f_hair": ("quaternius_base", f"{_SKIN}/T_Hair_2_BaseColor.png"),
    "eyes": ("quaternius_base", f"{_SKIN}/T_Eye_Brown.png"),
    "ranger": ("quaternius_outfits", "Textures/Ranger/T_Ranger_BaseColor.png"),
    "peasant": ("quaternius_outfits", "Textures/Peasant/T_Peasant_BaseColor.png"),
}

# What a brief may set on a garment made by script, beside its dyes, if the part `takes` it. 0 is the garment as designed.
SETTINGS = {
    "length": (-1, 1, "short .. long: a robe from knee to ankle, an apron from mid-thigh to mid-shin"),
    "width": (-1, 1, "narrow .. full"),
    "folds": (-1, 1, "few, shallow folds .. many, deep ones"),
    "wear": (0, 1, "new, clean hem .. torn, frayed and muddy"),  # 0.5 without
    "flour": (0, 1, "none .. thick on the chest, the lap and where the hands are wiped"),  # 0 without
}
PATCHES = ("back_left", "back_right", "front_left", "front_right", "left", "right")  # their own left and right
GARMENT_DYES = {"cloth": "oak", "mantle": "peat", "cord": "oak"}  # what a garment made by script is without the brief's
SHAPE_TAKES = ("length", "width", "folds", "wear", "loose")
ROBE_TAKES = (*SHAPE_TAKES, "patches", "stitched", "mantle", "cord")
APRON_TAKES = (*SHAPE_TAKES, "flour", "bib", "cord")
CLOAK_TAKES = ("length", "width", "folds", "wear")
SIDES = {"belt_pouch": "right", "herb_bundles": "left"}  # the hip each thing at the belt hangs on without a `side`

# kind: skin, hair and eyes are painted as themselves; soft is cloth (its stretch is measured); hard is leather and
# metal. made: the script that generates the part instead of a pack file, over the parts it `needs`; its stretch is held to
# the artist's garment it's worn `instead_of`. main: the area the pack paints most of a garment as, when it isn't cloth. importance: texture density against the other parts. grows: how its strands run (GROWTH in hair.py). material: only the faces using it.
PARTS = {
    "head": dict(file="body", meshes=["SuperHero_Male"], kind="skin", texture="head", importance=1.7, shape="head_on_neck"),
    "hands": dict(file="ranger", meshes=["Male_Ranger_Arms"], material="MI_Regular", kind="skin", texture="hands", importance=0.9),
    "brows": dict(file="body", meshes=["Eyebrows"], kind="hair", texture="hair", importance=0.7),
    "eyes": dict(file="body", meshes=["Eyes"], kind="eyes", texture="eyes", importance=1.7),
    "hair_parted": dict(file="hair_parted", meshes=["Hair_SimpleParted"], kind="hair", texture="hair", importance=0.8, grows="parted"),
    "hair_parted_mirrored": dict(file="hair_parted", meshes=["Hair_SimpleParted"], kind="hair", texture="hair", importance=0.8,
                                 grows="parted", mirrored=True),
    "hair_buzzed": dict(file="hair_buzzed", meshes=["Hair_Buzzed"], kind="hair", texture="hair", importance=0.8, grows="buzzed"),
    "hair_long": dict(file="hair_long", meshes=["Hair_Long"], kind="hair", texture="f_hair", importance=0.8, grows="long"),
    "beard": dict(file="hair_beard", meshes=["Hair_Beard"], kind="hair", texture="hair", importance=0.8, grows="beard"),
    "ranger_vest": dict(file="ranger", meshes=["Male_Ranger_Body"], kind="soft", texture="ranger"),
    "ranger_sleeves": dict(file="ranger", meshes=["Male_Ranger_Arms"], material="MI_Ranger", kind="soft", texture="ranger",
                           shape="under_vest"),
    "ranger_collar": dict(file="ranger", meshes=["Male_Ranger_Head_Hood"], kind="soft", texture="ranger", shape="collar"),
    "ranger_hood": dict(file="ranger", meshes=["Male_Ranger_Head_Hood"], kind="soft", texture="ranger"),
    "ranger_belts": dict(file="ranger", meshes=["Male_Ranger_Body_Belt_1", "Male_Ranger_Body_Belt_2"], kind="hard", texture="ranger"),
    "ranger_trousers": dict(file="ranger", meshes=["Male_Ranger_Legs"], kind="soft", texture="ranger"),
    "ranger_boots": dict(file="ranger", meshes=["Male_Ranger_Feet_Boots"], kind="hard", texture="ranger"),
    "ranger_bracers": dict(file="ranger", meshes=["Male_Ranger_Arms_Bracer"], kind="hard", texture="ranger"),
    "ranger_pauldron": dict(file="ranger", meshes=["Male_Ranger_Acc_Pauldron"], kind="hard", texture="ranger", rigid=True),
    "peasant_tunic": dict(file="peasant", meshes=["Male_Peasant_Body"], kind="soft", texture="peasant"),
    "peasant_cuffs": dict(file="peasant", meshes=["Male_Peasant_Arms"], material="MI_Peasant", kind="soft", texture="peasant",
                          main="leather"),
    "bare_arms": dict(file="peasant", meshes=["Male_Peasant_Arms"], material="MI_Regular", kind="skin", texture="hands", importance=0.7),
    "peasant_trousers": dict(file="peasant", meshes=["Male_Peasant_Legs"], kind="soft", texture="peasant", main="leather"),
    "peasant_boots": dict(file="peasant", meshes=["Male_Peasant_Feet"], kind="hard", texture="peasant"),
    # For the hero's gear (scripts/gear/), not a person's brief: his body below the neck, and the loose tunic's belt by itself
    "bare_body": dict(file="body", meshes=["SuperHero_Male"], kind="skin", texture="head", importance=0.55, gear_only=True),
    "belt": dict(file="peasant", meshes=["Male_Peasant_Body"], kind="hard", texture="peasant", gear_only=True),
    # The female skeleton's parts
    "f_head": dict(file="f_body", meshes=["Superhero_Female"], kind="skin", texture="f_head", importance=2.2, shape="head_on_neck"),
    "f_hands": dict(file="f_ranger", meshes=["Female_Ranger_Arms"], material="MI_Regular", kind="skin", texture="f_hands", importance=0.9),
    "f_brows": dict(file="f_body", meshes=["Eyebrows"], kind="hair", texture="f_hair", importance=0.7, shape="no_lashes"),
    "f_eyes": dict(file="f_body", meshes=["Eyes"], kind="eyes", texture="eyes", importance=1.7),
    "f_hair_long": dict(file="f_hair_long", meshes=["Hair_Long"], kind="hair", texture="f_hair", importance=0.8, grows="long"),
    "f_hair_up": dict(file="f_hair_buns", meshes=["Hair_Buns"], kind="hair", texture="f_hair", importance=0.8, grows="up", shape="no_buns"),
    "f_hair_buns": dict(file="f_hair_buns", meshes=["Hair_Buns"], kind="hair", texture="f_hair", importance=0.8, grows="up"),
    "f_hair_buzzed": dict(file="f_hair_buzzed", meshes=["Hair_BuzzedFemale"], kind="hair", texture="hair", importance=0.8, grows="buzzed"),
    "f_hood": dict(file="f_ranger", meshes=["Female_Ranger_Head_Hood"], kind="soft", texture="ranger"),
    "f_sleeves": dict(file="f_ranger", meshes=["Female_Ranger_Arms"], material="MI_Ranger", kind="soft", texture="ranger"),
    "f_loose_tunic": dict(file="f_loose", meshes=["Male_Peasant_Body"], kind="soft", texture="peasant"),
    "f_loose_trousers": dict(file="f_loose", meshes=["Male_Peasant_Legs"], kind="soft", texture="peasant", main="leather"),
    "f_boots": dict(file="f_peasant", meshes=["Female_Peasant_Feet"], kind="hard", texture="peasant"),
    # Hair of our own shape, for a style the packs don't have (own_hair.py)
    "hair": dict(made="own_hair", body="male", kind="hair", needs=("head",), importance=4.5),
    "f_hair": dict(made="own_hair", body="female", kind="hair", needs=("f_head",), importance=4.5),
    # Generated (cloth.py): listed last in a brief, in the order they're put on
    "f_wool_sleeves": dict(made="wool_sleeves", body="female", kind="soft", needs=("f_sleeves",), instead_of="f_sleeves"),
    "f_robe": dict(made="robe", body="female", kind="soft", instead_of="f_loose_tunic", takes=ROBE_TAKES,
                   needs=("f_loose_tunic", "f_loose_trousers", "f_boots", "f_sleeves")),
    "wool_sleeves": dict(made="wool_sleeves", body="male", kind="soft", needs=("ranger_sleeves",), instead_of="ranger_sleeves"),
    "robe": dict(made="robe", body="male", kind="soft", instead_of="peasant_tunic", takes=ROBE_TAKES,
                 needs=("peasant_tunic", "peasant_trousers", "peasant_boots", "ranger_sleeves")),
    "f_apron": dict(made="apron", body="female", kind="soft", instead_of="f_loose_tunic", takes=APRON_TAKES,
                    needs=("f_loose_tunic", "f_loose_trousers", "f_boots")),
    "apron": dict(made="apron", body="male", kind="soft", instead_of="peasant_tunic", takes=APRON_TAKES,
                  needs=("peasant_tunic", "peasant_trousers", "peasant_boots")),
    "f_cloak": dict(made="cloak", body="female", kind="soft", instead_of="f_loose_tunic", takes=CLOAK_TAKES,
                    needs=("f_loose_tunic", "f_loose_trousers", "f_boots")),
    "cloak": dict(made="cloak", body="male", kind="soft", instead_of="peasant_tunic", takes=CLOAK_TAKES,
                  needs=("peasant_tunic", "peasant_trousers", "peasant_boots")),
    **{f"{pre}{thing}": dict(made="belt_goods", body=body, kind="hard", rigid=True, takes=("side", "cord"), needs=needs)
       for pre, body, needs in (("f_", "female", ("f_loose_tunic", "f_loose_trousers")), ("", "male", ("peasant_tunic", "peasant_trousers")))
       for thing in SIDES},
}
ROBES = ("f_robe", "robe")

# sRGB, aimed at concept A (dark, worn, earthy)
DYES = {
    "teal": (0.105, 0.155, 0.172),
    "leather": (0.175, 0.125, 0.115),
    "olive": (0.165, 0.155, 0.13),
    "iron": (0.17, 0.17, 0.185),
    "dark_hair": (0.115, 0.108, 0.112),
    # Hessane: Peat Black and Barrow Oak, as worn cloth
    "peat": (0.19, 0.168, 0.152),
    "oak": (0.31, 0.24, 0.18),
    "linen": (0.40, 0.36, 0.29),  # Old Bone, unwashed
    "wool": (0.32, 0.285, 0.26),  # undyed, greyer than the linen
    "grey_hair": (0.37, 0.36, 0.34),
    "brown_hair": (0.165, 0.125, 0.10),
    "red_hair": (0.185, 0.118, 0.092),
    "fair_hair": (0.32, 0.265, 0.20),
}
LINEN_UNTIL = 0.7  # the age from which nobody wears it
DYE_KEYS = ("cloth", "leather", "metal", "short_sleeve", "skirt", "mantle", "cord", "dye")
FLAGS = ("quilt", "stubble", "stitched", "bib", "loose", "strapless")  # strapless: the straps painted on a vest become its cloth
GROWN = ("hair", "f_hair")  # these also take a `style` and a `way` of making it
HAIR_STYLES, HAIR_WAYS = ("swept", "pinned", "swept_over", "framed_thick"), ("locks", "broad2")
PART_KEYS = ("part", "keep", *DYE_KEYS, *FLAGS)
KIT_ONLY = (*SETTINGS, "patches", "stitched", "bib", "loose", "cord", "side")  # keys only a garment made by script has


def dye_order(name, area):
    """The dyes tried, in order, for one painted area (cloth, leather, metal) of a part. An area with no dye of its own takes
    the next one, so none of the pack's colours are left (its buckles are greenish enough to read as cloth on the boots)."""
    if PARTS[name].get("main") == area:
        return ("cloth", "leather", "metal")
    if area == "metal" and PARTS[name]["texture"] == "peasant":  # its pale cloth is grey enough to count as metal
        return ("cloth", "leather", "metal")
    return {
        "cloth": ("cloth", "metal", "leather"),
        "leather": ("leather", "cloth", "metal"),
        "metal": ("metal", "leather", "cloth"),
    }[area]


def body_of(skeleton):
    """male or female, from a brief's `skeleton` path; None when it's no locked one."""
    return next((k for k, path in SKELETONS.items() if path == skeleton), None)


def body_fit(name):
    """The body a part fits."""
    return PARTS[name].get("body") or FILES[PARTS[name]["file"]][3]


def in_range(value, low, high):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and low <= value <= high


def person_errors(face, build, parts):
    """What's wrong with a brief's `face` and `build` (None when it has none), in words."""
    errors = [] if build is None or in_range(build, -1, 1) else [f"build must be from -1 (lean) to 1 (heavy) (got {build!r})"]
    if face is None:
        return errors
    if not isinstance(face, dict):
        return errors + ["'face' must be a {setting: value} mapping"]
    if not any(p.get("part") in HEADS for p in parts or [] if isinstance(p, dict)):
        errors.append("'face' needs a head in 'parts'")
    for name, value in face.items():
        if name in FACE_SHAPES:
            errors += [] if in_range(value, -1, 1) else [f"face {name} must be from -1 to 1: {FACE_SHAPES[name]} (got {value!r})"]
        elif name == "head":
            errors += [] if value in KINDS else [f"face head {value!r} isn't one of {sorted(KINDS)}"]
        elif name == "eyeshadow":
            errors += [] if isinstance(value, bool) else [f"face eyeshadow must be true or false (got {value!r})"]
        elif name == "age":
            errors += [] if in_range(value, 0, 1) else [f"face age must be from 0 (young) to 1 (very old) (got {value!r})"]
        elif name == "skin":
            errors += [] if value in SKINS else [f"face skin {value!r} isn't one of {sorted(SKINS)}"]
        elif name == "eye_color":
            errors += [] if value in EYES else [f"face eye_color {value!r} isn't one of {sorted(EYES)}"]
        elif name == "scar":
            errors += [] if value in SCARS else [f"face scar {value!r} isn't one of {list(SCARS)}"]
        else:
            errors.append(f"face setting {name!r} isn't one of {['head', *FACE_SHAPES, 'age', 'skin', 'eye_color', 'scar', 'eyeshadow']}")
    return errors


def linen_errors(face, parts):
    """Linen is for the living (art bible -> Faction color groupings): never on the old or the hooded."""
    parts = [p for p in parts or [] if isinstance(p, dict)]
    age = face.get("age", 0) if isinstance(face, dict) else 0
    old = in_range(age, LINEN_UNTIL, 1)
    if not (old or any("hood" in str(p.get("part")) for p in parts)):
        return []
    return [f"{p.get('part')}: no linen on the old or the hooded: a pale shape reads as a skeleton from a distance (use peat, oak or olive)"
            for p in parts if "linen" in [p.get(k) for k in DYE_KEYS]]


def height_errors(height, skeleton):
    low, high = HEIGHTS.get(body_of(skeleton), (1.48, 1.98))
    return [] if in_range(height, low, high) else [f"height must be from {low} to {high}, in metres (got {height!r})"]


def garment_errors(p):
    """What's wrong with the settings of one part, in words: what a script-made garment takes, and between which limits."""
    name, takes = p.get("part"), PARTS.get(p.get("part"), {}).get("takes", ())
    errors = [f"{name}: takes no {k!r}" + (f" (it takes {', '.join(takes)})" if takes else ": only clothes made by script do")
              for k in KIT_ONLY if k in p and k not in takes]
    for k, (low, high, what) in SETTINGS.items():
        if k in p and k in takes and not in_range(p[k], low, high):
            errors.append(f"{name}: {k} must be from {low} to {high}: {what} (got {p[k]!r})")
    if "patches" in p and "patches" in takes:
        spots = p["patches"]
        if not isinstance(spots, list):
            return errors + [f"{name}: patches must be a list such as [back_left, right], of {list(PATCHES)} (got {spots!r})"]
        errors += [f"{name}: patch {s!r} isn't one of {list(PATCHES)}" for s in spots if s not in PATCHES]
        errors += [f"{name}: patch {s!r} is listed twice" for s in PATCHES if spots.count(s) > 1]
    return errors


def worn_together_errors(parts):
    """Script-made things that can't be worn with each other, in words."""
    names = [str(p.get("part")).removeprefix("f_") for p in parts]
    errors = [f"cloak: not with a {n}: it's laid over the tunic and closes round the neck" for n in ("robe", "ranger_hood", "hood")
              if "cloak" in names and n in names]
    if "cloak" in names and "hair_long" in names:
        errors.append("cloak: not with hair_long: it hangs down the back, and the cloak isn't fitted over it. Try hair pinned up or short")
    sides = {n: p.get("side", SIDES[n]) for n, p in zip(names, parts) if n in SIDES}
    errors += [f"{n}: side must be left or right (got {side!r})" for n, side in sides.items() if side not in ("left", "right")]
    if len(sides) > 1 and len(set(sides.values())) == 1:
        errors.append(f"{' and '.join(sides)} hang on the same side: give one of them the other `side`")
    return errors


def part_errors(parts, skeleton, gear=False):
    """What's wrong with a brief's `parts` for its `skeleton` (a path), in words. `gear`: it's a piece of the hero's gear."""
    if not (isinstance(parts, list) and parts and all(isinstance(p, dict) for p in parts)):
        return ["'parts' must be a list of {part, keep, ...} mappings"]
    body = body_of(skeleton)
    errors, seen = [] if body else [f"skeleton {skeleton!r} isn't one of {sorted(SKELETONS.values())}"], set()
    for p in parts:
        name = p.get("part")
        if name not in PARTS:
            errors.append(f"part {name!r} isn't in scripts/shared_body/catalog.py")
        elif PARTS[name].get("gear_only") and not gear:
            errors.append(f"part {name!r} is for the hero's gear (scripts/gear/) only")
        elif body and body_fit(name) != body:
            errors.append(f"part {name!r} doesn't fit the {body} skeleton")
        if name in seen:
            errors.append(f"part {name!r} is listed twice")
        errors += [f"{name}: list {n!r} before it" for n in PARTS.get(name, {}).get("needs", ()) if n not in seen]
        seen.add(name)
        grown = {"style": HAIR_STYLES, "way": HAIR_WAYS} if name in GROWN else {}
        errors += [f"{name}: {k} {p.get(k)!r} isn't one of {list(known)}" for k, known in grown.items() if p.get(k) not in known]
        errors += [f"{name}: unknown key {k!r}" for k in sorted(set(p) - set(PART_KEYS) - set(KIT_ONLY) - set(grown) - {"aged"})]
        errors += garment_errors(p)
        if "aged" in p:
            errors.append(f"{name}: 'aged' is now the brief's own line `face: {{age: 1}}`")
        keep = p.get("keep", 1.0)
        if isinstance(keep, bool) or not isinstance(keep, (int, float)) or not 0 < keep <= 1:
            errors.append(f"{name}: keep must be a share from 0 to 1 (got {keep!r})")
        errors += [f"{name}: {k} dye {p[k]!r} isn't one of {sorted(DYES)}" for k in DYE_KEYS if k in p and p[k] not in DYES]
        errors += [f"{name}: {k} must be true or false" for k in FLAGS if k in p and not isinstance(p[k], bool)]
    errors += worn_together_errors(parts)
    if "f_hair_buns" in seen and any("hood" in str(n) for n in seen):
        errors.append("f_hair_buns: the buns stick out through a hood; use f_hair_up, the same style without them")
    return errors


def files_used(parts):
    """The pack files these parts are built from: [(pack, path in the pack)], models and textures."""
    used = []
    for p in parts:
        spec = PARTS[p["part"]]
        if "made" in spec:
            continue
        used += [FILES[spec["file"]][:2], TEXTURES[spec["texture"]]]
    return sorted(set(used))
