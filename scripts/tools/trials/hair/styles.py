#!/usr/bin/env python3
"""A photo sheet of every hair style: the packs' shapes in our paint, and the extra styles grown on the head (own_hair.py).

    python3 scripts/tools/trials/hair/styles.py build [name ...] [--twice]   # .replay-out/hair/meshes/<name>.glb and its report
    python3 scripts/tools/trials/hair/styles.py photos [name ...]            # .replay-out/hair/<style>/<shot>_<who>.png, and sheet.png
    python3 scripts/tools/trials/hair/styles.py clean                        # take the trial meshes out of assets/meshes

A name is a style and who wears it, such as parted_man or broad2_woman (all of them when none is given), or a brief in
tests/fixtures/people/new/ with - for _, as in test-smith_man. hood- in front puts a hood up over a style: hood-long_man.
Nothing here ships. Building needs the packs in .downloads/. Photos put the meshes in assets/meshes/ for Godot to import,
until `clean`.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "tools")]
import godot_timeout  # noqa: E402
import pipeline  # noqa: E402

SPECKLE = Path(__file__).with_name("speckle.py")
OUT = ROOT / ".replay-out" / "hair"
MESHES = OUT / "meshes"
NEW = ROOT / "tests" / "fixtures" / "people" / "new"
HOODS = {"man": "ranger_hood", "woman": "f_hood"}
PEOPLE = {"man": "test_ploughman", "woman": "herb_seller"}  # whose head and clothes the styles are shown on
NUMPY = "/Applications/Blender.app/Contents/Resources/5.0/python/bin/python3.11"
AT_ONCE = 2  # each uses every core for the baking
# the parts of each, and a dye, so the sheet shows them all
STYLES = {
    "parted_man": (["hair_parted"], "dark_hair"), "mirrored_man": (["hair_parted_mirrored"], "fair_hair"),
    "cropped_man": (["hair_buzzed"], "brown_hair"), "long_man": (["hair_long"], "grey_hair"),
    "beard_man": (["hair_buzzed", "beard"], "red_hair"),
    "up_woman": (["f_hair_up"], "red_hair"), "buns_woman": (["f_hair_buns"], "brown_hair"),
    "long_woman": (["f_hair_long"], "fair_hair"), "cropped_woman": (["f_hair_buzzed"], "dark_hair"),
    "locks_man": ([{"part": "hair", "style": "swept", "way": "locks"}], "fair_hair"),
    "locks_woman": ([{"part": "f_hair", "style": "pinned", "way": "locks"}], "red_hair"),
    "broad2_man": ([{"part": "hair", "style": "swept_over", "way": "broad2"}], "fair_hair"),
    "broad2_woman": ([{"part": "f_hair", "style": "framed_thick", "way": "broad2"}], "red_hair"),
}


def params(name):
    """The clean stage's parameters for one of them."""
    style, who = name.rsplit("_", 1)
    hooded, name = style.startswith("hood-"), name.removeprefix("hood-")
    path = NEW / f"{PEOPLE[who] if name in STYLES else style.replace('-', '_')}.yaml"
    brief = pipeline.parse_brief_yaml(path.read_text(), path)
    parts = brief["parts"]
    if name in STYLES:
        worn, dye = STYLES[name]
        parts = [{**p, "dye": dye} if "brows" in p["part"] else p for p in parts if "hair_" not in p["part"] and p["part"] != "beard"]
        parts += [{**({"part": p} if isinstance(p, str) else p), "keep": 0.7, "dye": dye} for p in worn]
    if hooded:
        parts = [*parts, {"part": HOODS[who], "cloth": "peat", "leather": "peat", "metal": "peat"}]
    out = {k: brief[k] for k in ("asset_id", "skeleton", "bone_map", "texture_size", "triangle_budget", "face", "build") if k in brief}
    return {**out, "parts": parts}, brief


def poses_for(who, brief):
    path = MESHES / f"poses_{who}.json"
    if not path.exists():
        godot_timeout.run([pipeline.GODOT, "--headless", "--path", ROOT, "-s", ROOT / "scripts/shared_body/dump_poses.gd", "--",
                           f"res://{brief['skeleton']}", f"res://{brief['library']}", path], "poses", "GODOT_TIMEOUT_RUN", 600, check=True,
                          capture_output=True)
    return path


def build(name):
    setup, brief = params(name)
    MESHES.mkdir(parents=True, exist_ok=True)
    work = MESHES / name
    work.mkdir(exist_ok=True)
    (work / "params.json").write_text(json.dumps(setup, indent=2))
    out, report = MESHES / f"{name}.glb", work / "report.json"
    start = time.time()
    proc = godot_timeout.run([pipeline.BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-P", ROOT / "scripts/shared_body/build.py",
                              "--", "--params", work / "params.json", "--poses", poses_for(name.rsplit("_", 1)[1], brief), "--output", out, "--report", report],
                             name, "BLENDER_TIMEOUT", 900, capture_output=True, text=True)
    (work / "log.txt").write_text(proc.stdout + proc.stderr)
    result = json.loads(report.read_text())
    if result["errors"]:
        raise SystemExit(f"{name}: {result['errors']} (see {work / 'log.txt'})")
    sha = hashlib.sha256(out.read_bytes()).hexdigest()
    hair = {k: v for k, v in result["parts"].items() if "hair" in k or "beard" in k}
    print(f"{name}: {result['triangle_count']} triangles, hair {hair}, {time.time() - start:.0f} s, {sha[:12]}", flush=True)
    return sha


def trial_mesh(name):
    return ROOT / "assets" / "meshes" / f"trial_hair_{name}.glb"


def clean():
    for path in (ROOT / "assets" / "meshes").glob("trial_hair_*"):
        path.unlink()


def photos(names):
    reports = {n: MESHES / n / "report.json" for n in names}
    measured = [n for n in names if reports[n].exists() and any("hair" in p for p in json.loads(reports[n].read_text())["parts"])]
    for name in measured:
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
    shots = [tuple(n.rsplit("_", 1)) for n in names]
    pairs = [p for style, who in (n.rsplit("_", 1) for n in measured)
             for p in (OUT / style / f"talk_{who}.png", MESHES / "marked" / f"{style}_talk_{who}.png")]
    if pairs:
        subprocess.run([NUMPY, "-B", SPECKLE, "measure", *map(str, pairs)], check=True)
    tiles = [str(OUT / style / f"{shot}_{who}.png") for style, who in shots for shot in ("face", "turned", "back")]
    subprocess.run(["magick", "montage", *tiles, "-tile", "6x", "-geometry", "360x480+4+4", OUT / "sheet.png"], check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("do", choices=("build", "photos", "clean"))
    ap.add_argument("names", nargs="*", default=[])
    ap.add_argument("--twice", action="store_true", help="build again and compare byte for byte")
    args = ap.parse_args()
    names = args.names or list(STYLES)
    if args.do == "clean":
        clean()
    elif args.do == "photos":
        photos(names)
    else:
        for who in {n.rsplit("_", 1)[1]: n for n in names}.items():
            poses_for(who[0], params(who[1])[1])
        with ThreadPoolExecutor(AT_ONCE) as pool:
            first = list(pool.map(build, names))
            if args.twice and list(pool.map(build, names)) != first:
                raise SystemExit("two builds differ")


if __name__ == "__main__":
    main()
