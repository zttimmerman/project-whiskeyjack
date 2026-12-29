"""Shared body: every part a character can be assembled from, and the dyes for them. Pure Python (scripts/pipeline.py
checks briefs against it). A brief's `parts` list picks parts by name:

    - {part: ranger_vest, keep: 0.8, cloth: teal, quilt: true}

keep   share of the part's visible triangles it keeps before the whole character is scaled to the budget
cloth, leather, metal   dyes for the areas the artist painted as cloth, leather and metal
"""

PACKS = {
    "quaternius_base": ".downloads/ubc/Universal Base Characters[Standard]",
    "quaternius_outfits": ".downloads/mco/Modular Character Outfits - Fantasy[Standard]",
}
_LEGACY = "Legacy/Exports/glTF (Godot-Unreal)/Outfits"
_HAIR = "Hairstyles/Rigged to Head Bone/glTF (Godot -Unreal)"
_SKIN = "Base Characters/Textures"

# file id -> (pack, model, refit): refit moves a model whose rest skeleton differs onto the shared one
FILES = {
    "body": ("quaternius_base", "Base Characters/Godot - UE/Superhero_Male_FullBody.gltf", True),
    "ranger": ("quaternius_outfits", f"{_LEGACY}/Male_Ranger.gltf", False),
    "peasant": ("quaternius_outfits", f"{_LEGACY}/Male_Peasant.gltf", False),
    "hair_parted": ("quaternius_base", f"{_HAIR}/Hair_SimpleParted.gltf", False),
    "hair_buzzed": ("quaternius_base", f"{_HAIR}/Hair_Buzzed.gltf", False),
    "hair_beard": ("quaternius_base", f"{_HAIR}/Hair_Beard.gltf", False),
}
TEXTURES = {
    "head": ("quaternius_base", f"{_SKIN}/T_Superhero_Male_Dark.png"),
    "hands": ("quaternius_outfits", "Textures/Base/T_Regular_Male_Dark_BaseColor.png"),
    "hair": ("quaternius_base", f"{_SKIN}/T_Hair_1_BaseColor.png"),
    "eyes": ("quaternius_base", f"{_SKIN}/T_Eye_Brown.png"),
    "ranger": ("quaternius_outfits", "Textures/Ranger/T_Ranger_BaseColor.png"),
    "peasant": ("quaternius_outfits", "Textures/Peasant/T_Peasant_BaseColor.png"),
}

# kind: skin, hair and eyes are painted as themselves; soft is cloth (its stretch is measured); hard is leather and
# metal. importance: texture density against the other parts. material: only the faces using it.
PARTS = {
    "head": dict(file="body", meshes=["SuperHero_Male"], kind="skin", texture="head", importance=1.7, shape="head_on_neck"),
    "hands": dict(file="ranger", meshes=["Male_Ranger_Arms"], material="MI_Regular", kind="skin", texture="hands", importance=0.9),
    "brows": dict(file="body", meshes=["Eyebrows"], kind="hair", texture="hair", importance=0.7),
    "eyes": dict(file="body", meshes=["Eyes"], kind="eyes", texture="eyes", importance=1.7),
    "hair_parted": dict(file="hair_parted", meshes=["Hair_SimpleParted"], kind="hair", texture="hair", importance=0.8),
    "hair_buzzed": dict(file="hair_buzzed", meshes=["Hair_Buzzed"], kind="hair", texture="hair", importance=0.8),
    "beard": dict(file="hair_beard", meshes=["Hair_Beard"], kind="hair", texture="hair", importance=0.8),
    "ranger_vest": dict(file="ranger", meshes=["Male_Ranger_Body"], kind="soft", texture="ranger"),
    "ranger_sleeves": dict(file="ranger", meshes=["Male_Ranger_Arms"], material="MI_Ranger", kind="soft", texture="ranger",
                           shape="under_vest"),
    "ranger_collar": dict(file="ranger", meshes=["Male_Ranger_Head_Hood"], kind="soft", texture="ranger", shape="collar"),
    "ranger_belts": dict(file="ranger", meshes=["Male_Ranger_Body_Belt_1", "Male_Ranger_Body_Belt_2"], kind="hard", texture="ranger"),
    "ranger_trousers": dict(file="ranger", meshes=["Male_Ranger_Legs"], kind="soft", texture="ranger"),
    "ranger_boots": dict(file="ranger", meshes=["Male_Ranger_Feet_Boots"], kind="hard", texture="ranger"),
    "ranger_bracers": dict(file="ranger", meshes=["Male_Ranger_Arms_Bracer"], kind="hard", texture="ranger"),
    "ranger_pauldron": dict(file="ranger", meshes=["Male_Ranger_Acc_Pauldron"], kind="hard", texture="ranger", rigid=True),
    "peasant_tunic": dict(file="peasant", meshes=["Male_Peasant_Body"], kind="soft", texture="peasant"),
    "peasant_trousers": dict(file="peasant", meshes=["Male_Peasant_Legs"], kind="soft", texture="peasant"),
    "peasant_boots": dict(file="peasant", meshes=["Male_Peasant_Feet"], kind="hard", texture="peasant"),
}

# sRGB, aimed at concept A (dark, worn, earthy)
DYES = {
    "teal": (0.105, 0.155, 0.172),
    "leather": (0.175, 0.125, 0.115),
    "olive": (0.165, 0.155, 0.13),
    "iron": (0.17, 0.17, 0.185),
    "dark_hair": (0.115, 0.108, 0.112),
}
DYE_KEYS = ("cloth", "leather", "metal", "short_sleeve", "skirt", "mantle", "dye")
FLAGS = ("quilt", "stubble")
PART_KEYS = ("part", "keep", *DYE_KEYS, *FLAGS)


def part_errors(parts):
    """What's wrong with a brief's `parts`, in words."""
    if not (isinstance(parts, list) and parts and all(isinstance(p, dict) for p in parts)):
        return ["'parts' must be a list of {part, keep, ...} mappings"]
    errors, seen = [], set()
    for p in parts:
        name = p.get("part")
        if name not in PARTS:
            errors.append(f"part {name!r} isn't in scripts/shared_body/catalog.py")
        if name in seen:
            errors.append(f"part {name!r} is listed twice")
        seen.add(name)
        errors += [f"{name}: unknown key {k!r}" for k in sorted(set(p) - set(PART_KEYS))]
        keep = p.get("keep", 1.0)
        if isinstance(keep, bool) or not isinstance(keep, (int, float)) or not 0 < keep <= 1:
            errors.append(f"{name}: keep must be a share from 0 to 1 (got {keep!r})")
        errors += [f"{name}: {k} dye {p[k]!r} isn't one of {sorted(DYES)}" for k in DYE_KEYS if k in p and p[k] not in DYES]
        errors += [f"{name}: {k} must be true or false" for k in FLAGS if k in p and not isinstance(p[k], bool)]
    return errors


def files_used(parts):
    """The pack files these parts are built from: [(pack, path in the pack)], models and textures."""
    used = []
    for p in parts:
        spec = PARTS[p["part"]]
        used += [FILES[spec["file"]][:2], TEXTURES[spec["texture"]]]
    return sorted(set(used))
