#!/usr/bin/env python3
"""Asset pipeline orchestrator.

    python3 scripts/pipeline.py <asset-id> --stage <concept|multiview|model|rig|clean|validate|all> [--dry-run] [--force]
        [--concept-model banana_pro|seedream_v5] [--variants K] [--refine N --edit TEXT]
    python3 scripts/pipeline.py <asset-id> --approve-concept N

Stages:
  concept    Text-to-image concept (FORM + LIGHTING + brief prompt), or an image-to-image refine of
             concept-N. Stops until the user approves one concept (--approve-concept N).
  multiview  Image-to-multiview from the approved concept: a front/left/back/right sheet.
  model      Ingest the base mesh: the brief's source_glb, or the newest Tripo download on disk.
             Otherwise prints multiview-to-3D for the current sheet. Never text-to-3D.
  rig        Characters only: auto-rig the RAW download (Tripo's rigger expects its +X orientation).
  clean      Blender (headless): scale, pivot, facing, albedo-only, palette correction, flat shading,
             texture size, triangle budget, export GLB. Characters are cleaned from the rigged GLB.
  validate   Godot (headless): bone names, SkeletonProfileHumanoid mapping, triangle count, textures.

Sourced assets (brief `source: download`, CC0 kit pieces; scripts/tools/import_pack.py writes their briefs)
skip concept, multiview and rig; the model stage checks the downloaded file against assets/sources.json,
and clean corrects toward the palette (no concept), through a shared atlas when the brief names one.

Scripted assets (brief `source: scripted`, hard-surface props and level pieces) skip them too: the clean stage builds
the mesh from its generator, variant and seed (scripts/scripted_props/), and validate adds their numeric checks.

Shared-body characters (brief `source: shared_body`) skip them as well: the clean stage assembles the brief's `parts`
from CC0 packs onto the shared skeleton (scripts/shared_body/), and validate adds the stretch limit and staleness check.

The hero's gear (brief `source: gear`: his body and each piece he can put on) skips them too: the clean stage builds the one
piece (scripts/gear/) and rewrites data/gear/pieces.json. Then `scripts/gear/gear.py check` measures the outfits.

This script never runs a paid Tripo command. When a stage's output is missing, it prints the
exact `tripo` command (only if the brief's `tripo_reason` says why the free routes
don't fit); the agent runs that command through the tripo skill
(.claude/skills/tripo/), which owns spend gating. Re-running the stage then ingests the
downloaded files. Resuming is file-based: stages compare SHA-256 hashes of their inputs
and outputs on disk, never a stored task_id.

Exit codes: 0 ok or up to date, 1 error, 2 stage check failed, 3 waiting on a Tripo run,
4 waiting on the user's concept approval.
"""

import argparse
import datetime
import hashlib
import json
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "tools"))
import godot_timeout  # noqa: E402  (every Godot and Blender call runs under a limit)
import texture_imports  # noqa: E402  (GLB textures get the editor's import settings)
BRIEFS = ROOT / "assets" / "briefs"
MANIFESTS = ROOT / "assets" / "manifests"
MESHES = ROOT / "assets" / "meshes"
TRIPO_OUT = ROOT / ".tripo-out"
ART_BIBLE = ROOT / "docs" / "art-bible.md"
SCRIPTED = ROOT / "scripts" / "scripted_props"
SHARED_BODY = ROOT / "scripts" / "shared_body"
sys.path.insert(0, str(ROOT / "scripts" / "gear"))
import gear_catalog  # noqa: E402  (the hero's gear: slots, rules and limits)
sys.path.insert(0, str(SHARED_BODY))
import cast  # noqa: E402  (tells shared-body people apart)
import catalog as shared_body_catalog  # noqa: E402  (the parts and dyes a shared-body brief may name)
import seed_import  # noqa: E402
sys.path.remove(str(SHARED_BODY))  # its build.py mustn't shadow scripted_props/build.py
BLENDER_SCRIPT = ROOT / "scripts" / "blender_cleanup.py"
GODOT_SCRIPT = ROOT / "scripts" / "godot_validate.gd"
VIEWS_SCRIPT = ROOT / "scripts" / "blender_views.py"
VIEW_NAMES = ("front", "right", "back", "top", "clay_front", "wireframe_front")
STAGES = ["concept", "multiview", "model", "rig", "clean", "validate"]

EXIT_OK, EXIT_ERROR, EXIT_CHECK_FAILED, EXIT_AWAITING, EXIT_AWAITING_APPROVAL = 0, 1, 2, 3, 4

IMAGE_PATTERNS = ["*.png", "*.jpg", "*.jpeg", "*.webp"]
VIEWS = ("front", "left", "back", "right")  # the CLI's positional multiview order
# Concept image models (Tripo text-to-image whitelist). Character concepts are portrait; banana
# models take `aspect_ratio`, seedream takes `size` as WxH (it ignores aspect_ratio).
CONCEPT_MODELS = {
    "banana_pro": {"portrait": {"aspect_ratio": "3:4"}},
    "seedream_v5": {"portrait": {"size": "1536x2048"}},
}
DEFAULT_CONCEPT_MODEL = "banana_pro"
# Tripo auto-rig, pinned like tripo_model. The rig model follows the body plan, not recency: v1.0 is
# the humanoid (biped) rigger and the server default; v2.5 is the creature rigger (quadruped, hexapod,
# octopod, serpentine, aquatic, avian) and returned generic limb chains on a humanoid. Mixamo bone
# names are the ones Godot's BoneMap auto-mapper and godot_validate.gd's humanoid heuristic recognise.
RIG_MODEL = "v1.0-20240301"
RIG_MODELS = ("v1.0-20240301", "v2.5-20260210")  # --rig-model v2.5-20260210 for non-humanoids (the Sett-boar)
RIG_SPEC = "mixamo"


class PipelineError(Exception):
    pass


# ── Brief YAML (strict subset: top-level keys, scalars, [inline lists], "- " lists, | blocks) ──

def _parse_scalar(text):
    text = text.strip()
    if text.startswith('"') and text.endswith('"') and len(text) >= 2:
        return json.loads(text)
    if text.startswith("'") and text.endswith("'") and len(text) >= 2:
        return text[1:-1].replace("''", "'")
    if text in ("true", "false"):
        return text == "true"
    if text in ("null", "~", ""):
        return None
    if re.fullmatch(r"-?\d+", text):
        return int(text)
    if re.fullmatch(r"-?\d+\.\d*|-?\.\d+", text):
        return float(text)
    return text


def _parse_mapping(text, path, line_no):
    """One `{key: value, ...}`: a list item (the brief's `parts`) or a key's value (`face`). Values split from keys at the first
    colon-space, so a value may hold a colon (`bind: rigid:Head`). A value may be an inline list (`patches: [left, right]`), and
    may hold no other commas."""
    if re.search(r"\}\s*#", text):
        raise PipelineError(f"{path}:{line_no}: a comment can't follow an inline mapping; put it on its own line")
    if not text.endswith("}"):
        raise PipelineError(f"{path}:{line_no}: inline mapping must close on the same line")
    out = {}
    for field in filter(None, (f.strip() for f in re.split(r",(?![^\[]*\])", text[1:-1]))):
        key, sep, value = field.partition(": ")
        if not sep or not re.fullmatch(r"[a-z_][a-z0-9_]*", key):
            raise PipelineError(f"{path}:{line_no}: expected 'key: value' in {text}")
        if key in out:
            raise PipelineError(f"{path}:{line_no}: duplicate key '{key}' in {text}")
        out[key] = _parse_list(value.strip(), path, line_no) if value.strip().startswith("[") else _parse_scalar(value)
    return out


def _parse_list(text, path, line_no):
    if not text.endswith("]"):
        raise PipelineError(f"{path}:{line_no}: inline list must close on the same line")
    inner = text[1:-1].strip()
    return [_parse_scalar(x) for x in inner.split(",")] if inner else []


def parse_brief_yaml(text, path):
    data, lines, i = {}, text.splitlines(), 0
    while i < len(lines):
        line = lines[i]
        i += 1
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[0] in " \t":
            raise PipelineError(f"{path}:{i}: unexpected indentation (only top-level keys are supported)")
        key, sep, rest = line.partition(":")
        if not sep or not re.fullmatch(r"[a-z_][a-z0-9_]*", key):
            raise PipelineError(f"{path}:{i}: expected 'key: value'")
        if key in data:
            raise PipelineError(f"{path}:{i}: duplicate key '{key}'")
        rest = rest.strip()
        if rest == "|":
            block = []
            while i < len(lines) and (not lines[i].strip() or lines[i][0] in " \t"):
                block.append(lines[i])
                i += 1
            body = [l for l in block if l.strip()]
            indent = min(len(l) - len(l.lstrip()) for l in body) if body else 0
            data[key] = "\n".join(l[indent:] for l in block).strip("\n")
        elif rest == "":
            items = []
            while i < len(lines) and re.match(r"^\s+- ", lines[i]):
                item = lines[i].strip()[2:].strip()
                i += 1
                items.append(_parse_mapping(item, path, i) if item.startswith("{") else _parse_scalar(item))
            data[key] = items
        elif rest.startswith("{"):
            data[key] = _parse_mapping(rest, path, i)
        elif rest.startswith("["):
            data[key] = _parse_list(rest, path, i)
        else:
            data[key] = _parse_scalar(rest)
    return data


PALETTE_ROW = re.compile(r"^\| ([A-Z][A-Za-z ]+?) \| `#[0-9A-Fa-f]{6}` \| ([^|]+?) \|", re.M)
PALETTE_HEX = re.compile(r"^\| ([A-Z][A-Za-z ]+?) \| `(#[0-9A-Fa-f]{6})` \|", re.M)


def palette_targets(brief):
    """{name: hex} for the brief's palette subset, from docs/art-bible.md: the clean stage's color targets."""
    hexes = dict(PALETTE_HEX.findall(ART_BIBLE.read_text()))
    return {name: hexes[name] for name in brief["palette"]}


def art_bible_palette():
    """{name: plain color} from docs/art-bible.md's palette table, the only source."""
    return dict(PALETTE_ROW.findall(ART_BIBLE.read_text()))


def plain_colors(text):
    """Swaps each palette name for its plain color: image models can't resolve names like "Old Bone"."""
    palette = art_bible_palette()
    for name in sorted(palette, key=len, reverse=True):
        text = re.sub(rf"\b{re.escape(name)}\b", palette[name], text)
    return text


def prompt_blocks():
    """FORM and CONCEPT LIGHTING blocks from docs/art-bible.md ("### <NAME> block" + a fenced block), the
    only source. MOOD LIGHTING is deliberately not read: nothing the pipeline makes may be torchlit."""
    text = ART_BIBLE.read_text()
    blocks = {}
    for name in ("FORM", "CONCEPT LIGHTING"):
        m = re.search(rf"^### {name} block\s*\n+```\n(.*?)\n```", text, re.S | re.M)
        if not m:
            raise PipelineError(f"docs/art-bible.md has no fenced '### {name} block' section")
        blocks[name.lower().replace(" ", "_")] = " ".join(m.group(1).split())
    return blocks


