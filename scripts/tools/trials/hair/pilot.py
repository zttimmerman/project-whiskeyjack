#!/usr/bin/env python3
"""The hair pilot (docs/backlog/hair-kit.md): the same two people with the pack's hair and with each way of making our own.

    python3 scripts/tools/trials/hair/pilot.py build [way ...] [--twice]   # .replay-out/hair/meshes/<way>_<who>.glb and its report
    python3 scripts/tools/trials/hair/pilot.py photos [way ...]            # .replay-out/hair/<way>/<shot>.png
    python3 scripts/tools/trials/hair/pilot.py clean                       # take the trial meshes out of assets/meshes

The people are the briefs in tests/fixtures/people/new/ with only their hair and brows changed; nothing here ships.
Building needs the packs in .downloads/. Photos put the meshes in assets/meshes/ for Godot to import, until `clean`.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "tools")]
import godot_timeout  # noqa: E402
import pipeline  # noqa: E402

SPECKLE = Path(__file__).with_name("speckle.py")
OUT = ROOT / ".replay-out" / "hair"
MESHES = OUT / "meshes"
PEOPLE = {"man": "test_ploughman", "woman": "herb_seller"}
STYLES = {"man": "swept", "woman": "pinned"}
BROAD = {"man": "swept_full", "woman": "framed"}  # the same people's styles, for broad locks
MASSES = {"man": "swept_over", "woman": "framed_thick"}
WAYS = ("pack", "locks", "strips", "mix", "broad", "broad2", "pack2")
NUMPY = "/Applications/Blender.app/Contents/Resources/5.0/python/bin/python3.11"
PACK_HAIR = {"man": ("hair_parted", "brows"), "woman": ("f_hair_up", "f_brows")}
OURS = {"man": "hair", "woman": "f_hair"}
HOODS = {"man": "ranger_hood", "woman": "f_hood"}


def params(way, who, hood=False):
    """The clean stage's parameters for one of them. `hood` puts one up over the hair."""
    path = ROOT / "tests" / "fixtures" / "people" / "new" / f"{PEOPLE[who]}.yaml"
    brief = pipeline.parse_brief_yaml(path.read_text(), path)
    parts = brief["parts"]
    if way == "pack2":  # the pack's hair, our paint and brows
        parts = [{**p, "way": way} if p["part"] == PACK_HAIR[who][0] else p for p in parts if p["part"] != PACK_HAIR[who][1]]
    elif way != "pack":
        dye = next(p["dye"] for p in parts if p["part"] == PACK_HAIR[who][0])
        parts = [p for p in parts if p["part"] not in PACK_HAIR[who]]
        parts.append({"part": OURS[who], "style": {"broad": BROAD, "broad2": MASSES}.get(way, STYLES)[who], "way": way, "dye": dye})
    if hood:
        parts.insert(1, {"part": HOODS[who], "cloth": "peat", "leather": "peat", "metal": "peat"})
    out = {k: brief[k] for k in ("asset_id", "skeleton", "bone_map", "texture_size", "triangle_budget", "face", "build")}
    return {**out, "parts": parts}, brief


def poses_for(who, brief):
    path = MESHES / f"poses_{who}.json"
    if not path.exists():
        godot_timeout.run([pipeline.GODOT, "--headless", "--path", ROOT, "-s", ROOT / "scripts/shared_body/dump_poses.gd", "--",
                           f"res://{brief['skeleton']}", f"res://{brief['library']}", path], "poses", "GODOT_TIMEOUT_RUN", 600, check=True,
                          capture_output=True)
    return path


def build(way, who, hood=False):
    name = f"{way}_{who}" + ("_hood" if hood else "")
    setup, brief = params(way, who, hood)
    MESHES.mkdir(parents=True, exist_ok=True)
    work = MESHES / name
    work.mkdir(exist_ok=True)
    (work / "params.json").write_text(json.dumps(setup, indent=2))
    out, report = MESHES / f"{name}.glb", work / "report.json"
    start = time.time()
    proc = godot_timeout.run([pipeline.BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-P", ROOT / "scripts/shared_body/build.py",
                              "--", "--params", work / "params.json", "--poses", poses_for(who, brief), "--output", out, "--report", report],
                             name, "BLENDER_TIMEOUT", 900, capture_output=True, text=True)
    (work / "log.txt").write_text(proc.stdout + proc.stderr)
    result = json.loads(report.read_text())
    if result["errors"]:
        raise SystemExit(f"{name}: {result['errors']} (see {work / 'log.txt'})")
    sha = hashlib.sha256(out.read_bytes()).hexdigest()
    hair = {k: v for k, v in result["parts"].items() if "hair" in k or "brows" in k}
    print(f"{name}: {result['triangle_count']} triangles, hair {hair}, {time.time() - start:.0f} s, {sha[:12]}", flush=True)
    return sha


def trial_mesh(name):
    return ROOT / "assets" / "meshes" / f"trial_hair_{name}.glb"


def clean():
    for path in (ROOT / "assets" / "meshes").glob("trial_hair_*"):
        path.unlink()


def photos(ways):
    names = [f"{way}_{who}" for way in ways for who in PEOPLE] + [p.stem for w in ways for p in MESHES.glob(f"{w}_*_hood.glb")]
    for name in names:
        subprocess.run([NUMPY, "-B", SPECKLE, "mask", MESHES / f"{name}.glb", MESHES / name / "report.json", MESHES / name / "hair.png"], check=True)
    clean()  # Godot keeps a texture's old import settings otherwise
    for name in names:
        shutil.copy(MESHES / f"{name}.glb", trial_mesh(name))
        pipeline.seed_import.seed(trial_mesh(name), "data/rigs/quaternius_bone_map.tres")
    textures = pipeline.texture_imports  # compressed, with mipmaps, as a shipped character's are
    textures.godot_import(pipeline.GODOT, ROOT)
    for name in names:
        for png in textures.extracted_textures(trial_mesh(name)):
            textures.detect_3d(png)
    textures.godot_import(pipeline.GODOT, ROOT)
    godot_timeout.run([ROOT / "scripts/tools/quiet_godot.sh", pipeline.GODOT, "--path", ROOT, "--resolution", "1280x960",
                       "res://scripts/tools/trials/hair/hair_photos.tscn", "--", OUT, *names], "photos", "GODOT_TIMEOUT_RUN", 900, check=True)
    shots = [OUT / f"{folder}/talk{which}_{who}.png" for w in ways for who in PEOPLE for folder, which in ((w, ""), ("msaa", "_" + w))]
    pairs = [str(p) for shot in shots if shot.exists() for p in (shot, MESHES / "marked" / f"{shot.parent.name}_{shot.name}")]
    subprocess.run([NUMPY, "-B", SPECKLE, "measure", *pairs], check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("do", choices=("build", "photos", "clean"))
    ap.add_argument("ways", nargs="*", default=[])
    ap.add_argument("--who", choices=PEOPLE)
    ap.add_argument("--hood", action="store_true", help="build them with a hood up instead")
    ap.add_argument("--twice", action="store_true", help="build again and compare byte for byte")
    args = ap.parse_args()
    ways = args.ways or WAYS
    if args.do == "clean":
        clean()
    elif args.do == "photos":
        photos(ways)
    else:
        for way in ways:
            for who in [args.who] if args.who else PEOPLE:
                sha = build(way, who, args.hood)
                if args.twice and build(way, who, args.hood) != sha:
                    raise SystemExit(f"{way} {who}: two builds differ")


if __name__ == "__main__":
    main()
