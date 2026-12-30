#!/usr/bin/env python3
"""The people made on the shared body: their heights, and whether any two read as the same person.

    python3 scripts/tools/cast.py                the cast: who they are, their scale, and who each is nearest to
    python3 scripts/tools/cast.py <asset-id>     one person against everyone else (exit 1 when they're too alike)

Two people are compared twice, the way a player meets them: `talk`, their faces at the distance they're spoken to, and
`play`, their figures across a room. A score is the root of the summed squares of the weighted differences, so a few clear
differences count and many slight ones don't. Both must reach the limit, and so must their features (nose, mouth, eyes, brow)
by themselves: a wider face with the same nose is a sister. Colours count for little and never past
COLOURS_MOST: the same man with other hair is the same man. scripts/pipeline.py runs this before building and in CI.
"""
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "shared_body"))
import catalog  # noqa: E402

sys.path.remove(str(ROOT / "scripts" / "shared_body"))  # as pipeline.py: its build.py mustn't shadow another

TALK_MIN, PLAY_MIN, FEATURES_MIN = 1.0, 0.9, 0.35
COLOURS_MOST = 0.35

# What a full step (one unit of a setting, or another kind) is worth up close
FACE = {"length": 0.8, "jaw": 0.8, "cheeks": 0.5, "nose": 0.7, "nose_width": 0.5, "brow": 0.4, "eyes": 0.4, "lips": 0.35,
        "eye_spacing": 0.5, "forehead": 0.5, "chin": 0.7, "ears": 0.5, "nose_hook": 0.6, "mouth": 0.4, "broken_nose": 0.5, "uneven": 0.4}
HEAD = 1.0
# The features in the middle of the face. A wider or narrower head with the same ones is a sister, so these must differ by
# themselves; age, hair and beard don't make up for it
FEATURES = ("nose", "nose_width", "nose_hook", "broken_nose", "mouth", "lips", "eyes", "eye_spacing", "brow")
HAIR, BEARD, AGE = 0.7, 0.8, 1.2
# and across a room
BUILD, HEIGHT_10_CM, OUTLINE, FAR_BEARD, GARMENT, FAR_AGE, STANCE = 0.6, 0.6, 0.6, 0.5, 0.4, 0.4, 0.4
DYES = {"hair": 0.2, "top": 0.2, "legs": 0.12}
FACE_COLOURS = {"skin": 0.15, "eye_color": 0.05, "scar": 0.15}

ADVICE = {
    "head": "the kind of head (face head)",
    "hair": "the hair's style (backlog hair-styles-own when the packs have none left)", "beard": "a beard or none", "outline": "the hair's style or a hood", "build": "the build",
    "height": "the height", "garments": "the clothes' pieces, not only their dyes",
}
CLOTHES = ("tunic", "vest", "robe", "trousers", "collar", "belts", "pauldron", "cuffs", "sleeves")


def scale(brief):
    """How much bigger than its body's own height this person's model is shown."""
    return brief["height"] / catalog.STANDS[catalog.body_of(brief["skeleton"])]


def person(brief):
    names = [p["part"] for p in brief["parts"]]
    dyed = {p["part"]: next((p[k] for k in ("cloth", "dye", "leather") if k in p), None) for p in brief["parts"]}

    def dye(*words):
        return next((d for n, d in dyed.items() if any(w in n for w in words)), None)

    hair = next((n for n in names if "hair_" in n), "none").removeprefix("f_").removesuffix("_mirrored")
    hood = next((n for n in names if n.endswith("hood")), None)
    face = brief.get("face") or {}
    return {
        "body": catalog.body_of(brief["skeleton"]), "face": face, "age": face.get("age", 0),
        "beard": 1 if "beard" in names else 0.4 if any(p.get("stubble") for p in brief["parts"]) else 0,
        "hair": hair, "outline": hood or hair, "build": brief.get("build", 0), "height": brief["height"],
        "stance": brief.get("library"),
        "garments": {n.removeprefix("f_") for n in names if any(w in n for w in CLOTHES)},
        "colours": {"hair": dye("hair_", "brows"), "top": dye("robe") or dye("tunic", "vest"), "legs": dye("trousers")},
    }


def norm(values):
    return math.sqrt(sum(v * v for v in values))


def differences(a, b):
    """({what differs: how much it reads}) up close and across a room, without colours, then each one's colour share."""
    a, b = person(a), person(b)

    def face(name):
        return a["face"].get(name, 0) - b["face"].get(name, 0)

    talk = {name: weight * abs(face(name)) for name, weight in FACE.items()}
    talk["head"] = HEAD * (a["face"].get("head", "plain") != b["face"].get("head", "plain"))
    talk |= {"hair": HAIR * (a["outline"] != b["outline"]), "beard": BEARD * abs(a["beard"] - b["beard"]), "age": AGE * abs(face("age"))}
    play = {
        "build": BUILD * abs(a["build"] - b["build"]), "height": HEIGHT_10_CM * abs(a["height"] - b["height"]) / 0.1,
        "outline": OUTLINE * (a["outline"] != b["outline"]), "beard": FAR_BEARD * abs(a["beard"] - b["beard"]),
        "garments": GARMENT * min(len(a["garments"] ^ b["garments"]) / 2, 2), "age": FAR_AGE * abs(face("age")),
        "stance": STANCE * (a["stance"] != b["stance"]),
    }
    dyes = norm(w * (a["colours"][k] != b["colours"][k]) for k, w in DYES.items())
    skin = norm(w * (a["face"].get(k) != b["face"].get(k)) for k, w in FACE_COLOURS.items())
    return talk, play, min(norm((skin, DYES["hair"] * (a["colours"]["hair"] != b["colours"]["hair"]))), COLOURS_MOST), min(dyes, COLOURS_MOST)