def compose_prompt(brief, kind, edit=None):
    """Concept images (everything that feeds multiview-to-3D) get FORM + CONCEPT LIGHTING + description,
    and a refine swaps the description for the edit instruction (the source image carries the subject).
    3D models get FORM + description. Palette names become plain colors throughout."""
    b = prompt_blocks()
    body = edit if kind == "refine" else brief["prompt"]
    parts = [b["form"]] + ([b["concept_lighting"]] if kind in ("concept", "refine") else []) + [" ".join(body.split())]
    return plain_colors(" ".join(parts))


SOURCE_FORMATS = (".glb", ".gltf", ".obj", ".fbx")  # what the clean stage imports (FBX via Blender's bundled importer)


def is_sourced(brief):
    return brief.get("source") == "download"


def is_scripted(brief):
    """Built by a committed, seeded Blender generator (scripts/scripted_props/), not generated or downloaded."""
    return brief.get("source") == "scripted"


def scripted_brief_errors(b):
    """A scripted asset's brief: its generator, variant and seed instead of a prompt or a download, and an exact size."""
    errors = []
    generators = sorted(p.stem for p in (SCRIPTED / "generators").glob("*.py") if p.stem != "masonry")
    checks = {
        "generator": (lambda v: v in generators, f"one of {generators}"),
        "variant": (lambda v: isinstance(v, str), "a variant name the generator knows"),
        "seed": (lambda v: isinstance(v, int) and not isinstance(v, bool), "an integer"),
        "atlas": (lambda v: v in ("stone", "clutter", "wares", "arms"), "stone, clutter, wares or arms (scripts/scripted_props/atlas.py)"),
        "size_m": (lambda v: isinstance(v, list) and len(v) == 3 and all(isinstance(x, (int, float)) for x in v),
                   "three numbers: width, height and depth in Godot's axes"),
        "size_tolerance_m": (lambda v: isinstance(v, float) and v > 0, "a positive number"),
        "pivot": (lambda v: v in ("base", "edge", "surface", "soffit"),
                  "base, edge (its back on the tile edge), surface (a floor) or soffit (a ceiling)"),
    }
    for key, (ok, desc) in checks.items():
        if key not in b:
            errors.append(f"missing '{key}'")
        elif not ok(b[key]):
            errors.append(f"'{key}' must be {desc} (got {b[key]!r})")
    if b.get("type") != "prop":
        errors.append("scripted assets are props and level pieces; characters are never scripted")
    errors += [f"'{k}' is for generated or sourced assets" for k in
               ("prompt", "face_limit", "tripo_model", "target_size_m", "source_file", "source_url", "source_glb", "license") if k in b]
    return errors


def scripted_errors(brief, manifest):
    """Why a scripted asset may not ship: a numeric check fails (scripts/scripted_props/check.py), or its generator,
    atlas painter or brief changed after the mesh was built."""
    sys.path.insert(0, str(SCRIPTED))
    import check
    if not (MESHES / f"{brief['asset_id']}.glb").exists():
        return [f"{brief['asset_id']}: no mesh yet; run --stage clean"]
    errs = [f"{r['check']}: {r['detail']}" for r in check.check_brief(brief) if not r["ok"]]
    built = manifest["stages"].get("clean", {})
    now_at = {rel(p): sha256(p) for p in scripted_inputs(brief) + [MESHES / f"{brief['asset_id']}.glb"]}
    stale = [r["path"] for r in built.get("inputs", []) + built.get("outputs", []) if now_at.get(r["path"]) != r["sha256"]]
    if not built or stale:
        errs.append(f"stale: {', '.join(stale) or 'never built'} changed since the mesh was built; run --stage all")
    return errs


def scripted_inputs(brief):
    """The files a scripted mesh is built from: its brief, the shared helpers, its generator and the generators that one imports."""
    own = [SCRIPTED / "generators" / f"{brief['generator']}.py"]
    for path in own:  # grows while it's walked
        for module, names in re.findall(r"^from generators(?:\.(\w+))? import (.+)$", path.read_text(), re.M):
            for name in [module] if module else names.split(", "):
                found = SCRIPTED / "generators" / f"{name}.py"
                if found not in own:
                    own.append(found)
    return [brief["_path"], SCRIPTED / "atlas.py", SCRIPTED / "builder.py", SCRIPTED / "build.py", BLENDER_SCRIPT] + own


def is_shared_body(brief):
    """A character assembled from CC0 body and outfit parts on the shared skeleton (scripts/shared_body/)."""
    return brief.get("source") == "shared_body"


def shared_body_brief_errors(b):
    """A shared-body character's brief: a skeleton, an animation library and a parts list instead of a prompt."""
    errors = shared_body_catalog.part_errors(b.get("parts"), b.get("skeleton"))
    errors += shared_body_catalog.person_errors(b.get("face"), b.get("build"), b.get("parts"))
    errors += shared_body_catalog.linen_errors(b.get("face"), b.get("parts"))
    errors += shared_body_catalog.height_errors(b.get("height"), b.get("skeleton"))
    for name in ("grounded", "painted_hair"):
        if not isinstance(b.get(name, True), bool):
            errors.append(f"{name} must be true or false (got {b[name]!r})")
    if b.get("type") != "character":
        errors.append("shared_body assets are characters")
    for key in ("skeleton", "bone_map", "socket_map", "library"):
        if not isinstance(b.get(key), str):
            errors.append(f"missing '{key}' (a file under res://)")
    if not b.get("animations"):
        errors.append("missing 'animations' (the clips its stretch is held to)")
    errors += [f"'{k}' is for generated or sourced assets" for k in
               ("prompt", "face_limit", "tripo_model", "source_file", "source_url", "source_glb", "license", "skirt_reweight",
                "rigid_parts", "smooth_shading", "atlas") if k in b]
    return errors


def is_gear(brief):
    """The hero's body, or a piece of gear he can put on (scripts/gear/)."""
    return brief.get("source") == "gear"


def gear_briefs():
    ids = [p.stem for p in sorted(BRIEFS.glob("*.yaml")) if p.stem.startswith("gear_") or p.stem == gear_catalog.BODY]
    return [load_brief(i) for i in ids]


def gear_scripts():
    return shared_body_scripts() + [ROOT / "scripts" / "gear" / n for n in ("build_gear.py", "gear_catalog.py")]


def gear_inputs(brief):
    """What a piece is built from, committed files only. A piece is fitted to the body, so the body's brief too."""
    return [brief["_path"], BRIEFS / f"{gear_catalog.BODY}.yaml", ROOT / brief["skeleton"], *gear_scripts()]


def gear_errors(brief, manifest):
    """Why a piece of gear may not ship by itself: never built, stale, or its provenance."""
    built, glb = manifest["stages"].get("clean", {}), MESHES / f"{brief['asset_id']}.glb"
    if not built or not glb.exists():
        return [f"{brief['asset_id']}: no mesh yet; run --stage all"]
    now_at = {rel(p): sha256(p) for p in {*gear_inputs(brief), glb}}
    was = {r["path"]: r["sha256"] for r in built.get("inputs", []) + built.get("outputs", [])}
    stale = sorted(p for p, h in now_at.items() if was.get(p) != h)
    return ([f"stale: {', '.join(stale)} changed since it was built; run --stage all"] if stale else []) + shared_body_source_errors(
        brief, check_files=False)


def gear_list_errors():
    """data/gear/pieces.json is the briefs' slots and hidden regions, for the game."""
    same = gear_catalog.load_pieces() == gear_catalog.pieces_from(gear_briefs())
    return [] if same else ["data/gear/pieces.json doesn't match the gear briefs; run scripts/pipeline.py <piece> --stage clean --force"]


def gear_outfit_errors():
    """The outfits, together: measured on the committed meshes, and inside the art bible's limits."""
    if not gear_catalog.OUTFITS.exists():
        return ["no assets/manifests/gear_outfits.json; run python3 scripts/gear/gear.py check"]
    report, pieces = json.loads(gear_catalog.OUTFITS.read_text()), gear_catalog.load_pieces()
    meshes = [MESHES / f"{n}.glb" for n in (gear_catalog.BODY, *pieces)]
    stale = [rel(p) for p in meshes if report["measured"].get(rel(p)) != sha256(p)]
    if stale:
        return [f"{', '.join(stale)} changed since the outfits were measured; run python3 scripts/gear/gear.py check"]
    body = load_brief(gear_catalog.BODY)
    return gear_catalog.outfit_errors(report, pieces, outfit_stretch_limit(), body["outfit_triangle_budget"],
                                      gear_catalog.load_pending())


def shared_body_scripts():
    """Every script, and the shapes of the heads they read."""
    return sorted(SHARED_BODY.glob("*.py")) + sorted(SHARED_BODY.glob("*.gd")) + [ROOT / "assets" / "shared_body" / "heads.npz"]


def shared_body_packs(brief):
    """Every pack file the character is built from, as (path on disk, sources.json pack)."""
    return [(ROOT / shared_body_catalog.PACKS[pack] / inside, pack) for pack, inside in shared_body_catalog.files_used(brief["parts"])]


def outfit_stretch_limit():
    """The art bible's outfit_stretch_p99_ratio (Judge tolerances), its only source."""
    m = re.search(r"^\| `outfit_stretch_p99_ratio` \| ([0-9.]+) \|", ART_BIBLE.read_text(), re.M)
    if not m:
        raise PipelineError("docs/art-bible.md has no outfit_stretch_p99_ratio row under Judge tolerances")
    return float(m.group(1))


def shared_body_stretch_errors(report, clips):
    """Clips where the soft clothes stretch further than the artist's own weights allow."""
    mine, artist, limit = report.get("stretch_p99") or {}, report.get("stretch_p99_artist") or {}, outfit_stretch_limit()
    errs = [f"no stretch measured for clip {c!r}" for c in clips if c not in mine or c not in artist]
    return errs + [f"stretch in {c}: p99 {mine[c]} is over {limit} x the artist's {artist[c]}"
                   for c in clips if c in mine and c in artist and mine[c] > limit * artist[c]]


def shared_body_source_errors(brief, sources=None, check_files=True):
    """Its packs must be CC0 and recorded, and each file it's built from must match its recorded hash (when on disk)."""
    sources = sources if sources is not None else load_sources()
    aid, errs = brief["asset_id"], []
    entry = sources["assets"].get(aid)
    if entry is None:
        return [f"{aid}: no entry in assets/sources.json"]
    recorded = {f["file"]: f for f in entry.get("files", [])}
    used = {rel(p): pack for p, pack in shared_body_packs(brief)}
    if set(recorded) != set(used):
        errs.append(f"{aid}: assets/sources.json files differ from the brief's parts: {sorted(set(recorded) ^ set(used))}")
    for pack in sorted(set(used.values())):
        lic = (sources["packs"].get(pack) or {}).get("license")
        if lic not in ALLOWED_LICENSES:
            errs.append(f"{aid}: pack {pack} licence {lic!r} is not allowed (only {', '.join(ALLOWED_LICENSES)})")
    for path, f in recorded.items():
        if check_files and (ROOT / path).exists() and sha256(ROOT / path) != f["sha256"]:
            errs.append(f"{aid}: {path} doesn't match its recorded SHA-256")
    return errs


