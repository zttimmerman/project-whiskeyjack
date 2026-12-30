"""Swappable gear trial: the pieces, what each hides, and what may be worn together. Pure Python; build_gear.py builds
them, gear_rig.gd wears them (it reads these rules from the pieces.json written beside the meshes).

How it works: the body is one nude figure cut into regions. A piece switches off the regions it covers, whole, and is
fitted to the body and to four shared lines (neck, belt, waistband, wrist), never to another piece. So a new piece is
checked against the lines, and the number of combinations doesn't grow the work.
"""
from itertools import product

REGIONS = ("head", "hair", "neck", "torso", "upper_arms", "forearms", "hands", "fingers", "legs", "feet")
SLOTS = ("chest", "legs", "boots", "belt", "gloves")

# hides: body regions switched off. fills: space outside the body that only one piece at a time may take.
# parts: as a brief's (scripts/shared_body/catalog.py). triangles: with `shows`, the skin only this piece leaves bare,
# what its slot may cost. texture: its own albedo's side, in pixels.
PIECES = {
    "gambeson": dict(slot="chest", hides=("neck", "torso", "upper_arms", "forearms", "hands"), fills=(), triangles=5850, texture=1024, parts=[
        dict(part="ranger_sleeves", keep=0.85, cloth="olive", leather="leather", short_sleeve="teal"),
        dict(part="ranger_vest", keep=0.85, cloth="teal", leather="leather", metal="iron", quilt=True, skirt="teal", mantle="leather"),
        dict(part="ranger_collar", keep=0.8, cloth="leather", leather="leather"),
        dict(part="ranger_pauldron", keep=0.38, cloth="iron", leather="leather", metal="iron")]),
    "tunic": dict(slot="chest", hides=("torso", "upper_arms"), fills=("forearm",), triangles=4300, texture=1024, parts=[
        dict(part="peasant_tunic", cloth="peat", leather="leather", metal="peat"),
        dict(part="peasant_cuffs", keep=0.7, cloth="leather", leather="leather")]),
    "trousers": dict(slot="legs", hides=("legs",), fills=(), triangles=1100, texture=512, parts=[
        dict(part="ranger_trousers", cloth="olive")]),
    "greaves": dict(slot="boots", hides=("feet",), fills=(), triangles=2100, texture=512, parts=[
        dict(part="ranger_boots", keep=0.28, leather="leather", metal="iron")]),
    "low_boots": dict(slot="boots", hides=("feet",), fills=(), triangles=2100, texture=512, parts=[
        dict(part="peasant_boots", keep=0.8, cloth="leather", leather="leather", metal="iron")]),
    "belt": dict(slot="belt", hides=(), fills=(), triangles=700, texture=256, parts=[
        dict(part="belt", keep=0.5, cloth="leather", leather="leather", metal="iron")]),
    "bracers": dict(slot="gloves", hides=(), fills=("forearm",), triangles=930, texture=256, parts=[
        dict(part="ranger_bracers", keep=0.3, leather="iron", metal="iron")]),
}
OUTFITS = {
    "gambeson_greaves": ["gambeson", "trousers", "greaves", "belt", "bracers"],
    "gambeson_low_boots": ["gambeson", "trousers", "low_boots", "belt", "bracers"],
    "tunic_greaves": ["tunic", "trousers", "greaves", "belt"],
    "tunic_low_boots": ["tunic", "trousers", "low_boots", "belt"],
}


def errors(worn):
    """Why these can't be worn together, in words."""
    out, slots, spaces = [], {}, {}
    for name in worn:
        piece = PIECES[name]
        out += [f"{name} and {slots[piece['slot']]} both go in the {piece['slot']} slot"] if piece["slot"] in slots else []
        out += [f"{name} and {spaces[s]} both go round the {s}" for s in piece["fills"] if s in spaces]
        slots[piece["slot"]] = name
        spaces.update({s: name for s in piece["fills"]})
    if "belt" in slots and "chest" not in slots:
        out.append("a belt needs a chest piece under it")
    return out


def bare(worn):
    """The body regions that show."""
    return set(REGIONS) - {r for name in worn for r in PIECES[name]["hides"]}


def allowed():
    """Every set that may be worn, empty slots included."""
    choices = [[None] + [n for n, p in PIECES.items() if p["slot"] == slot] for slot in SLOTS]
    sets = ([n for n in pick if n] for pick in product(*choices))
    return [worn for worn in sets if not errors(worn)]
