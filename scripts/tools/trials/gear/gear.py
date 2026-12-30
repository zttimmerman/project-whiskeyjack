#!/usr/bin/env python3
"""The swappable gear trial (docs/trials/swappable-gear.md), without touching anything that ships.

    python3 scripts/tools/trials/gear/gear.py build             # .replay-out/gear/: a GLB for the body and each piece
    python3 scripts/tools/trials/gear/gear.py check [outfit...] # .replay-out/gear/check_<outfit>.json
    python3 scripts/tools/trials/gear/gear.py photos [set...]   # .replay-out/gear/photos/ (gear_photos.gd has the sets)
    python3 scripts/tools/trials/gear/gear.py clean             # take the trial meshes out of assets/meshes/

An outfit is a name from pieces.py, pieces joined by `+`, or `today`: the shipped hero. Building needs the packs in
.downloads/ (asset-pipeline skill). Photos put the meshes in assets/meshes/ for Godot to import, until `clean`.
"""
import argparse
import json
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(HERE), str(ROOT / "scripts"), str(ROOT / "scripts" / "tools")]
import godot_timeout  # noqa: E402
import pieces  # noqa: E402
import pipeline  # noqa: E402

OUT = ROOT / ".replay-out" / "gear"
MESHES = ROOT / "assets" / "meshes"
POSES = OUT / "poses.json"


def blender(name, *args, blend=None):
    OUT.mkdir(parents=True, exist_ok=True)
    start = [pipeline.BLENDER, "-b", *([blend] if blend else ["--factory-startup"]), "--python-exit-code", "1", "-P", HERE / name, "--"]
    proc = godot_timeout.run([*start, "--poses", POSES, *args], name, "BLENDER_TIMEOUT", 1800, capture_output=True, text=True)
    if proc.returncode:
        sys.exit((proc.stdout + proc.stderr)[-3000:])
    return proc.stdout


def poses():
    if not POSES.exists():
        OUT.mkdir(parents=True, exist_ok=True)
        godot_timeout.run([pipeline.GODOT, "--headless", "--path", ROOT, "-s", ROOT / "scripts/shared_body/dump_poses.gd", "--",
                           "res://assets/shared_body/male_skeleton.glb", "res://data/animations/player_library.tres", POSES],
                          "poses", "GODOT_TIMEOUT_RUN", 600, check=True, capture_output=True)


def build():
    poses()
    print(next(line for line in blender("build_gear.py", "--out", OUT).splitlines() if line.startswith("BUILT")))


def check(outfits):
    def one(outfit):
        blender("check.py", "--out", OUT / f"check_{outfit}.json", "--outfits", outfit, blend=OUT / "worn.blend")
        report = json.loads((OUT / f"check_{outfit}.json").read_text())[outfit]
        lines = [outfit]
        for clip, found in report.items():
            lines.append(f"  {clip:13} " + ("  ".join(f"{k}: {json.dumps(v)}" for k, v in found.items() if v)))
        print("\n".join(lines), flush=True)

    with ThreadPoolExecutor(5) as pool:
        list(pool.map(one, outfits or ["today", *pieces.OUTFITS]))


def clean():
    for path in MESHES.glob("trial_gear_*"):
        path.unlink()


def photos(sets):
    clean()  # Godot keeps a texture's old import settings otherwise
    textures, models = pipeline.texture_imports, []
    for name in ("body", *pieces.PIECES):
        models.append(MESHES / f"trial_gear_{name}.glb")
        shutil.copy(OUT / f"gear_{name}.glb", models[-1])
        pipeline.seed_import.seed(models[-1], "data/rigs/quaternius_bone_map.tres")
    textures.godot_import(pipeline.GODOT, ROOT)
    for model in models:
        for png in textures.extracted_textures(model):
            textures.detect_3d(png)
    textures.godot_import(pipeline.GODOT, ROOT)
    shots = OUT / "photos"
    shots.mkdir(exist_ok=True)
    proc = godot_timeout.run([ROOT / "scripts/tools/quiet_godot.sh", pipeline.GODOT, "--path", ROOT, "--resolution", "1280x960",
                       "res://scripts/tools/trials/gear/gear_photos.tscn", "--", shots, OUT / "pieces.json", *sets],
                      "photos", "GODOT_TIMEOUT_RUN", 1200, capture_output=True, text=True)
    said = proc.stdout + proc.stderr
    print("\n".join(line for line in said.splitlines() if line.startswith(("COST", "MEMORY", "SWAP"))))
    if proc.returncode or "SCRIPT ERROR" in said:  # Godot exits 0 after one
        sys.exit(said[-3000:])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("do", choices=("build", "check", "photos", "clean"))
    ap.add_argument("what", nargs="*", default=[])
    args = ap.parse_args()
    {"build": build, "clean": clean}[args.do]() if args.do in ("build", "clean") else {"check": check, "photos": photos}[args.do](args.what)


if __name__ == "__main__":
    main()