def shared_body_errors(brief, manifest):
    """Why a shared-body character may not ship: never built, over the stretch limit, provenance, or built from an
    older brief, script or skeleton. (Clips aren't checked here: a clip change re-runs the clean stage locally.)"""
    built = manifest["stages"].get("clean", {})
    glb = MESHES / f"{brief['asset_id']}.glb"
    if not built or not glb.exists():
        return [f"{brief['asset_id']}: no mesh yet; run --stage clean"]
    now_at = {rel(p): sha256(p) for p in [brief["_path"], ROOT / brief["skeleton"], glb] + shared_body_scripts()}
    was = {r["path"]: r["sha256"] for r in built.get("inputs", []) + built.get("outputs", [])}
    stale = sorted(p for p, h in now_at.items() if was.get(p) != h)
    errs = [f"stale: {', '.join(stale)} changed since the mesh was built; run --stage all"] if stale else []
    return (errs + shared_body_stretch_errors(built.get("report") or {}, brief["animations"])
            + shared_body_source_errors(brief, check_files=False) + cast.errors(brief, cast.committed()) + cast.scene_errors(brief))


def source_file_ok(brief):
    """A sourced asset's file is a download under .downloads/, or, for a derived asset (brief
    `derived_from`: a sourced asset a vendor reworked, such as Tripo rigging a CC0 creature), the vendor's
    output under the gitignored .tripo-out/. Either way it's a local, uncommitted file in a known format."""
    v = brief.get("source_file")
    roots = (".downloads/", ".tripo-out/") if brief.get("derived_from") else (".downloads/",)
    return isinstance(v, str) and v.startswith(roots) and Path(v).suffix.lower() in SOURCE_FORMATS


def derived_errors(aid, brief, entry):
    """A derived asset's sources.json entry records `derived`: {"from": <asset id>, "steps": [{tool, type,
    task_id, credits}, ...]}, so the vendor work and its cost stay traceable to the CC0 original."""
    d = entry.get("derived")
    if not brief.get("derived_from"):
        return [f"{aid}: assets/sources.json has a 'derived' record but the brief has no derived_from"] if d else []
    if not isinstance(d, dict):
        return [f"{aid}: derived asset needs a 'derived' record in assets/sources.json (from, steps)"]
    errs = []
    if d.get("from") != brief["derived_from"]:
        errs.append(f"{aid}: sources.json says derived from {d.get('from')!r}, the brief {brief['derived_from']!r}")
    steps = d.get("steps")
    if not (isinstance(steps, list) and steps):
        errs.append(f"{aid}: derived record needs at least one step")
    for i, st in enumerate(steps or []):
        missing = [k for k in ("tool", "type", "task_id", "credits") if not isinstance(st, dict) or k not in st]
        if missing:
            errs.append(f"{aid}: derived step {i} lacks {missing}")
    return errs


def orientation(brief):
    """How the clean stage orients a prop: generated props align their principal axis to +Z; sourced
    kit pieces keep the kit's axes (a wall or stair is authored on the kit's grid, facing -Y in Blender)."""
    return brief.get("orientation") or ("source" if is_sourced(brief) else "principal_axis")


PART_KEYS = ("select", "bind", "offset_mm", "skirt", "cover")
PART_MAX_OFFSET_MM = 10
# How the proxy takes the rig's weights: Blender's Data Transfer, or matched-then-inpainted (blender_cleanup.py)
PART_TRANSFERS = ("data_transfer", "inpaint")


def part_ranks(select):
    """Size ranks (1 = the shell with most triangles) from a part's `select`: `rank 1`, `rank 3-4`, `rank 2,5`."""
    m = re.fullmatch(r"rank ([0-9,\- ]+)", str(select).strip())
    if not m:
        raise PipelineError(f"part select {select!r} must be 'rank <n>', 'rank <a>-<b>' or 'rank <a>,<b>'")
    ranks = []
    for piece in m.group(1).replace(" ", "").split(","):
        lo, _, hi = piece.partition("-")
        if not lo.isdigit() or (hi and not hi.isdigit()):
            raise PipelineError(f"part select {select!r}: bad rank {piece!r}")
        a, b = int(lo), int(hi or lo)
        if a < 1 or b < a:
            raise PipelineError(f"part select {select!r}: ranks start at 1 and run low to high")
        ranks.extend(range(a, b + 1))
    return ranks


def parts_errors(b):
    """Errors in a brief's `parts`: characters built from separate shells (a body plus garment shells).
    The clean stage keeps the rig's weights on keep shells, copies weights onto transfer shells from the
    keep shells (or, with none, from one continuous voxel proxy of the transfer shells), and binds
    rigid:<bone> shells at weight 1.0. CLAUDE.md -> Rigging & Animation, fourth exception."""
    parts = b.get("parts")
    if parts is None:
        return []
    if b.get("type") != "character":
        return ["'parts' applies to characters only"]
    if b.get("rigid_parts"):
        return ["'parts' and 'rigid_parts' are two ways to bind shells; use one"]
    if not (isinstance(parts, list) and parts and all(isinstance(p, dict) for p in parts)):
        return ["'parts' must be a list of {select, bind, offset_mm} mappings"]
    errors, seen = [], {}
    for k, p in enumerate(parts, 1):
        extra = sorted(set(p) - set(PART_KEYS))
        if extra:
            errors.append(f"part {k}: unknown keys {extra} (allowed: {list(PART_KEYS)})")
        try:
            for r in part_ranks(p.get("select")):
                if r in seen:
                    errors.append(f"part {k}: rank {r} is already selected by part {seen[r]}")
                seen[r] = k
        except PipelineError as e:
            errors.append(f"part {k}: {e}")
        bind = p.get("bind")
        if not (bind in ("keep", "transfer") or (isinstance(bind, str) and re.fullmatch(r"rigid:[A-Za-z0-9_:]+", bind))):
            errors.append(f"part {k}: bind must be keep, transfer or rigid:<bone> (got {bind!r})")
        for flag in ("skirt", "cover"):
            if flag in p and not isinstance(p[flag], bool):
                errors.append(f"part {k}: {flag} must be true or false")
        if p.get("skirt") and not b.get("skirt_reweight"):
            errors.append(f"part {k}: skirt marks the shells skirt_reweight grades; the brief doesn't set skirt_reweight")
        off = p.get("offset_mm", 0)
        if not (isinstance(off, (int, float)) and not isinstance(off, bool) and 0 <= off <= PART_MAX_OFFSET_MM):
            errors.append(f"part {k}: offset_mm must be 0-{PART_MAX_OFFSET_MM} (got {off!r})")
    if b.get("parts_transfer", "data_transfer") not in PART_TRANSFERS:
        errors.append(f"'parts_transfer' must be one of {list(PART_TRANSFERS)} (got {b['parts_transfer']!r})")
    if not any(p.get("bind") == "transfer" for p in parts):
        errors.append("parts: at least one part must bind by transfer (keep and rigid shells need nothing done)")
    return errors


def shading_errors(b):
    """Brief `smooth_shading: true` (art bible -> Shading): a continuous-skin character keeps the generator's
    smooth normals instead of the flat-over-30-degrees rule. Props, kit pieces and rigid-part characters
    stay flat (smooth hard surfaces read as inflated plastic: the Barrow-levy's belt looked like a tube)."""
    if "smooth_shading" not in b:
        return []
    if not isinstance(b["smooth_shading"], bool):
        return ["'smooth_shading' must be true or false"]
    if b["smooth_shading"] and b.get("type") != "character":
        return ["'smooth_shading' applies to continuous-skin characters only; props and kit pieces stay flat"]
    if b["smooth_shading"] and b.get("rigid_parts"):
        return ["'smooth_shading' is for continuous-skin characters; rigid-part characters stay flat-shaded"]
    return []


def load_brief(asset_id):
    path = BRIEFS / f"{asset_id}.yaml"
    if not path.exists():
        raise PipelineError(f"no brief at {path.relative_to(ROOT)} (every asset needs one; numbers come from docs/art-bible.md)")
    b = parse_brief_yaml(path.read_text(), path.relative_to(ROOT))
    errors = []

    def need(key, check, desc):
        if key not in b:
            errors.append(f"missing '{key}'")
        elif not check(b[key]):
            errors.append(f"'{key}' must be {desc} (got {b[key]!r})")

    is_pos_int = lambda v: isinstance(v, int) and not isinstance(v, bool) and v > 0
    is_pos_num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0
    sourced = is_sourced(b)
    scripted = is_scripted(b)
    shared = is_shared_body(b)
    gear = is_gear(b)
    if "source" in b and b["source"] not in ("download", "scripted", "shared_body", "gear"):
        errors.append(f"'source' must be download, scripted, shared_body or gear (or absent for generated assets); got {b['source']!r}")
    need("asset_id", lambda v: v == asset_id, f"'{asset_id}' (the file name)")
    need("type", lambda v: v in ("character", "prop"), "character or prop")
    need("brief", lambda v: isinstance(v, str) and v.strip(), "non-empty text")
    if not (scripted or shared or gear):
        need("prompt", lambda v: isinstance(v, str) and v.strip(), "non-empty text")
    need("triangle_budget", is_pos_int, "a positive integer (from docs/art-bible.md)")
    need("texture_size", lambda v: is_pos_int(v) and v & (v - 1) == 0, "a power of two")
    need("palette", lambda v: isinstance(v, list) and v, "a non-empty list")
    if scripted:
        errors.extend(scripted_brief_errors(b))
    elif shared:
        errors.extend(shared_body_brief_errors(b))
        need("target_size_m", is_pos_num, "a positive number")
    elif gear:
        errors.extend(gear_catalog.brief_errors(b))
    elif sourced:
        # Downloaded kit pieces (the asset-pipeline skill -> Sourced assets): no Tripo fields; provenance
        # instead. The licence itself is checked against assets/sources.json by source_errors().
        need("pack", lambda v: isinstance(v, str) and re.fullmatch(r"[a-z0-9_]+", v), "a pack id (lowercase, underscores)")
        need("source_url", lambda v: isinstance(v, str) and v.startswith("https://"), "an https URL")
        need("author", lambda v: isinstance(v, str) and v.strip(), "non-empty text")
        need("license", lambda v: isinstance(v, str) and v.strip(), "an SPDX licence id")
        need("source_file", lambda v: source_file_ok(b),
             f"a path under .downloads/<pack>/ (or .tripo-out/ with derived_from) ending in one of {sorted(SOURCE_FORMATS)}")
        if "derived_from" in b and not (isinstance(b["derived_from"], str) and b["derived_from"].strip()):
            errors.append("'derived_from' must name the sourced asset this one was derived from")
        need("pivot", lambda v: v in ("base", "center", "source"), "base, center or source (keep the kit's origin)")
        if b.get("type") == "character":
            errors.append("sourced characters aren't supported: rigging a downloaded character is the user's call")
        if ("target_size_m" in b) == ("source_scale" in b):
            errors.append("give exactly one of 'target_size_m' (fit to a size) or 'source_scale' (a kit's uniform "
                          "scale, which keeps its grid)")
        for k in ("target_size_m", "source_scale"):
            if k in b and not is_pos_num(b[k]):
                errors.append(f"'{k}' must be a positive number (got {b[k]!r})")
        if b.get("atlas") and not (isinstance(b["atlas"], str) and b.get("atlas_source")):
            errors.append("'atlas' needs 'atlas_source' (the downloaded atlas image it's corrected from)")
        for k in ("source_glb", "tripo_model", "face_limit"):
            if k in b:
                errors.append(f"'{k}' is for generated assets; a sourced asset has source_file instead")
    else:
        need("face_limit", is_pos_int, "a positive integer")
        need("tripo_model", lambda v: isinstance(v, str) and re.fullmatch(r"[A-Za-z0-9.]+-\d{8}", v),
             "a pinned Tripo wire version such as P1-20260311 (not an alias; don't rely on CLI auto-selection)")
        need("target_size_m", is_pos_num, "a positive number")
        need("pivot", lambda v: v in ("base", "center"), "base or center")
        for k in ("orientation", "source_scale", "atlas", "atlas_source"):
            if k in b:
                errors.append(f"'{k}' applies to sourced assets (source: download) only")
    if "orientation" in b and b["orientation"] not in ("source", "principal_axis"):
        errors.append("'orientation' must be source (keep the kit's axes) or principal_axis")
    if b.get("type") == "prop" and orientation(b) == "principal_axis" and not scripted:
        need("tip_end", lambda v: v in ("top", "bottom", "symmetric"),
             "top, bottom or symmetric (where the prop's thinner end sits after placement)")
    if isinstance(b.get("palette"), list):
        unknown = [c for c in b["palette"] if c not in art_bible_palette()]
        if unknown:
            errors.append(f"palette colors not in docs/art-bible.md: {unknown}")
    for flag in ("rigid_parts", "skirt_reweight"):
        if flag in b and not isinstance(b[flag], bool):
            errors.append(f"'{flag}' must be true or false")
        if b.get(flag) and b.get("type") != "character":
            errors.append(f"'{flag}' applies to characters only")
    if not (shared or gear):
        errors.extend(parts_errors(b))
    errors.extend(shading_errors(b))
    for opt in ("animations", "exclude_objects", "texture_overlays"):
        if opt in b and not (isinstance(b[opt], list) and all(isinstance(x, str) for x in b[opt])):
            errors.append(f"'{opt}' must be a list of names")
    for ov in b.get("texture_overlays") or []:
        if not (ROOT / ov).exists() or not (ROOT / ov).with_suffix(".json").exists():
            errors.append(f"texture overlay {ov} (and its .json sidecar) must exist; make it with scripts/make_texture_overlay.py")
    # source_file and atlas_source live in the gitignored .downloads/, so CI can't see them: the model and
    # clean stages check them instead. The corrected atlas is built by the clean stage (ensure_atlas), and
    # sources_manifest_errors checks it's committed.
    for opt in ("source_glb", "socket_map", "bone_map", "skeleton", "library"):
        if b.get(opt) and not (ROOT / b[opt]).exists():
            errors.append(f"'{opt}' points at a missing file: {b[opt]}")
    if errors:
        raise PipelineError(f"invalid brief {path.relative_to(ROOT)}:\n  - " + "\n  - ".join(errors))
    b["_path"] = path
    return b


