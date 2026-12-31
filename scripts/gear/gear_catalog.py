"""The hero's gear: what each piece hides, what may be worn together, and what every outfit must measure. Pure Python.

How it works: his body is one nude figure cut into regions (hero_body). A piece switches off the regions it covers, whole,
and is fitted to the body and to shared lines (neck, belt, waistband, knee, elbow; build_gear.py), never to another piece.
So a new piece is checked against the lines, and the number of combinations doesn't grow the work.

A piece is a brief with `source: gear` (assets/briefs/gear_*.yaml). The game reads two files:
- data/gear/slots.json   the slots, and which slot needs which (Inventory.gd too); edited by hand
- data/gear/pending.json limits an outfit is known to miss, as in the replay scenarios: it may not get worse (not read by the game)
- data/gear/pieces.json  every piece's slot, the regions it hides and the stand-ins it shows; written by scripts/pipeline.py from the briefs
"""
import json
import sys
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "shared_body"))
import catalog  # noqa: E402

sys.path.remove(str(ROOT / "scripts" / "shared_body"))  # as pipeline.py: its build.py mustn't shadow another

PIECES = ROOT / "data" / "gear" / "pieces.json"
OUTFITS = ROOT / "assets" / "manifests" / "gear_outfits.json"  # what check_gear.py measured
PENDING = ROOT / "data" / "gear" / "pending.json"  # known misses of the limits, each with its backlog item; edited by hand
BODY = "hero_body"  # its brief's slot is `body`
_RULES = json.loads((ROOT / "data" / "gear" / "slots.json").read_text())
SLOTS, NEEDS = _RULES["slots"], _RULES["needs"]
WORN_SLOTS = [s for s in SLOTS if s != "weapon"]  # a weapon is held, not worn
# A version of a region that a piece can show in its place (the brief's `shows`): a neck slim enough for a standing collar
STAND_INS = {"collar_neck": "neck"}
REGIONS = ("head", "hair", "neck", "throat", "torso", "upper_arms", "forearms", "hands", "fingers", "legs", "feet")
# Shares of him that may show what's under his clothes, in percent of his pixels (check_gear.py): no more than on the
# one-mesh hero the user approved, plus what a different sampling of the same thing gives
SAMPLING = 0.1


def load_pieces():
    return json.loads(PIECES.read_text()) if PIECES.exists() else {}


def pieces_from(briefs):
    """What pieces.json holds, from the briefs with `source: gear`."""
    return {b["asset_id"]: {"slot": b["slot"], "hides": b["hides"], "shows": b.get("shows", [])} for b in sorted(briefs, key=lambda b: b["asset_id"]) if b["slot"] != "body"}


def errors(worn, pieces):
    """Why these can't be worn together, in words. The game's own rule is Inventory.gd's, from the same slots.json."""
    out, slots = [], {}
    for name in worn:
        slot = pieces[name]["slot"]
        out += [f"{name} and {slots[slot]} both go in the {slot} slot"] if slot in slots else []
        slots[slot] = name
    return out + [f"the {slot} slot needs a {need} piece under it" for slot, need in NEEDS.items() if slot in slots and need not in slots]


def bare(worn, pieces):
    """The body regions that show, stand-ins included."""
    return set(REGIONS) - {r for name in worn for r in pieces[name]["hides"]} | {r for name in worn for r in pieces[name].get("shows", [])}


def allowed(pieces):
    """Every set that may be worn, empty slots included."""
    choices = [[None] + [n for n, p in pieces.items() if p["slot"] == slot] for slot in WORN_SLOTS]
    sets = ([n for n in pick if n] for pick in product(*choices))
    return [worn for worn in sets if not errors(worn, pieces)]


def full_outfits(pieces):
    """The sets with a piece in every slot that has one: what gets measured and photographed."""
    most = len({p["slot"] for p in pieces.values()})
    return [worn for worn in allowed(pieces) if len(worn) == most]


def outfit_name(worn):
    return "+".join(n.removeprefix("gear_") for n in worn)


def triangles(worn, pieces, counts):
    """`counts`: {piece: triangles} and, for the body, {region: triangles}."""
    return sum(counts[n] for n in worn) + sum(counts[BODY][r] for r in bare(worn, pieces))


def brief_errors(b):
    """What's wrong with a gear brief, in words (scripts/pipeline.py checks what every brief has)."""
    out = catalog.part_errors(b.get("parts"), b.get("skeleton"), gear=True)
    slot, hides = b.get("slot"), b.get("hides")
    if slot not in (*WORN_SLOTS, "body"):
        out.append(f"slot {slot!r} isn't one of {WORN_SLOTS} (data/gear/slots.json)")
    if not isinstance(hides, list) or [r for r in hides if r not in REGIONS]:
        out.append(f"hides must be a list of the body regions the piece covers, of {list(REGIONS)} (got {hides!r})")
    for r in b.get("shows", []):
        if r not in STAND_INS:
            out.append(f"shows {r!r} isn't one of {list(STAND_INS)}")
        elif STAND_INS[r] not in (hides or []):
            out.append(f"shows {r}, which stands in for his {STAND_INS[r]}: hide that too")
    if slot == "body":
        out += catalog.person_errors(b.get("face"), None, b.get("parts"))
        if not isinstance(b.get("outfit_triangle_budget"), int):
            out.append("missing 'outfit_triangle_budget' (the dressed hero, from docs/art-bible.md)")
    if b.get("type") != "character":
        out.append("gear is type: character (it's bound to the skeleton)")
    out += [f"missing '{k}' (a file under res://)" for k in ("skeleton", "bone_map", "socket_map", "library") if not isinstance(b.get(k), str)]
    if not b.get("animations"):
        out.append("missing 'animations' (the clips its stretch and clipping are held to)")
    return out


def load_pending():
    return json.loads(PENDING.read_text())["outfits"] if PENDING.exists() else {}


def outfit_errors(report, pieces, stretch_limit, triangle_limit, pending=None):
    """Why a measured set of outfits may not ship. `report`: gear_outfits.json; `pending`: {outfit: {clip: {kind: percent}}}."""
    out, today = [], report["today"]
    for worn in full_outfits(pieces):
        name = outfit_name(worn)
        measured = report["outfits"].get(name)
        if measured is None:
            out.append(f"{name}: never measured; run python3 scripts/gear/gear.py check")
            continue
        for clip, limit in today.items():
            found = measured[clip]
            if found["stretch"] > stretch_limit:
                out.append(f"{name}: stretch in {clip} is {found['stretch']} times the artist's, over {stretch_limit}")
            for kind in ("skin", "cloth", "inside"):
                known = (pending or {}).get(name, {}).get(clip, {}).get(kind)
                if found[kind] <= limit[kind] + SAMPLING:
                    out += [f"{name}: {kind} in {clip} is inside its limit now; drop it from data/gear/pending.json"] if known else []
                elif known is None:
                    out.append(f"{name}: {kind} in {clip} is {found[kind]}% of him, over today's {limit[kind]}% + {SAMPLING}")
                elif found[kind] > known + SAMPLING:
                    out.append(f"{name}: {kind} in {clip} is {found[kind]}% of him, worse than the known miss of {known}%")
    for worn in allowed(pieces):
        count = triangles(worn, pieces, report["triangles"])
        if count > triangle_limit:
            out.append(f"{outfit_name(worn)}: {count} triangles, over the dressed hero's {triangle_limit}")
    return out
