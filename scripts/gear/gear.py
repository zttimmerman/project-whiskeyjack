#!/usr/bin/env python3
"""The hero's gear, all pieces together (one piece is built by scripts/pipeline.py <asset-id> --stage all).

    python3 scripts/gear/gear.py build [asset-id ...]  # the pipeline on the body and every piece, or the ones named
    python3 scripts/gear/gear.py check [asset-id ...]  # measure every full outfit, or those with a piece named; writes
                                                       # assets/manifests/gear_outfits.json when it measured them all
    python3 scripts/gear/gear.py photos [set ...]      # .replay-out/gear/photos/ (scripts/review/gear_photos.gd has the sets)

Building needs the packs in .downloads/, and checking what building leaves in .tripo-out/ (asset-pipeline skill).
"""
import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "scripts"), str(ROOT / "scripts" / "tools")]
import gear_catalog as G  # noqa: E402
import godot_timeout  # noqa: E402
import pipeline  # noqa: E402

OUT = ROOT / ".replay-out" / "gear"


def build(ids):
    for asset in ids or [G.BODY, *(b["asset_id"] for b in pipeline.gear_briefs() if b["slot"] != "body")]:
        done = subprocess.run([sys.executable, ROOT / "scripts" / "pipeline.py", asset, "--stage", "all"], capture_output=True, text=True)
        said = [line for line in done.stdout.splitlines() if line.split(":")[0] in ("clean", "validate", "error") and "/Applications" not in line]
        print(f"{asset}: " + "\n  ".join(said) + done.stderr[-1500:], flush=True)
        if done.returncode:
            sys.exit(done.returncode)


def measure(name, worn):
    out = OUT / f"check_{name}.json"
    blends = [] if worn == ["today"] else [pipeline.work_dir(n) / "parts.blend" for n in (G.BODY, *worn)]
    missing = [str(b) for b in blends if not b.exists()]
    if missing:
        sys.exit(f"{', '.join(missing)}: not built on this machine; run gear.py build")
    cmd = [pipeline.BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-P", HERE / "check_gear.py", "--",
           "--poses", OUT / "poses.json", "--out", out, "--worn", ",".join(worn), *blends]
    proc = godot_timeout.run(cmd, f"check {name}", "BLENDER_TIMEOUT", 1800, capture_output=True, text=True)
    if proc.returncode:
        sys.exit((proc.stdout + proc.stderr)[-3000:])
    return json.loads(out.read_text())


def check(ids):
    OUT.mkdir(parents=True, exist_ok=True)
    pieces, body = G.load_pieces(), pipeline.load_brief(G.BODY)
    pipeline.dump_poses(body, OUT / "poses.json")
    jobs = {G.outfit_name(w): w for w in G.full_outfits(pieces) if not ids or set(ids) & set(w)}
    jobs["today"] = ["today"]
    with ThreadPoolExecutor(5) as pool:
        found = dict(zip(jobs, pool.map(lambda job: measure(*job), jobs.items())))
    limits = found.pop("today")["worst"]
    theirs = pipeline.load_manifest("line_soldier")["stages"]["clean"]["report"]["coming_through"]
    for clip, limit in limits.items():
        limit.update({kind: theirs[clip][kind]["percent"] for kind in ("skin", "cloth")})
    counts = {n: pipeline.load_manifest(n)["stages"]["clean"]["report"]["triangle_count"] for n in pieces}
    counts[G.BODY] = pipeline.load_manifest(G.BODY)["stages"]["clean"]["report"]["regions"]
    report = {"measured": {pipeline.rel(p): pipeline.sha256(p) for p in (pipeline.MESHES / f"{n}.glb" for n in (G.BODY, *pieces))},
              "triangles": counts, "today": limits, "outfits": {n: f["worst"] for n, f in found.items()},
              "outfit_triangles": {G.outfit_name(w): G.triangles(w, pieces, counts) for w in G.full_outfits(pieces)}}
    for name, f in found.items():
        print(f"{name}: {report['outfit_triangles'][name]} triangles")
        for clip, worst in f["worst"].items():
            print(f"  {clip:13} " + "  ".join(f"{k} {worst[k]:.2f}" + (f"/{limits[clip][k]:.2f} {f['mostly'][clip].get(k, '')}" if k in limits[clip] else "")
                                             for k in ("stretch", "skin", "cloth", "inside")))
    if ids:
        return
    G.OUTFITS.write_text(json.dumps(report, indent=1) + "\n")
    errors = pipeline.gear_outfit_errors()
    known = sum(len(kinds) for clips in G.load_pending().values() for kinds in clips.values())
    print("\n".join(errors) or (f"check: {known} known misses, none worse (data/gear/pending.json); everything else is inside the limits"
                                if known else "check: every outfit is inside the limits"))
    sys.exit(2 if errors else 0)


def photos(sets):
    shots = OUT / "photos"
    shots.mkdir(parents=True, exist_ok=True)
    proc = godot_timeout.run([ROOT / "scripts/tools/quiet_godot.sh", pipeline.GODOT, "--path", ROOT, "--resolution", "1280x960",
                              "res://scripts/review/gear_photos.tscn", "--", shots, *sets],
                             "photos", "GODOT_TIMEOUT_RUN", 1200, capture_output=True, text=True)
    said = proc.stdout + proc.stderr
    print("\n".join(line for line in said.splitlines() if line.startswith(("COST", "MEMORY", "SWAP"))))
    if proc.returncode or "SCRIPT ERROR" in said:  # Godot exits 0 after one
        sys.exit(said[-3000:])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("do", choices=("build", "check", "photos"))
    ap.add_argument("what", nargs="*", default=[])
    args = ap.parse_args()
    {"build": build, "check": check, "photos": photos}[args.do](args.what)


if __name__ == "__main__":
    main()