# ── Files, hashes, tool versions ──────────────────────────────────────────────

def rel(p):
    return str(Path(p).resolve().relative_to(ROOT))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def file_record(path):
    return {"path": rel(path), "sha256": sha256(path)}


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def tool_path(env_var, name, fallback):
    return os.environ.get(env_var) or shutil.which(name) or fallback


BLENDER = tool_path("BLENDER", "blender", "/Applications/Blender.app/Contents/MacOS/Blender")
GODOT = tool_path("GODOT", "godot", "/Applications/Godot.app/Contents/MacOS/Godot")
_versions = None


def tool_versions():
    global _versions
    if _versions is None:
        def first_line(cmd):
            try:
                out = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
                lines = (out.stdout or out.stderr).strip().splitlines()
                return lines[0].strip() if lines else None
            except (OSError, subprocess.TimeoutExpired):
                return None
        _versions = {
            "python": platform.python_version(),
            "blender": first_line([BLENDER, "--version"]),
            "godot": first_line([GODOT, "--version"]),
            # `tripo --version` is local and free; null means the CLI isn't installed.
            "tripo": first_line(["tripo", "--version"]) if shutil.which("tripo") else None,
        }
    return _versions


# ── Manifest ──────────────────────────────────────────────────────────────────

def manifest_path(asset_id):
    return MANIFESTS / f"{asset_id}.json"


def load_manifest(asset_id):
    p = manifest_path(asset_id)
    if p.exists():
        return json.loads(p.read_text())
    return {"asset_id": asset_id, "stages": {}}


def save_manifest(m):
    MANIFESTS.mkdir(parents=True, exist_ok=True)
    m["total_cost_credits"] = sum((s.get("actual_cost_credits") or 0) for s in m["stages"].values())
    m["updated_at"] = now()
    p = manifest_path(m["asset_id"])
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(m, indent=2) + "\n")
    os.replace(tmp, p)


def up_to_date(entry, inputs, outputs):
    """A stage is current when it last passed and every recorded input/output hash still matches disk."""
    if not entry or entry.get("status") != "ok":
        return False
    want = sorted((r["path"], r["sha256"]) for r in entry.get("inputs", []) + entry.get("outputs", []))
    try:
        have = sorted((rel(p), sha256(p)) for p in inputs + outputs)
    except FileNotFoundError:
        return False
    return want == have


def record(m, stage, status, inputs, outputs, message, **extra):
    m["stages"][stage] = {
        "status": status,
        "timestamp": now(),
        "inputs": [file_record(p) for p in inputs if Path(p).exists()],
        "outputs": [file_record(p) for p in outputs if Path(p).exists()],
        "tool_versions": tool_versions(),
        "message": message,
        "actual_cost_credits": extra.pop("actual_cost_credits", 0),
        **extra,
    }


# ── Sourced assets: assets/sources.json (provenance and licence) ─────────────

SOURCES = ROOT / "assets" / "sources.json"
# CC0 only (docs/plans/phase-a/a4-asset-import.md): widening this list is the user's decision, and any
# other licence also needs attribution handling this pipeline doesn't have.
ALLOWED_LICENSES = ("CC0-1.0",)
SOURCE_ENTRY_KEYS = ("pack", "source_url", "author", "license", "pack_version", "source_file", "source_sha256")


def load_sources(path=None):
    p = Path(path) if path else SOURCES
    if not p.exists():
        return {"packs": {}, "assets": {}}
    data = json.loads(p.read_text())
    data.setdefault("packs", {})
    data.setdefault("assets", {})
    return data


def save_sources(data, path=None):
    p = Path(path) if path else SOURCES
    data = {**data, "packs": dict(sorted(data["packs"].items())), "assets": dict(sorted(data["assets"].items()))}
    p.write_text(json.dumps(data, indent=2) + "\n")


def source_errors(brief, sources=None, check_files=True):
    """Why a sourced asset may not ship: no sources.json entry, a licence outside ALLOWED_LICENSES (in the
    entry, its pack or the brief), provenance that disagrees with the brief, or (when the download is on
    disk) a source file whose SHA-256 differs from the recorded one. Empty for generated assets."""
    if not is_sourced(brief):
        return []
    sources = sources if sources is not None else load_sources()
    aid, errs = brief["asset_id"], []
    entry = sources["assets"].get(aid)
    if entry is None:
        return [f"{aid}: no entry in assets/sources.json (every sourced asset needs one: URL, author, licence, "
                "pack version and the source file's SHA-256)"]
    missing = [k for k in SOURCE_ENTRY_KEYS if not entry.get(k)]
    if missing:
        errs.append(f"{aid}: assets/sources.json entry lacks {missing}")
    for label, lic in (("sources.json entry", entry.get("license")), ("brief", brief.get("license")),
                       ("pack", (sources["packs"].get(entry.get("pack")) or {}).get("license"))):
        if lic not in ALLOWED_LICENSES:
            errs.append(f"{aid}: {label} licence {lic!r} is not allowed (only {', '.join(ALLOWED_LICENSES)})")
    if entry.get("pack") not in sources["packs"]:
        errs.append(f"{aid}: pack {entry.get('pack')!r} has no entry under 'packs' in assets/sources.json")
    for k in ("pack", "source_url", "author", "license", "source_file"):
        if entry.get(k) != brief.get(k):
            errs.append(f"{aid}: brief {k} {brief.get(k)!r} doesn't match assets/sources.json {entry.get(k)!r}")
    errs += derived_errors(aid, brief, entry)
    if entry.get("source_sha256") and not re.fullmatch(r"[0-9a-f]{64}", entry["source_sha256"]):
        errs.append(f"{aid}: source_sha256 isn't a SHA-256")
    src = ROOT / brief["source_file"]
    if check_files and src.exists() and entry.get("source_sha256") and sha256(src) != entry["source_sha256"]:
        errs.append(f"{aid}: {brief['source_file']} doesn't match its recorded SHA-256 (the download changed; "
                    "re-import the pack with scripts/tools/import_pack.py)")
    return errs


def sources_manifest_errors(sources=None, briefs=None):
    """Whole-manifest check (CI): every sourced brief passes source_errors, and every entry has a brief."""
    sources = sources if sources is not None else load_sources()
    briefs = briefs if briefs is not None else [load_brief(p.stem) for p in sorted(BRIEFS.glob("*.yaml"))]
    errs = []
    for b in briefs:
        errs += (shared_body_source_errors if is_shared_body(b) or is_gear(b) else source_errors)(b, sources, check_files=False)
    for b in briefs:
        if is_sourced(b) and b.get("atlas") and not (ROOT / b["atlas"]).exists():
            errs.append(f"{b['asset_id']}: shared atlas {b['atlas']} isn't committed (the clean stage builds it)")
    sourced_ids = {b["asset_id"] for b in briefs if is_sourced(b) or is_shared_body(b) or is_gear(b)}
    errs += [f"{aid}: assets/sources.json entry has no sourced brief" for aid in sorted(set(sources["assets"]) - sourced_ids)]
    for name, pack in sources["packs"].items():
        if pack.get("license") not in ALLOWED_LICENSES:
            errs.append(f"pack {name}: licence {pack.get('license')!r} is not allowed (only {', '.join(ALLOWED_LICENSES)})")
    return errs


# ── Tripo attempt files (written by the tripo skill; read-only here) ─────────

BAD_STATUSES = ("rejected", "lost", "failed")


def tripo_attempts(asset_id, kind, patterns):
    """Attempts under .tripo-out/<asset-id>/<kind>-<n>/, each with an optional <kind>-<n>.spend.json."""
    base = TRIPO_OUT / asset_id
    attempts = []
    if not base.exists():
        return attempts
    for d in base.iterdir():
        match = re.fullmatch(rf"{kind}-(\d+)", d.name)
        if not (d.is_dir() and match):
            continue
        spend_path = base / f"{d.name}.spend.json"
        spend = json.loads(spend_path.read_text()) if spend_path.exists() else None
        files = sorted(f for pat in patterns for f in d.rglob(pat))
        attempts.append({"n": int(match.group(1)), "dir": d, "files": files, "spend": spend, "spend_path": spend_path})
    return sorted(attempts, key=lambda a: a["n"])


def attempt_costs(attempts):
    total, unknown = 0, []
    for a in attempts:
        spent = (a["spend"] or {}).get("actual_spend")
        if spent is None:
            unknown.append(a["dir"].name)
        else:
            total += spent
    return total, unknown


