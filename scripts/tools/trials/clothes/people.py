#!/usr/bin/env python3
"""Try generated clothes on scratch people, or on somebody who ships, without touching anything that ships.

    python3 scripts/tools/trials/clothes/people.py build <name ...>    # .replay-out/clothes/meshes/<name>.glb and its report
    python3 scripts/tools/trials/clothes/people.py photos <name ...>   # .replay-out/clothes/<name>/<shot>.png
    python3 scripts/tools/trials/clothes/people.py clean               # take the trial meshes out of assets/meshes

A name is a brief in tests/fixtures/people/ (clothes/ or new/) or assets/briefs/. `@` and settings change it for one trial, such as
"robed_shepherd@build=-1" or "plain_robe@f_robe.length=1@f_robe.patches=[left, right]". Building needs the packs in .downloads/.
Photos put the meshes in assets/meshes/ for Godot to import, until `clean`. The stretch limit and the brief's rules are checked
as they are for a person who ships; the sameness of faces isn't.
"""
import argparse
import hashlib
import json
import re
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "tools")]
import cast  # noqa: E402
import godot_timeout  # noqa: E402
import pipeline  # noqa: E402

OUT = ROOT / ".replay-out" / "clothes"
MESHES = OUT / "meshes"
FIXTURES = ROOT / "tests" / "fixtures" / "people"
PLACES = (FIXTURES / "clothes", FIXTURES / "new", FIXTURES, ROOT / "assets" / "briefs")
AT_ONCE = 2  # each uses every core for the baking
PARAMS = ("asset_id", "parts", "skeleton", "bone_map", "texture_size", "triangle_budget", "face", "build", "grounded", "painted_hair")


def brief_of(name):
    who, *changes = name.split("@")
    path = next(p for p in (place / f"{who}.yaml" for place in PLACES) if p.exists())
    brief = pipeline.parse_brief_yaml(path.read_text(), path)
    for change in changes:
        key, value = change.split("=")
        value = pipeline._parse_mapping(f"{{x: {value}}}", name, 0)["x"]
        if "." in key:
            part, key = key.split(".")
            next(p for p in brief["parts"] if p["part"] == part)[key] = value
        else:
            brief[key] = value
    errors = pipeline.shared_body_brief_errors(brief)
    if errors:
        raise SystemExit(f"{name}: " + "; ".join(errors))
    return brief


def file_name(name):
    return re.sub(r"[^a-z0-9_-]+", "-", name.lower())


def poses_of(brief):
    path = MESHES / f"poses_{Path(brief['library']).stem}.json"
    if not path.exists():
        MESHES.mkdir(parents=True, exist_ok=True)
        godot_timeout.run([pipeline.GODOT, "--headless", "--path", ROOT, "-s", ROOT / "scripts/shared_body/dump_poses.gd", "--",
                           f"res://{brief['skeleton']}", f"res://{brief['library']}", path], "poses", "GODOT_TIMEOUT_RUN", 600, check=True,
                          capture_output=True)
    return path


def build(name):
    brief, start = brief_of(name), time.time()
    work = MESHES / file_name(name)
    work.mkdir(parents=True, exist_ok=True)
    (work / "params.json").write_text(json.dumps({k: brief[k] for k in PARAMS if k in brief}, indent=2))
    out, report = work.with_suffix(".glb"), work / "report.json"
    proc = godot_timeout.run([pipeline.BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-P", ROOT / "scripts/shared_body/build.py",
                              "--", "--params", work / "params.json", "--poses", poses_of(brief), "--output", out, "--report", report],
                             name, "BLENDER_TIMEOUT", 900, capture_output=True, text=True)
    (work / "log.txt").write_text(proc.stdout + proc.stderr)
    result = json.loads(report.read_text())
    errors = result["errors"] or pipeline.shared_body_stretch_errors(result, brief["animations"])
    sha = hashlib.sha256(out.read_bytes()).hexdigest()[:12] if out.exists() else "no mesh"
    print(f"{name}: {'FAIL ' + '; '.join(errors) if errors else 'pass'}, {result.get('triangle_count')} triangles, {time.time() - start:.0f} s, {sha}\n"
          f"    {json.dumps(result.get('garments'))}\n    through {json.dumps(result.get('coming_through'))}", flush=True)
    return not errors


def trial_mesh(name):
    return ROOT / "assets" / "meshes" / f"trial_clothes_{file_name(name)}.glb"


def clean():
    for path in (ROOT / "assets" / "meshes").glob("trial_clothes_*"):
        path.unlink()


def photos(names):
    clean()  # Godot keeps a texture's old import settings otherwise
    for name in names:
        shutil.copy(MESHES / f"{file_name(name)}.glb", trial_mesh(name))
        pipeline.seed_import.seed(trial_mesh(name), "data/rigs/quaternius_bone_map.tres")
    textures = pipeline.texture_imports  # compressed, with mipmaps, as a shipped character's are
    textures.godot_import(pipeline.GODOT, ROOT)
    for name in names:
        for png in textures.extracted_textures(trial_mesh(name)):
            textures.detect_3d(png)
    textures.godot_import(pipeline.GODOT, ROOT)
    people = [f"{file_name(n)}:{Path(brief_of(n)['library']).stem}:{cast.scale(brief_of(n)):.4f}" for n in names]
    godot_timeout.run([ROOT / "scripts/tools/quiet_godot.sh", pipeline.GODOT, "--path", ROOT, "--resolution", "1280x960",
                       "res://scripts/tools/trials/clothes/clothes_photos.tscn", "--", OUT, *people], "photos", "GODOT_TIMEOUT_RUN", 900, check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("do", choices=("build", "photos", "clean"))
    ap.add_argument("names", nargs="*", default=[])
    args = ap.parse_args()
    if args.do == "clean":
        clean()
    elif args.do == "photos":
        photos(args.names)
    else:
        for name in args.names:
            poses_of(brief_of(name))
        with ThreadPoolExecutor(AT_ONCE) as pool:
            if not all(list(pool.map(build, args.names))):
                sys.exit(1)


if __name__ == "__main__":
    main()