def scores(a, b):
    """(up close, across a room): how far apart two people read. Men and women always tell apart."""
    if person(a)["body"] != person(b)["body"]:
        return math.inf, math.inf
    talk, play, near, far = differences(a, b)
    return norm((*talk.values(), near)), norm((*play.values(), far))


def features(a, b):
    """How far apart the middles of two faces are."""
    a, b = (person(x) for x in (a, b))
    if a["body"] != b["body"]:
        return math.inf
    return norm(FACE[k] * (a["face"].get(k, 0) - b["face"].get(k, 0)) for k in FEATURES)


def same_person(a, b):
    one, other = ((x.get("same_person_as") or x["asset_id"]) for x in (a, b))
    return one == other


def nearest(brief, people):
    """[(the smallest of their scores against its limit, talk, play, who)], nearest first."""
    near = []
    for other in people:
        if not same_person(brief, other):
            talk, play = scores(brief, other)
            near.append((min(talk / TALK_MIN, play / PLAY_MIN, features(brief, other) / FEATURES_MIN), talk, play, other))
    return sorted(near, key=lambda n: (n[0], n[3]["asset_id"]))


def advice(shares, weights):
    """The features that would tell them apart soonest: heavy ones on which they hardly differ."""
    room = sorted(weights, key=lambda k: shares.get(k, 0) - weights[k])
    return ", ".join(ADVICE.get(k, f"face {k}") for k in room[:4])


def errors(brief, people):
    """Why this person would be taken for someone else in the cast: the nearest one, and what to change."""
    near = nearest(brief, people)
    if not near or near[0][0] >= 1:
        return []
    _, talk, play, other = near[0]
    up_close, across, _, _ = differences(brief, other)
    who, out = f"{brief['asset_id']} reads as {other['asset_id']}", []
    if talk < TALK_MIN:
        weights = {"beard": BEARD, "hair": HAIR, "head": HEAD, **FACE}
        if person(brief)["body"] == "female":
            del weights["beard"]
        out.append(f"{who} up close ({talk:.2f}, needs {TALK_MIN}). Most to gain: {advice(up_close, weights)}")
    if features(brief, other) < FEATURES_MIN:
        most = advice({k: v for k, v in up_close.items() if k in FEATURES}, {k: FACE[k] for k in FEATURES})
        out.append(f"{who} in their features, whatever the outline ({features(brief, other):.2f}, needs {FEATURES_MIN}). Most to gain: {most}")
    if play < PLAY_MIN:
        weights = {"build": 2 * BUILD, "height": 2 * HEIGHT_10_CM, "outline": OUTLINE, "garments": 2 * GARMENT}
        out.append(f"{who} across a room ({play:.2f}, needs {PLAY_MIN}). Most to gain: {advice(across, weights)}")
    return out


def committed():
    sys.path.insert(0, str(ROOT / "scripts"))
    import pipeline  # here, because it imports this file

    briefs = [pipeline.load_brief(p.stem) for p in sorted(pipeline.BRIEFS.glob("*.yaml"))]
    return [b for b in briefs if pipeline.is_shared_body(b)]


def sizes_in_scene(text, asset_id):
    """The upright scale of every place a scene shows this character's mesh."""
    ids = re.findall(rf'^\[ext_resource [^\n]*path="res://assets/meshes/{re.escape(asset_id)}\.glb"[^\n]* id="([^"]+)"', text, re.M)
    sizes = []
    for block in re.split(r"^(?=\[)", text, flags=re.M):
        if any(f'instance=ExtResource("{i}")' in block.split("\n")[0] for i in ids):
            m = re.search(r"^transform = Transform3D\(([^)]*)\)", block, re.M)
            sizes.append(math.hypot(*[float(m.group(1).split(",")[k]) for k in (1, 4, 7)]) if m else 1.0)
    return sizes


def scene_errors(brief):
    """Scenes that show this person at another height than their brief's."""
    out = []
    for path in sorted((ROOT / "scenes").rglob("*.tscn")):
        for size in sizes_in_scene(path.read_text(), brief["asset_id"]):
            if abs(size - scale(brief)) > 0.005:
                out.append(f"{path.relative_to(ROOT)} shows {brief['asset_id']} at scale {size:.3f}, but their height of "
                           f"{brief['height']} m is {scale(brief):.3f}")
    return out


def main():
    people = committed()
    chosen = [b for b in people if b["asset_id"] in sys.argv[1:]] if sys.argv[1:] else people
    if not chosen:
        sys.exit(f"nobody called {sys.argv[1:]}: {[b['asset_id'] for b in people]}")
    failed = False
    print(f"{'':24}{'height':>7}{'scale':>7}  nearest (up close, needs {TALK_MIN}; across a room, needs {PLAY_MIN}; features, needs {FEATURES_MIN})")
    for b in chosen:
        near = nearest(b, people)
        who = f"{near[0][3]['asset_id']} ({near[0][1]:.2f}, {near[0][2]:.2f}, {features(b, near[0][3]):.2f})" if near and near[0][0] < math.inf else "nobody of their sex"
        print(f"{b['asset_id']:24}{b['height']:7.2f}{scale(b):7.3f}  {who}")
        for e in errors(b, people):
            failed = True
            print(f"  TOO ALIKE: {e}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