def cost_check(attempts):
    """Per-attempt estimate vs actual balance difference, to judge how far the estimate can be trusted."""
    rows = []
    for a in attempts:
        sp = a["spend"] or {}
        est, act, cli = sp.get("estimate_credits"), sp.get("actual_spend"), sp.get("cli_reported_credits")
        rows.append({"attempt": a["dir"].name, "status": sp.get("status"), "estimate_credits": est,
                     "actual_balance_delta": act, "cli_reported_credits": cli,
                     "estimate_error": (act - est) if isinstance(act, (int, float)) and isinstance(est, (int, float)) else None})
    return rows


def spend_fields(attempts):
    """Cost and provenance fields every Tripo-backed stage records."""
    cost, unknown = attempt_costs(attempts)
    return {"actual_cost_credits": cost, "cost_unknown_attempts": unknown, "cost_check": cost_check(attempts),
            "tripo_attempts": [a["spend"] for a in attempts if a["spend"]]}


def is_usable(a):
    return bool(a["files"]) and (a["spend"] or {}).get("status") not in BAD_STATUSES


def usable(attempts):
    ok = [a for a in attempts if is_usable(a)]
    return ok[-1] if ok else None


def tripo_params(brief):
    return {"pbr": False, "texture": True, "face_limit": brief["face_limit"]}


def param_flags(params):
    fmt = lambda v: str(v).lower() if isinstance(v, bool) else str(v)
    return " ".join(f"--param {shlex.quote(f'{k}={fmt(v)}')}" for k, v in params.items())


def next_attempt_dir(asset_id, kind, attempts, offset=0):
    n = (attempts[-1]["n"] + 1 if attempts else 1) + offset
    return f".tripo-out/{asset_id}/{kind}-{n}"


def require_tripo_reason(brief, stage):
    """Every paid command is printed behind this gate: Tripo is the fallback, so the brief must say why the free
    routes don't fit. It doesn't replace the user's credit confirmation (the tripo skill asks for that)."""
    reason = brief.get("tripo_reason")
    if not isinstance(reason, str) or not reason.strip() or "\n" in reason:
        raise PipelineError(
            f"{stage}: refusing to print a paid tripo command: {rel(brief['_path'])} has no 'tripo_reason'. Tripo is the "
            "fallback. Use the first free route that fits (.claude/skills/asset-pipeline/SKILL.md -> Pick the route first): "
            "scripted (props, level pieces), the shared body (humans), then a sourced CC0 mesh. If none can make this "
            "asset, add one line to the brief, tripo_reason: \"<what was tried, or why each can't>\", and re-run.")
    print(f"{stage}: Tripo fallback, because: {reason.strip()}")


def tripo_command(*parts):
    return " ".join(p for p in parts if p)


def spend_input(a, subcommand):
    """The input file in the attempt's recorded command (`tripo generate <subcommand> <input> ...`), resolved.
    That command is how a multiview sheet is tied to the concept it came from."""
    cmd = (a["spend"] or {}).get("command")
    if not cmd:
        return None
    argv = shlex.split(cmd)
    try:
        return (ROOT / argv[argv.index(subcommand) + 1]).resolve()
    except (ValueError, IndexError):
        return None


# ── Concept images and approval ───────────────────────────────────────────────

def concept_params(brief, concept_model):
    """Characters get the T-pose template and a portrait frame; props get neither."""
    if brief["type"] != "character":
        return {}
    return {"template": "t_pose", **CONCEPT_MODELS[concept_model]["portrait"]}


def concept_image(a):
    """The one concept image in a concept attempt. The CLI also writes preview.png as a copy of it."""
    imgs = [f for f in a["files"] if f.name != "preview.png"] or a["files"]
    if len(imgs) != 1:
        raise PipelineError(f"{rel(a['dir'])} holds {len(imgs)} images {[f.name for f in imgs]}; expected one concept image")
    return imgs[0]


def find_attempt(attempts, kind, n):
    a = next((a for a in attempts if a["n"] == n), None)
    if a is None or not a["files"]:
        raise PipelineError(f"no image in {kind}-{n}")
    if not is_usable(a):
        raise PipelineError(f"{kind}-{n} is marked {a['spend']['status']}")
    return a


def approved_concept(brief, m):
    """(image path, None) when the recorded approval still matches the file on disk, else (None, reason)."""
    ap = m.get("concept_approval")
    if not ap:
        return None, "no concept approved yet"
    p = ROOT / ap["image"]["path"]
    if not p.exists():
        return None, f"the approved image {ap['image']['path']} is missing"
    if sha256(p) != ap["image"]["sha256"]:
        return None, f"the approved image {ap['image']['path']} changed after approval"
    spend_path = TRIPO_OUT / brief["asset_id"] / f"{ap['attempt']}.spend.json"
    status = json.loads(spend_path.read_text()).get("status") if spend_path.exists() else None
    if status in BAD_STATUSES:
        return None, f"{ap['attempt']} was marked {status} after approval"
    return p, None


def approve_concept(brief, m, n):
    """Records the user's approval of concept-<n>. Run only when the user has approved it in chat."""
    a = find_attempt(tripo_attempts(brief["asset_id"], "concept", IMAGE_PATTERNS), "concept", n)
    img = concept_image(a)
    sp = a["spend"] or {}
    m["concept_approval"] = {"attempt": a["dir"].name, "image": file_record(img), "approved_at": now(),
                             "approved_by": "user", "concept_model": sp.get("model_version"),
                             "prompt": sp.get("prompt"), "command": sp.get("command")}
    print(f"concept: approved {a['dir'].name} ({rel(img)}). Next: --stage multiview")


def model_on_disk(brief):
    return resolve_model(brief)[0] is not None


# ── Stages ────────────────────────────────────────────────────────────────────

def stage_concept(brief, m, args):
    """Stops the pipeline until the user approves a concept: iteration belongs at the image stage."""
    if is_sourced(brief) or is_scripted(brief) or is_shared_body(brief) or is_gear(brief):
        return stage_not_needed(brief, m, args, "concept")
    aid = brief["asset_id"]
    attempts = tripo_attempts(aid, "concept", IMAGE_PATTERNS)
    approved, why = approved_concept(brief, m)
    inputs = [brief["_path"], ART_BIBLE] + [a["spend_path"] for a in attempts if a["spend_path"].exists()]
    model = args.concept_model
    params = concept_params(brief, model)

    def save(status, msg, outputs=(), **extra):
        if not args.dry_run:
            record(m, "concept", status, inputs, list(outputs), msg, concept_model=model, params=params,
                   approval=m.get("concept_approval") if approved else None, **spend_fields(attempts), **extra)

    if args.refine is not None:
        require_tripo_reason(brief, "concept")
        src = concept_image(find_attempt(attempts, "concept", args.refine))
        prompt = compose_prompt(brief, "refine", args.edit)
        cmd = tripo_command("tripo generate image-to-image", shlex.quote(rel(src)), f"--model {model}",
                            f"--prompt {shlex.quote(prompt)}", param_flags(params),
                            f"-o {next_attempt_dir(aid, 'concept', attempts)} --no-open --json")
        print(f"concept: refine concept-{args.refine} through the tripo skill, then review the result:\n  {cmd}")
        save("awaiting", f"waiting on a Tripo refine of concept-{args.refine}", prompt=prompt, suggested_commands=[cmd])
        return EXIT_AWAITING

    candidates = [a for a in attempts if is_usable(a)]
    if args.variants is None and model_on_disk(brief):
        status, msg, outputs = "ok", "not needed: the base mesh is already on disk", []
    elif args.variants is None and approved:
        status, msg, outputs = "ok", f"approved {m['concept_approval']['attempt']} ({rel(approved)})", [approved]
    elif args.variants is None and candidates:
        print(f"concept: waiting on the user's approval ({why}). Show the user each candidate, then run "
              f"`--approve-concept N` only after they approve one in chat:")
        for a in candidates:
            print(f"  concept-{a['n']}: {rel(concept_image(a))}  "
                  f"({(a['spend'] or {}).get('model_version') or 'no spend record'})")
        print("  More options: --variants K (new concepts), --refine N --edit TEXT (image-to-image on concept-N)")
        save("awaiting_approval", f"waiting on the user's approval of one of {[a['dir'].name for a in candidates]}")
        return EXIT_AWAITING_APPROVAL
    else:
        require_tripo_reason(brief, "concept")
        prompt = compose_prompt(brief, "concept")
        cmds = [tripo_command("tripo generate text-to-image", shlex.quote(prompt), f"--model {model}",
                              param_flags(params), f"-o {next_attempt_dir(aid, 'concept', attempts, i)} --no-open --json")
                for i in range(args.variants or 1)]
        print("concept: generate through the tripo skill (one paid call each), then review with the user:\n  "
              + "\n  ".join(cmds))
        save("awaiting", "waiting on a Tripo concept run", prompt=prompt, suggested_commands=cmds)
        return EXIT_AWAITING

    if not args.force and up_to_date(m["stages"].get("concept"), inputs, outputs):
        print("concept: up to date")
        return EXIT_OK
    print(f"concept: {msg}")
    save(status, msg, outputs, prompt=(m.get("concept_approval") or {}).get("prompt") if approved else None)
    return EXIT_OK


def current_sheet(brief, m):
    """(attempt, views, attempts, reason) for the newest usable multiview sheet made from the approved concept."""
    attempts = tripo_attempts(brief["asset_id"], "multiview", IMAGE_PATTERNS)
    approved, why = approved_concept(brief, m)
    if not approved:
        return None, {}, attempts, why
    made_from = [a for a in attempts if is_usable(a) and spend_input(a, "image-to-multiview") == approved.resolve()]
    if not made_from:
        return None, {}, attempts, "no multiview sheet from the approved concept yet"
    pick = made_from[-1]
    views = {}
    for f in pick["files"]:
        hit = re.search(r"(front|left|back|right)_view", f.name)
        if hit and hit.group(1) not in views:
            views[hit.group(1)] = f
    return pick, views, attempts, None


def stage_not_needed(brief, m, args, stage):
    """Sourced and scripted assets skip the generation stages: nothing is generated, so there's nothing to spend on."""
    msg = ("not needed: the clean stage builds it (source: %s)" % brief["source"] if is_scripted(brief) or is_shared_body(brief) or is_gear(brief) else
           "not needed: sourced asset (source: download); no concept, colour correction uses the palette")
    if m["stages"].get(stage, {}).get("message") != msg:
        print(f"{stage}: {msg}")
        if not args.dry_run:
            record(m, stage, "ok", [], [], msg)
    else:
        print(f"{stage}: up to date")
    return EXIT_OK


def stage_multiview(brief, m, args):
    if is_sourced(brief) or is_scripted(brief) or is_shared_body(brief) or is_gear(brief):
        return stage_not_needed(brief, m, args, "multiview")
    aid = brief["asset_id"]
    approved, why = approved_concept(brief, m)
    pick, views, attempts, reason = current_sheet(brief, m)
    inputs = ([approved] if approved else []) + [a["spend_path"] for a in attempts if a["spend_path"].exists()]
    outputs = [views[v] for v in VIEWS if v in views]

    def save(status, msg, **extra):
        if not args.dry_run:
            record(m, "multiview", status, inputs, outputs, msg, **spend_fields(attempts), **extra)

    if model_on_disk(brief):
        status, msg = "ok", "not needed: the base mesh is already on disk"
    elif not approved:
        print(f"multiview: waiting on the user's concept approval ({why}); run --stage concept")
        return EXIT_AWAITING_APPROVAL
    elif pick is None:
        require_tripo_reason(brief, "multiview")
        cmd = tripo_command("tripo generate image-to-multiview", shlex.quote(rel(approved)),
                            f"-o {next_attempt_dir(aid, 'multiview', attempts)} --no-open --json")
        print(f"multiview: {reason}. Generate it through the tripo skill:\n  {cmd}")
        save("awaiting", "waiting on a Tripo multiview run", suggested_command=cmd)
        return EXIT_AWAITING
    elif "front" not in views or len(views) < 2:
        msg = f"{pick['dir'].name} has views {sorted(views)}; multiview-to-3D needs front plus at least one more"
        print(f"multiview: FAIL: {msg}")
        save("failed", msg)
        return EXIT_CHECK_FAILED
    else:
        status, msg = "ok", f"sheet {pick['dir'].name} from {m['concept_approval']['attempt']}: {', '.join(v for v in VIEWS if v in views)}"
    if not args.force and up_to_date(m["stages"].get("multiview"), inputs, outputs):
        print("multiview: up to date")
        return EXIT_OK
    print(f"multiview: {msg}")
    save(status, msg)
    return EXIT_OK


def resolve_model(brief):
    """Returns (model_path or None, attempts)."""
    if is_sourced(brief):
        src = ROOT / brief["source_file"]
        return (src if src.exists() else None), []
    if brief.get("source_glb"):
        return ROOT / brief["source_glb"], []
    attempts = tripo_attempts(brief["asset_id"], "attempt", ["*.glb"])
    pick = usable(attempts)
    return (pick["files"][0] if pick else None), attempts


def stage_model_sourced(brief, m, args):
    """Sourced assets: the model is the downloaded file. It must be on disk and match its SHA-256 in
    assets/sources.json, under an allowed licence; nothing is generated or paid for."""
    src = ROOT / brief["source_file"]
    if not src.exists():
        print(f"model: {brief['source_file']} isn't on disk. Download the pack (curl, official URL in "
              f"assets/sources.json) and re-run scripts/tools/import_pack.py")
        return EXIT_ERROR
    errs = source_errors(brief)
    inputs = [brief["_path"], SOURCES, src]
    if errs:
        msg = "; ".join(errs)
        print(f"model: FAIL: {msg}")
        if not args.dry_run:
            record(m, "model", "failed", inputs, [], msg)
        return EXIT_CHECK_FAILED
    if not args.force and up_to_date(m["stages"].get("model"), inputs, [src]):
        print("model: up to date")
        return EXIT_OK
    entry = load_sources()["assets"][brief["asset_id"]]
    msg = f"sourced {rel(src)} ({entry['license']}, {entry['author']}, {entry['pack']} {entry['pack_version']})"
    print(f"model: {msg}")
    if not args.dry_run:
        record(m, "model", "ok", inputs, [src], msg, prompt=None, params=None, source=entry)
    return EXIT_OK


def stage_model(brief, m, args):
    if is_scripted(brief) or is_shared_body(brief) or is_gear(brief):
        return stage_not_needed(brief, m, args, "model")
    if is_sourced(brief):
        return stage_model_sourced(brief, m, args)
    aid = brief["asset_id"]
    model, attempts = resolve_model(brief)
    params = tripo_params(brief)
    inputs = [brief["_path"], ART_BIBLE] + [a["spend_path"] for a in attempts if a["spend_path"].exists()]
    if model is None:
        # Image path only: multiview-to-3D from the approved concept's sheet, never text-to-3D.
        sheet, views, _, why = current_sheet(brief, m)
        if sheet is None or "front" not in views:
            print(f"model: no base mesh on disk, and no multiview sheet to build one from ({why or 'the sheet has no front view'}). "
                  "Run --stage concept, then --stage multiview.")
            return EXIT_AWAITING_APPROVAL if approved_concept(brief, m)[0] is None else EXIT_AWAITING
        require_tripo_reason(brief, "model")
        cmd = tripo_command("tripo make", " ".join(shlex.quote(rel(views[v])) for v in VIEWS if v in views),
                            f"--model {brief['tripo_model']}", param_flags(params),
                            f"-o {next_attempt_dir(aid, 'attempt', attempts)} --no-open --json")
        print("model: no base mesh on disk yet. Generate it through the tripo skill "
              "(free dry run, then user confirmation, then the paid run):\n  " + cmd)
        if not args.dry_run:
            record(m, "model", "awaiting", inputs, [], "waiting on a Tripo run", prompt=None, params=params,
                   tripo_model=brief.get("tripo_model"), source_views=[file_record(views[v]) for v in VIEWS if v in views],
                   suggested_command=cmd, **spend_fields(attempts))
            save_manifest(m)
        return EXIT_AWAITING
    if not args.force and up_to_date(m["stages"].get("model"), inputs, [model]):
        print("model: up to date")
        return EXIT_OK
    msg = f"existing source_glb {rel(model)}" if brief.get("source_glb") else f"Tripo download {rel(model)}"
    print(f"model: {msg}")
    if args.dry_run:
        return EXIT_OK
    picked = usable(attempts)
    fields = spend_fields(attempts)
    record(m, "model", "ok", inputs, [model], msg,
           # the prompt actually sent, if any (multiview-to-3D takes none)
           prompt=((picked or {}).get("spend") or {}).get("prompt"),
           params=None if brief.get("source_glb") else params, tripo_model=brief.get("tripo_model"),
           estimate_credits=sum((r["estimate_credits"] or 0) for r in fields["cost_check"]), **fields)
    return EXIT_OK


def stage_params(brief):
    keys = ("asset_id", "type", "face_limit", "triangle_budget", "texture_size", "target_size_m", "pivot",
            "palette", "socket_map", "bone_map", "animations", "exclude_objects", "tip_end", "rigid_parts", "skirt_reweight",
            "smooth_shading", "parts", "parts_transfer", "source", "source_scale")
    return {**{k: brief.get(k) for k in keys}, "orientation": orientation(brief)}


def run_tool(cmd, report_path, dry_run, label):
    print(f"{label}: " + " ".join(str(c) for c in cmd))
    if dry_run:
        return None
    report_path.parent.mkdir(parents=True, exist_ok=True)
    if report_path.exists():
        report_path.unlink()
    # A hung Godot or Blender (on macOS a fatal error waits at a modal alert) fails the stage, naming it
    blender = str(cmd[0]) == str(BLENDER)
    try:
        proc = godot_timeout.run(cmd, label, "BLENDER_TIMEOUT" if blender else "GODOT_TIMEOUT_RUN", 1800 if blender else 600,
                                 capture_output=True, text=True)
    except godot_timeout.ToolTimeout as e:
        raise PipelineError(str(e)) from None
    log = report_path.with_suffix(".log")
    log.write_text(proc.stdout + "\n--- stderr ---\n" + proc.stderr)
    if not report_path.exists():
        raise PipelineError(f"{label} wrote no report (exit {proc.returncode}); see {rel(log)}")
    return json.loads(report_path.read_text())


def work_dir(asset_id):
    return TRIPO_OUT / asset_id / "work"


def current_rig(brief, model):
    """(attempt, glb, attempts) for the newest usable rig-<n> whose spend record's command rigged this raw download."""
    attempts = tripo_attempts(brief["asset_id"], "rig", ["*.glb"])
    made_from = [a for a in attempts if is_usable(a) and spend_input(a, "rig") == Path(model).resolve()]
    pick = made_from[-1] if made_from else None
    return pick, (pick["files"][0] if pick else None), attempts


def needs_rig(brief):
    return brief["type"] == "character" and not (brief.get("source_glb") or is_sourced(brief) or is_shared_body(brief) or is_gear(brief))


def clean_input(brief):
    """What the clean stage reads: characters are rigged from the RAW download first (Tripo's rigger
    expects Tripo's +X orientation, and a cleaned, rotated GLB rig-checks as unriggable)."""
    model, _ = resolve_model(brief)
    if model is None or not needs_rig(brief):
        return model
    return current_rig(brief, model)[1]


def stage_rig(brief, m, args):
    aid = brief["asset_id"]
    if not needs_rig(brief):
        print(f"rig: not needed ({'existing source_glb' if brief.get('source_glb') else 'sourced asset' if is_sourced(brief) else 'built on the shared skeleton' if is_shared_body(brief) or is_gear(brief) else 'props have no skeleton'})")
        return EXIT_OK
    model, _ = resolve_model(brief)
    if model is None:
        print("rig: no raw download yet; run the model stage first")
        return EXIT_AWAITING
    pick, glb, attempts = current_rig(brief, model)
    inputs = [model] + [a["spend_path"] for a in attempts if a["spend_path"].exists()]
    rig_model = args.rig_model or RIG_MODEL
    params = {"rig_type": "biped", "spec": RIG_SPEC, "model": rig_model, "out_format": "glb"}

    def save(status, msg, outputs=(), **extra):
        if not args.dry_run:
            record(m, "rig", status, inputs, list(outputs), msg, params=params, **spend_fields(attempts), **extra)

    if pick is None:
        require_tripo_reason(brief, "rig")
        cmd = tripo_command("tripo anim rig", shlex.quote(rel(model)), "--rig-type biped", f"--spec {RIG_SPEC}",
                            "--out-format glb", param_flags({"model": rig_model}),
                            f"-o {next_attempt_dir(aid, 'rig', attempts)} --no-open --json")
        print("rig: the raw download isn't rigged yet. Rig-check it (free: `tripo anim check <glb>`), then run "
              "through the tripo skill:\n  " + cmd)
        save("awaiting", "waiting on a Tripo rig run", suggested_command=cmd)
        return EXIT_AWAITING
    if not args.force and up_to_date(m["stages"].get("rig"), inputs, [glb]):
        print("rig: up to date")
        return EXIT_OK
    msg = f"rigged {rel(glb)} from {rel(model)}"
    print(f"rig: {msg}")
    save("ok", msg, [glb])
    return EXIT_OK


def source_forward(task_json):
    """Which way a Tripo download faces, from the task.json the CLI writes beside it. Tripo exports
    along +x unless the request set export_orientation (API default), so a Tripo task without the
    parameter still has a known facing. None for anything that isn't a Tripo download."""
    if not task_json.exists():
        return None
    task_input = json.loads(task_json.read_text()).get("input") or {}
    if "export_orientation" in task_input:
        return {"axis": task_input["export_orientation"], "source": f"{rel(task_json)} export_orientation"}
    return {"axis": "+x", "source": f"Tripo API default ({rel(task_json)} sets no export_orientation)"}


def atlas_sidecar(atlas):
    return Path(atlas).with_suffix(".json")


def atlas_pieces(brief):
    """Every brief on the same shared atlas (the pack's imported pieces), sorted by id: the atlas's color
    correction is driven by the texels these pieces' UVs sample, so it's one decision for the pack."""
    out = []
    for path in sorted(BRIEFS.glob("*.yaml")):
        b = brief if path.stem == brief["asset_id"] else load_brief(path.stem)
        if is_sourced(b) and b.get("atlas") == brief["atlas"] and b.get("atlas_source") == brief["atlas_source"]:
            src = ROOT / b["source_file"]
            if not src.exists():
                raise PipelineError(f"{b['asset_id']}: {b['source_file']} isn't on disk; the shared atlas is corrected "
                                    "from every piece on it, so download the pack first")
            out.append({"asset_id": b["asset_id"], "source_file": b["source_file"], "sha256": sha256(src)})
    return out


def atlas_expected(brief):
    """What a shared atlas's sidecar must record for this brief to reuse the atlas."""
    return {"atlas_source": brief["atlas_source"], "texture_size": brief["texture_size"],
            "palette_targets": palette_targets(brief), "script_sha256": sha256(BLENDER_SCRIPT),
            "allow_darken": True, "footprint_pieces": atlas_pieces(brief)}


def ensure_atlas(brief, dry_run=False, force=False):
    """Kits share one texture atlas across many pieces (KayKit Dungeon Remastered: one 1024 px swatch atlas
    for ~200 pieces). The atlas is downscaled to texture_size and palette-corrected ONCE, into the committed
    brief['atlas'] PNG plus a JSON sidecar; every piece's clean stage then swaps its embedded copy for those
    exact pixels (after checking the piece really uses that atlas, by pixel hash), so all pieces carry an
    identical corrected texture. The correction is measured over the union of the UV footprints of every
    piece on the atlas (atlas_pieces), may darken as well as lift (sourced kits), and is applied to the
    whole atlas as one function of color, so it's deterministic per atlas and piece set: the same source,
    size, palette and pieces always give the same pixels. Rebuilt when any of those or the clean script
    change; adding a piece to the pack therefore rebuilds the atlas, and every piece's clean stage re-runs."""
    atlas, side = ROOT / brief["atlas"], atlas_sidecar(ROOT / brief["atlas"])
    src = ROOT / brief["atlas_source"]
    want = atlas_expected(brief)
    if not src.exists():
        raise PipelineError(f"atlas source {brief['atlas_source']} isn't on disk; download the pack first")
    want["atlas_source_sha256"] = sha256(src)
    if atlas.exists() and side.exists() and not force:
        have = json.loads(side.read_text())
        if all(have.get(k) == v for k, v in want.items()) and have.get("atlas_sha256") == sha256(atlas):
            return atlas
    print(f"clean: building the shared atlas {brief['atlas']} from {brief['atlas_source']}")
    if dry_run:
        return atlas
    wd = TRIPO_OUT / "_atlases" / atlas.stem
    wd.mkdir(parents=True, exist_ok=True)
    params_path, report_path = wd / "atlas-params.json", wd / "atlas-report.json"
    params_path.write_text(json.dumps({"texture_size": brief["texture_size"], "palette_targets": want["palette_targets"],
                                       "allow_darken": want["allow_darken"],
                                       "footprint_pieces": [str(ROOT / p["source_file"]) for p in want["footprint_pieces"]]}, indent=2))
    atlas.parent.mkdir(parents=True, exist_ok=True)
    cmd = [BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-P", BLENDER_SCRIPT, "--", "--atlas",
           "--input", src, "--output", atlas, "--params", params_path, "--report", report_path]
    report = run_tool(cmd, report_path, False, "clean (atlas)")
    if report.get("status") != "pass":
        raise PipelineError("atlas build failed: " + "; ".join(report.get("errors", [])))
    side.write_text(json.dumps({**want, "atlas_sha256": sha256(atlas), "source_pixels_sha256": report["source_pixels_sha256"],
                                "size_before": report["size_before"], "size_after": report["size_after"],
                                "footprint": [{"asset_id": p["asset_id"], "texels": f["texels"]}
                                              for p, f in zip(want["footprint_pieces"], report.get("footprint") or [])],
                                "palette_correction": report.get("palette_correction"),
                                "tool_versions": tool_versions(), "built_at": now()}, indent=2) + "\n")
    return atlas


def stage_build_scripted(brief, m, args):
    """Scripted assets' clean stage: the generator builds the mesh to its brief, so there's nothing to clean."""
    sys.path.insert(0, str(SCRIPTED))
    import build
    import check
    out = MESHES / f"{brief['asset_id']}.glb"
    inputs = scripted_inputs(brief)
    if not args.force and up_to_date(m["stages"].get("clean"), inputs, [out]):
        print("clean: up to date")
        return EXIT_OK
    print(f"clean: scripted_props/generators/{brief['generator']}.py, variant {brief['variant']}, seed {brief['seed']}")
    if args.dry_run:
        return EXIT_OK
    build.run_blender([brief], MESHES, build.ATLASES)
    results = check.check_brief(brief)
    errs = [f"{r['check']}: {r['detail']}" for r in results if not r["ok"]]
    count = int(next(r["detail"] for r in results if r["check"] == "triangles").split()[0])
    msg = "; ".join(errs) or f"built {rel(out)}"
    print(f"clean: {'FAIL' if errs else 'PASS'}: {msg}")
    record(m, "clean", "failed" if errs else "ok", inputs, [out], msg, params={k: brief[k] for k in ("generator", "variant", "seed", "atlas")},
           report={"status": "fail" if errs else "pass", "triangle_count": count, "checks": results})
    return EXIT_CHECK_FAILED if errs else EXIT_OK


def stage_build_shared_body(brief, m, args):
    """Shared-body characters' clean stage: Godot writes what the clips do to every joint, Blender assembles the parts."""
    aid = brief["asset_id"]
    out = MESHES / f"{aid}.glb"
    skeleton, library = ROOT / brief["skeleton"], ROOT / brief["library"]
    clips = [ROOT / p for p in re.findall(r'path="res://(data/animations/clips/[^"]+)"', library.read_text())]
    inputs = [brief["_path"], skeleton, library, ROOT / brief["bone_map"], BLENDER_SCRIPT] + clips + shared_body_scripts()
    if not args.force and up_to_date(m["stages"].get("clean"), inputs, [out]):
        print("clean: up to date")
        return EXIT_OK
    errs = shared_body_source_errors(brief) + cast.errors(brief, cast.committed())
    if errs:
        print("clean: FAIL: " + "; ".join(errs))
        return EXIT_CHECK_FAILED
    wd = work_dir(aid)
    params_path, report_path, poses = wd / "clean-params.json", wd / "clean-report.json", wd / "poses.json"
    params = {k: brief[k] for k in ("asset_id", "parts", "skeleton", "bone_map", "texture_size", "triangle_budget")}
    params.update({k: brief[k] for k in ("face", "build", "grounded", "painted_hair") if k in brief})
    params["shown_at_scale"] = round(cast.scale(brief), 4)  # read by people_photos.gd
    if not args.dry_run:
        wd.mkdir(parents=True, exist_ok=True)
        params_path.write_text(json.dumps(params, indent=2))
        dump_poses(brief, poses)
    report = run_tool([BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-P", SHARED_BODY / "build.py", "--",
                       "--params", params_path, "--poses", poses, "--output", out, "--report", report_path],
                      report_path, args.dry_run, "clean")
    if report is None:
        return EXIT_OK
    report["errors"] += shared_body_stretch_errors(report, brief["animations"]) if report["status"] == "pass" else []
    report["status"] = "fail" if report["errors"] else "pass"
    passed = report["status"] == "pass"
    msg = "; ".join(report["errors"]) or f"built {rel(out)}, {report['triangle_count']} triangles"
    print(f"clean: {'PASS' if passed else 'FAIL'}: {msg}")
    if passed:
        seed_import.seed(out, brief["bone_map"])
    record(m, "clean", "ok" if passed else "failed", inputs, [out] if out.exists() else [], msg, params=params, report=report)
    return EXIT_OK if passed else EXIT_CHECK_FAILED


def dump_poses(brief, poses):
    """What the brief's clips do to every joint, for Blender."""
    cmd = [GODOT, "--headless", "--path", ROOT, "-s", SHARED_BODY / "dump_poses.gd", "--",
           f"res://{brief['skeleton']}", f"res://{brief['library']}", poses]
    print("clean: " + " ".join(str(c) for c in cmd))
    poses.parent.mkdir(parents=True, exist_ok=True)
    poses.unlink(missing_ok=True)
    proc = godot_timeout.run(cmd, "clean (poses)", "GODOT_TIMEOUT_RUN", 600, capture_output=True, text=True)
    if not poses.exists():
        raise PipelineError("dump_poses.gd wrote no poses:\n" + proc.stdout[-1500:] + proc.stderr[-1500:])


def stage_build_gear(brief, m, args):
    """The clean stage of the hero's body or one piece of his gear. The outfits are measured by scripts/gear/gear.py check."""
    aid = brief["asset_id"]
    out, wd = MESHES / f"{aid}.glb", work_dir(aid)
    library = ROOT / brief["library"]
    clips = [ROOT / p for p in re.findall(r'path="res://(data/animations/clips/[^"]+)"', library.read_text())]
    inputs = gear_inputs(brief) + [library, ROOT / brief["bone_map"]] + clips
    if not args.dry_run:
        gear_catalog.PIECES.write_text(json.dumps(gear_catalog.pieces_from(gear_briefs()), indent="\t") + "\n")
    if not args.force and up_to_date(m["stages"].get("clean"), inputs, [out]) and (wd / "parts.blend").exists():
        print("clean: up to date")
        return EXIT_OK
    errs = shared_body_source_errors(brief)
    if errs:
        print("clean: FAIL: " + "; ".join(errs))
        return EXIT_CHECK_FAILED
    params = {k: brief[k] for k in ("asset_id", "slot", "hides", "parts", "skeleton", "bone_map", "texture_size", "triangle_budget")}
    params["face"] = load_brief(gear_catalog.BODY)["face"]
    if not args.dry_run:
        wd.mkdir(parents=True, exist_ok=True)
        (wd / "clean-params.json").write_text(json.dumps(params, indent=2))
        dump_poses(brief, wd / "poses.json")
    report = run_tool([BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-P", ROOT / "scripts" / "gear" / "build_gear.py", "--",
                       "--params", wd / "clean-params.json", "--poses", wd / "poses.json", "--output", out, "--report", wd / "clean-report.json"],
                      wd / "clean-report.json", args.dry_run, "clean")
    if report is None:
        return EXIT_OK
    passed = report["status"] == "pass"
    msg = "; ".join(report["errors"]) or f"built {rel(out)}"
    print(f"clean: {'PASS' if passed else 'FAIL'}: {msg}")
    if passed:
        seed_import.seed(out, brief["bone_map"])
    record(m, "clean", "ok" if passed else "failed", inputs, [out] if out.exists() else [], msg, params=params, report=report)
    return EXIT_OK if passed else EXIT_CHECK_FAILED


def stage_clean(brief, m, args):
    if is_scripted(brief):
        return stage_build_scripted(brief, m, args)
    if is_shared_body(brief):
        return stage_build_shared_body(brief, m, args)
    if is_gear(brief):
        return stage_build_gear(brief, m, args)
    dry_run, force = args.dry_run, args.force
    aid = brief["asset_id"]
    model = clean_input(brief)
    if model is None:
        print("clean: no " + ("rigged mesh yet; run the rig stage first" if needs_rig(brief) and resolve_model(brief)[0]
                              else "base mesh yet; run the model stage first"))
        return EXIT_AWAITING
    out = MESHES / f"{aid}.glb"
    if out.resolve() == model.resolve():
        raise PipelineError(f"clean would overwrite its own input {rel(model)}; give the asset a different id")
    errs = source_errors(brief)
    if errs:
        print("clean: FAIL: " + "; ".join(errs))
        return EXIT_CHECK_FAILED
    task_json = model.parent / "task.json"
    # The approved concept is the color reference (art bible: the concept governs correction)
    reference, _ = approved_concept(brief, m)
    overlays = [ROOT / ov for ov in brief.get("texture_overlays") or []]
    atlas = ensure_atlas(brief, dry_run) if brief.get("atlas") else None
    # An OBJ's materials live in its .mtl beside it (the texture is the atlas, hashed via the sidecar)
    mtl = model.with_suffix(".mtl") if model.suffix.lower() == ".obj" and model.with_suffix(".mtl").exists() else None
    inputs = ([brief["_path"], model, BLENDER_SCRIPT] + ([task_json] if task_json.exists() else []) + ([reference] if reference else [])
              + overlays + [ov.with_suffix(".json") for ov in overlays] + ([mtl] if mtl else [])
              + ([atlas, atlas_sidecar(atlas)] if atlas else []))
    if not force and up_to_date(m["stages"].get("clean"), inputs, [out]):
        print("clean: up to date")
        return EXIT_OK
    wd = work_dir(aid)
    params_path, report_path = wd / "clean-params.json", wd / "clean-report.json"
    params = {**stage_params(brief), "source_forward": source_forward(task_json),
              "palette_targets": palette_targets(brief), "reference_image": str(reference) if reference else None,
              "texture_overlays": [str(ov) for ov in overlays]}
    if atlas:
        params["shared_atlas"] = {"image": str(atlas), "sidecar": str(atlas_sidecar(atlas))}
    if not dry_run:
        wd.mkdir(parents=True, exist_ok=True)
        params_path.write_text(json.dumps(params, indent=2))
    cmd = [BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-P", BLENDER_SCRIPT, "--",
           "--input", model, "--output", out, "--params", params_path, "--report", report_path]
    report = run_tool(cmd, report_path, dry_run, "clean")
    if report is None:
        return EXIT_OK
    passed = report.get("status") == "pass"
    msg = "; ".join(report.get("errors", [])) or f"exported {rel(out)}"
    print(f"clean: {'PASS' if passed else 'FAIL'}: {msg}")
    for w in report.get("warnings", []):
        print(f"clean: warning: {w}")
    for label, t in (report.get("mesh_health") or {}).get("totals", {}).items():
        print(f"clean: health ({label}): {t['vertices']} verts, {t['faces']} faces "
              f"(tri {t['triangles']} / quad {t['quads']} / ngon {t['ngons']}, quad ratio {t['quad_ratio']}), "
              f"non-manifold {t['non_manifold_edges']}, boundary {t['boundary_edges']} in {t['boundary_loops']} loops, "
              f"loose verts {t['loose_vertices']}, degenerate faces {t['degenerate_faces']}"
              + (f", parts {t['part_count']} " + str([p['triangles'] for p in t['parts']]) + " tris" if 'parts' in t else ""))
    record(m, "clean", "ok" if passed else "failed", inputs, [out] if passed else [], msg,
           params=params, report=report)
    return EXIT_OK if passed else EXIT_CHECK_FAILED


def stage_validate(brief, m, args):
    dry_run, force = args.dry_run, args.force
    aid = brief["asset_id"]
    glb = MESHES / f"{aid}.glb"
    if not glb.exists():
        if dry_run:
            print(f"validate: would validate {rel(glb)} once the clean stage has exported it")
            return EXIT_OK
        print(f"validate: {rel(glb)} doesn't exist; run the clean stage first")
        return EXIT_AWAITING
    inputs = ([brief["_path"], glb, GODOT_SCRIPT, VIEWS_SCRIPT] + ([ROOT / brief["socket_map"]] if brief.get("socket_map") else [])
              + ([ROOT / brief["bone_map"]] if brief.get("bone_map") else []) + ([SOURCES] if is_sourced(brief) else []))
    views_dir = MANIFESTS / aid
    view_pngs = [views_dir / f"{n}.png" for n in VIEW_NAMES]
    if not force and up_to_date(m["stages"].get("validate"), inputs, view_pngs):
        print("validate: up to date")
        return EXIT_OK
    wd = work_dir(aid)
    params_path, report_path = wd / "validate-params.json", wd / "validate-report.json"
    params = stage_params(brief)
    params["blender_triangle_count"] = (m["stages"].get("clean", {}).get("report") or {}).get("triangle_count")
    if not dry_run:
        wd.mkdir(parents=True, exist_ok=True)
        params_path.write_text(json.dumps(params, indent=2))
    cmd = [GODOT, "--headless", "--path", ROOT, "-s", GODOT_SCRIPT, "--",
           "--glb", glb, "--params", params_path, "--report", report_path]
    report = run_tool(cmd, report_path, dry_run, "validate")
    views_cmd = [BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-P", VIEWS_SCRIPT, "--",
                 "--input", glb, "--outdir", views_dir, "--report", wd / "views-report.json"]
    views = run_tool(views_cmd, wd / "views-report.json", dry_run, "validate (views)")
    if report is None:
        return EXIT_OK
    report["views"] = views
    # Sourced assets: provenance and licence are part of validity (CC0 only; a missing entry fails too)
    src_errs = (scripted_errors(brief, m) if is_scripted(brief) else
                shared_body_errors(brief, m) if is_shared_body(brief) else
                gear_errors(brief, m) if is_gear(brief) else source_errors(brief))
    if src_errs:
        report["errors"] = report.get("errors", []) + src_errs
        report["status"] = "fail"
    report["gross_flags"] = gross_flags(views, m)
    for flag in report["gross_flags"]:
        report["warnings"].append(f"gross check: {flag}")
    passed = report.get("status") == "pass"
    msg = "; ".join(report.get("errors", [])) or "all checks passed"
    print(f"validate: {'PASS' if passed else 'FAIL'}: {msg}")
    print(f"validate: views in {rel(views_dir)}/ " + ", ".join(
        f"{k} {v['coverage']:.1%}" for k, v in (views.get("views") or {}).items()) +
        f"; welded pieces: {views.get('pieces_welded')}")
    for w in report.get("warnings", []):
        print(f"validate: warning: {w}")
    if passed:
        # Godot extracts the GLB's texture on import; give it the import settings the editor's 3D
        # detection would, so opening the editor doesn't rewrite the .import (texture_imports.py)
        for png in texture_imports.settle_glb(glb, GODOT, ROOT):
            print(f"validate: {rel(png)}.import: VRAM compressed with mipmaps, as the editor detects it")
    record(m, "validate", "ok" if passed else "failed", inputs, [p for p in view_pngs if p.exists()], msg,
           params=params, report=report)
    return EXIT_OK if passed else EXIT_CHECK_FAILED


def gross_flags(views, m):
    """Baseline flags only (recorded as warnings, never failures): missing geometry and holes.
    Fused parts have no reliable automatic test; the renders and the welded piece count are for review."""
    flags = []
    if views.get("status") != "ok":
        flags.append("review renders failed: " + "; ".join(views.get("errors", [])))
        return flags
    if not views.get("triangles"):
        flags.append("missing geometry: no triangles")
    for name, v in (views.get("views") or {}).items():
        if v["coverage"] < 0.005:
            flags.append(f"missing geometry: the {name} view is almost empty ({v['coverage']:.2%} of the frame)")
    welded = (((m["stages"].get("clean") or {}).get("report") or {}).get("mesh_health") or {}).get("totals", {}).get("welded", {})
    if welded.get("boundary_loops"):
        flags.append(f"holes: {welded['boundary_loops']} open boundary loops after welding")
    return flags


# Which judge packet follows each stage (scripts/judge.py; the asset-pipeline skill -> Judge).
# Concepts are judged while they wait for approval, the rest once the stage has passed.
JUDGE_AFTER = {("concept", EXIT_AWAITING_APPROVAL): "concept", ("multiview", EXIT_OK): "multiview",
               ("model", EXIT_OK): "model", ("validate", EXIT_OK): "mesh"}


def judge_hint(brief, stage, code, args):
    judge_stage = JUDGE_AFTER.get((stage, code))
    if is_scripted(brief) or is_gear(brief):  # no concept to judge against: photos are looked at instead (scripted_props/shots.gd, gear.py photos)
        return
    shipped_base = brief.get("source_glb") or is_sourced(brief) or is_shared_body(brief)  # nothing generated to judge before the mesh
    if judge_stage and not args.dry_run and not (judge_stage in ("multiview", "model") and shipped_base and (is_shared_body(brief) or model_on_disk(brief))):
        print(f"judge: python3 scripts/judge.py packet {brief['asset_id']} --stage {judge_stage}")


STAGE_FUNCS = {"concept": stage_concept, "multiview": stage_multiview, "model": stage_model, "rig": stage_rig,
               "clean": stage_clean, "validate": stage_validate}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("asset_id")
    ap.add_argument("--stage", choices=STAGES + ["all"])
    ap.add_argument("--dry-run", action="store_true", help="print what would run; write nothing")
    ap.add_argument("--force", action="store_true", help="re-run even if inputs and outputs are unchanged")
    ap.add_argument("--concept-model", choices=sorted(CONCEPT_MODELS), default=DEFAULT_CONCEPT_MODEL,
                    help=f"text-to-image model for concepts (default {DEFAULT_CONCEPT_MODEL}; seedream_v5 for cheap variants)")
    ap.add_argument("--variants", type=int, metavar="K", help="print K new concept commands (1-4), even if concepts exist")
    ap.add_argument("--refine", type=int, metavar="N", help="print an image-to-image refine of concept-N (needs --edit)")
    ap.add_argument("--edit", metavar="TEXT", help="the refine instruction, e.g. from the user's review")
    ap.add_argument("--rig-model", choices=RIG_MODELS,
                    help=f"rig stage only: rig model to print (default {RIG_MODEL}, humanoids; v2.5 for creatures)")
    ap.add_argument("--approve-concept", type=int, metavar="N",
                    help="record the user's approval of concept-N; only after they approve it in chat")
    args = ap.parse_args()
    if (args.stage is None) == (args.approve_concept is None):
        ap.error("give exactly one of --stage or --approve-concept")
    if args.variants is not None and not 1 <= args.variants <= 4:
        ap.error("--variants must be 1-4")
    if (args.refine is None) != (args.edit is None):
        ap.error("--refine and --edit go together")
    if (args.refine is not None or args.variants is not None) and args.stage != "concept":
        ap.error("--refine and --variants apply to --stage concept only")
    try:
        brief = load_brief(args.asset_id)
        m = load_manifest(args.asset_id)
        m["brief"] = file_record(brief["_path"])
        if args.approve_concept is not None:
            approve_concept(brief, m, args.approve_concept)
            if not args.dry_run:
                save_manifest(m)
            return EXIT_OK
        for stage in STAGES if args.stage == "all" else [args.stage]:
            code = STAGE_FUNCS[stage](brief, m, args)
            if not args.dry_run:
                save_manifest(m)
            judge_hint(brief, stage, code, args)
            if code != EXIT_OK:
                return code
        return EXIT_OK
    except PipelineError as e:
        print(f"error: {e}", file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
