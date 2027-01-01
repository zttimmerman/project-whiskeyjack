---
name: asset-pipeline
description: Start here for any 3D asset in this project (props, level pieces, characters, clothes, animation). Picks the route first - committed Blender scripts for props and level pieces, the shared body for human characters, Tripo only as the fallback - then runs scripts/pipeline.py for briefs, builds, Godot validation and manifests. Use when creating, changing, cleaning or validating any mesh in assets/meshes/.
---

# Asset pipeline (orchestrator)

**Execution:** fully scripted and headless (`pipeline.py`, headless Blender and Godot, `judge.py`, the motion review). Never the Godot MCP: every stage must reproduce exactly without an open editor. One step may be live, shaping a hero piece in Blender (the **live-blender** skill), and it ends in a script too.

**Building or changing a level or room?** Use the **level-building** skill; come back here for any piece it needs.

**Layering:** this skill orchestrates; the **tripo** skill (`.claude/skills/tripo/`) is the vendor adapter. Any paid `tripo` call, including concept images and models, follows the tripo skill: its confirmation flow, credit cap, balance checks and URL-expiry rules. None of those are repeated here. `pipeline.py` never runs a paid `tripo` command; it prints the command, and the agent runs it through the tripo skill.

**Budgets:** `docs/art-bible.md` is the only source of budget numbers (`face_limit`, triangle budget, texture size, target size, pivot, palette). Each asset carries them in its brief YAML. To change a number, change the art bible first, then copy it into the brief. Never write a number into this skill, the tripo skill, or a script.

## Pick the route first

Use the first row that fits. Decided by the user on 2026-12-23, 2026-12-28 and 2026-12-29, after the scripted crypt and the shared-body player beat everything we had generated.

| Making | Route | Worked example |
|---|---|---|
| Anything repeated, sized to the grid or needed in variants: walls, floors, ceilings, doors, furniture, clutter, racks, simple weapons | **Scripted:** a seeded Blender generator (Scripted assets, below). Free | `docs/trials/scripted-crypt-set.md` |
| A human: the player, an NPC, a human enemy | **Shared body:** one body and locked skeleton, artist-made outfits and hair, chosen and dyed in the brief (`source: shared_body`). Free | `docs/trials/shared-base-body.md` |
| Something the hero puts on and takes off | **Gear:** a body region he hides and a piece fitted to shared lines (`source: gear`; Clothes the hero can take off, below). Free | `docs/trials/swappable-gear.md` |
| A one-off sculpted hero piece: an ornate helmet, a statue, a carved altar, the shape of a garment | **Live first** in the user's open Blender (live-blender skill), if it's open and they've been told; otherwise a script. It ships as a committed script either way. Free | `docs/backlog/spike-helmet-two-ways.md` |
| Other rigid armour on a human (plain plate, a bracer) | A script-made or sourced piece | the same item |
| A creature, or anything the rows above can't do | A sourced CC0 mesh first, then **Tripo** (paid, through the tripo skill) | None shipped yet; `gobkit_Boar` is a stand-in |

- **Creatures aren't fully supported yet.** `pipeline.py` only knows `character` (humanoid) and `prop`, and its rig stage always prints `--rig-type biped --spec mixamo`, even with the creature rig model. So do `docs/backlog/sourced-creature-brief.md` first, **and spend nothing on a Tripo creature before it**. A creature keeps its own rig and clips, judged against its limb map (Limb maps, below), not the humanoid library.
- **Between two rows?** Plain or repeated goes to a script (a chest, a sarcophagus with a flat lid); a carved figure, or a surface that is sculpture, is a hero piece (a sarcophagus with an effigy).
- **Before making a person or place,** check whether it's already being made: `python3 scripts/tools/backlog.py status`, `gh pr list` and `git worktree list`. An item can still say `ready` while its branch is being worked on.
- **Anything worn and rigid** is bound 100% to one bone. Photograph it with `scripts/review/worn_photos.tscn`, and check it against the collar in every clip: both trial helmets cut into the player's. **No worn piece ships yet:** there's no brief type, no budget in the art bible and no home for the script, so settle those first, with `docs/backlog/helmets-to-ship.md`. Start from the trial's scripts on branch `spike/helmet-b`, in `scripts/tools/trials/helmet_b/`: `build_helmet.py`, and `dump_head_poses.gd` with `check_clearance.py` for the collar. `worn_photos.tscn` only photographs the player, so another wearer needs a change there.
- **Soft clothes on a character** come from the artist-made outfits. **A new garment design starts live** in Blender (the user, 2026-12-29), and ships as a script. A variation of one that exists is a script from the start. Simulate cloth only where it hangs free; lay anything over the shoulders geometrically. The steps: Clothes made by script (below). Results: `docs/backlog/spike-garment-two-ways.md`; the kit for variations is `clothing-kit` (robe, apron and cloak so far).
- **Tripo is the fallback, not the default.** The concept, multiview, model and rig stages below apply only to that route.
- **When to give up on a free route:** after at most three fix rounds that still don't pass, try a sourced CC0 mesh. If none fits, use Tripo with the reason recorded in the brief: `tripo_reason: "<what was tried, or why each free route can't>"`, one line.
- **The code enforces it.** `pipeline.py` exits 1 instead of printing any paid `tripo` command while the brief has no `tripo_reason`. Write a true reason, never a filler to get past the gate. It **doesn't replace the user's credit confirmation**: every paid run still needs their yes. Shipped assets don't need the key until they're regenerated; don't add it to their briefs before then, because a brief edit makes the manifest stale.
- **Why scripts work now:** the agent looks at photos of its own work in the game's lighting and fixes it, up to three rounds, and every piece shares one set of proportions, one atlas and one palette. Never skip the looking.
- **Script or live?** The committed script is the deliverable on both routes and must rebuild byte for byte. Live only changes how the first shape is found. The evidence is one narrow blind pick (live-blender skill), so record minutes and rounds each time.
- **Keep emblems symmetrical** unless the lopsidedness is obvious from play distance: a notched badge read as a mistake.
- **Show the user photos before merging** a new character or level, on a photo page (The human check, below), then a build to play.

## Command

```
python3 scripts/pipeline.py <asset-id> --stage <concept|multiview|model|rig|clean|validate|all> [--dry-run] [--force]
        [--concept-model banana_pro|seedream_v5] [--variants K] [--refine N --edit TEXT]
python3 scripts/pipeline.py <asset-id> --approve-concept N
```

- `--dry-run` prints what each stage would do and writes nothing.
- `--force` re-runs a stage even if its inputs are unchanged.
- `--concept-model` picks the text-to-image model: `banana_pro` (default) or `seedream_v5` for cheap multi-variant exploration.
- `--variants K` (1–4, concept stage only) prints K new concept commands, even when concepts already exist or one is approved.
- `--refine N --edit TEXT` (concept stage only) prints an image-to-image edit of `concept-N` into the next `concept-<n>`. Write TEXT from the user's review.
- `--approve-concept N` records the user's approval of `concept-N` in the manifest. **Run it only after the user approves that image in chat.** Never approve on their behalf.

| Exit code | Meaning | What to do |
|---|---|---|
| 0 | ok or up to date | nothing |
| 1 | error (bad brief, missing tool, no `tripo_reason`) | fix the cause; for `tripo_reason`, go back to the route table first |
| 2 | a stage check failed | read the stage's `message`/`report` in the manifest |
| 3 | waiting on a Tripo run | run the printed command through the tripo skill, then re-run the stage |
| 4 | waiting on the user's concept approval | show the user the listed candidates (Read each image), and stop until they approve one, ask for a refine, or ask for more variants |

## Files

| Path | What | In git? |
|---|---|---|
| `assets/briefs/<asset-id>.yaml` | brief (optional `rigid_parts: true` for characters built from separate rigid parts, or `smooth_shading: true` for continuous-skin characters): `asset_id`, `type` (character\|prop), `brief`, `prompt`, `face_limit`, `tripo_model` (a pinned wire version, passed as `--model`), `triangle_budget` (`face_limit` + 10%), `tip_end` (props only: top, bottom or symmetric), `texture_size`, `target_size_m`, `pivot` (base\|center), `palette` (names from the art bible), plus optional `source_glb`, `socket_map`, `animations`, `exclude_objects` | yes |
| `assets/manifests/<asset-id>.json` | one entry per stage: status, timestamp, inputs and outputs with SHA-256 hashes, prompt, parameters, actual cost in credits, tool versions (Python, Blender, Godot, tripo), and the stage report. Also `concept_approval`: the approved attempt, the image's path and SHA-256, and the time | yes |
| `assets/meshes/<asset-id>.glb` | the cleaned output of stage 3 | yes |
| `assets/manifests/<asset-id>/` and `judge_replays/` | review renders, judge packets (`packet.json`, `verdict.json`) and their image copies, animation sheets | JSON yes, **images no** (local only; every image's SHA-256 is in the committed JSON) |
| `.tripo-out/<asset-id>/` | Tripo downloads, spend records, and `work/` (stage parameters, reports, logs) | no |
| `assets/sources.json` | sourced assets only: one entry per asset (pack, URL, author, licence, pack version, source file and its SHA-256) plus one per pack (archive and licence-file hashes, import settings) | yes |
| `assets/atlases/<pack>/` | a kit's shared atlas, downscaled and palette-corrected once, with a JSON sidecar | yes |
| `.downloads/<pack>/` | the original zip and its extracted files | no |

The brief YAML uses a strict subset: top-level keys, scalars, `[inline lists]`, `- item` lists, and `|` blocks. No PyYAML is needed.

## Stages

The Tripo chain is **text-to-image → (optional refine) → image-to-multiview → multiview-to-3D**. Text-to-3D is never printed. Prompts are composed from `docs/art-bible.md` → Prompt blocks: concept images get FORM + LIGHTING + the brief's `prompt`, and a refine gets FORM + LIGHTING + the edit text. **Multiview-to-3D takes no prompt** (the API has no `prompt` parameter on that endpoint), so FORM reaches the 3D stage only through the concept image. Image-to-multiview takes no prompt or model either.

**Hard stop:** no 3D spend (multiview or model) happens until the user has approved a concept. Iteration belongs at the image stage. The concept, multiview and model stages report "not needed" once a base mesh is on disk (`source_glb` or a usable `attempt-<n>`), so shipped assets aren't affected.

1. **concept**. Characters get `template=t_pose` and a portrait frame (`aspect_ratio=3:4` on banana models, `size=1536x2048` on seedream, which ignores `aspect_ratio`); props get neither.
   - No usable concept yet: it prints `tripo generate text-to-image …` and exits 3.
   - Usable concepts but none approved: it lists them and exits 4. The pipeline stops here until the user decides.
   - An approved concept: `ok`. The approval stays valid only while the image's SHA-256 matches and its spend record isn't `rejected`, `lost` or `failed`. A changed or rejected image blocks the later stages again.
   - Concepts are `.tripo-out/<id>/concept-<n>/`, one image each (the CLI's `preview.png` copy is ignored). A hand-made concept dropped into a `concept-<n>/` folder works too, and needs no spend record.
2a. **multiview**. Needs the approved concept (otherwise it exits 4). It prints `tripo generate image-to-multiview <approved image>` into `multiview-<n>` and exits 3. It ingests the newest usable sheet **whose spend record's `command` names the approved image**, so a sheet made from an older concept is never used. It fails (exit 2) if the sheet has no front view or fewer than 2 views. Show the user the sheet (the four `*_view` images) before asking to spend on the model.
2b. **model**. Uses the brief's `source_glb` for existing assets. Otherwise it ingests the newest usable Tripo download (`attempt-<n>`, skipping attempts whose spend record is `rejected`, `lost` or `failed`) and copies every attempt's spend record into the manifest. If nothing is on disk, it prints `tripo make <front> <left> <back> <right> --model <tripo_model> --param pbr=false --param texture=true --param face_limit=<brief>` from the current sheet and exits 3. `make` is used rather than `generate multiview-to-model` because only `make` has `--dry-run`.
2c. **rig** (characters only; props and `source_glb` assets skip it). Rigs the **raw** download, because Tripo's rigger expects its own +X orientation and a cleaned, rotated GLB rig-checks as unriggable. It prints `tripo anim rig <raw model.glb> --rig-type biped --spec mixamo --out-format glb --param model=<rig model>` into `rig-<n>` and exits 3. **The rig model follows the body plan:** `v1.0-20240301` (the default) for humanoids; pass `--rig-model v2.5-20260210` for creatures. Mark a rejected rig's spend record `rejected` so the next `rig-<n>` is printed. It ingests the newest usable `rig-<n>` whose spend record's `command` names the current raw download. Before the paid run, rig-check the same file (`tripo anim check`, free); it has to return `riggable: true`. After the run, check the bone names and the part-to-bone weights. v2.5 on a humanoid returned a generic limb rig with a defective left arm; v1.0 returned `mixamorig:` names.
3. **clean**. For characters it reads the rigged GLB from 2c; for props, the model download. Runs `blender -b --factory-startup -P scripts/blender_cleanup.py`:
   - removes Blender's importer-made bone display shapes, and anything listed in `exclude_objects`;
   - fails if a rigged asset has a mesh that isn't attached to the armature;
   - characters: detects facing and snaps it to −Y. A rig uses its foot bones (heel to toe). Without a rig, it reads the source's export axis from the Tripo `task.json` beside the download (`export_orientation`, or the API default `+x` when that's unset) and cross-checks it against the geometry: the arm span gives the lateral axis, the feet give forward. If the metadata and the geometry disagree it **fails**; with neither, it warns and assumes −Y. **Tripo's rigger expects Tripo's own +X orientation**, so rig the raw download before cleaning; a cleaned, rotated GLB rig-checks as unriggable;
   - props: aligns the **principal axis** (largest spread) to +Z and the second axis to +X, then re-measures and **fails if the residual tilt exceeds 2°**; warns when a prop has no clear long axis. It then finds the **tip** (the thinner end, comparing each end's cross-section over 12% of the length), flips the prop 180° if the tip isn't at the brief's `tip_end`, re-measures, and **fails** if it still doesn't match. When the ends are too similar (thin/thick above 0.8) it only warns; `symmetric` skips the check;
   - scales to `target_size_m` (height for characters, length for props) and puts the base or center at the origin;
   - rebuilds every material as albedo-only (a Principled BSDF with base color, plus cutout alpha through Round so glTF writes MASK), with roughness 1, metallic 0 and specular 0. It drops normal, roughness, metallic, specular, emission and occlusion maps, and turns unlit/emission setups into albedo;
   - **smooth shading** (briefs with `smooth_shading: true`: continuous-skin characters only, never with `rigid_parts`): keeps the generator's own smooth normals, with no weld and no re-split, so weights and the triangle count don't change. The art bible's character texture size (1024 px) goes with it; under 512 px the face smears either way;
   - **flat shading** (everything else: props, kit pieces, rigid-part characters): clears the imported custom normals, then flat-shades every edge sharper than 30° (`SMOOTH_ANGLE_DEG`). Unrigged meshes are welded first so UV-seam splits don't read as hard edges; rigged meshes are welded only where coincident vertices carry identical skin weights. Both keep UVs and the triangle count;
   - bakes the albedo with Cycles when it comes from a node chain rather than an image (one material only);
   - downscales the texture to `texture_size`, and fails if there's more than one texture;
   - **rigid rebind** (briefs with `rigid_parts: true` only, and never for continuous-skin characters): binds each disconnected part at weight 1.0 to the weighted bone nearest its center, and reports each part's bone and its share before the rebind in `rigid_rebind`;
   - **skirt reweight** (briefs with `skirt_reweight: true` only): grades the skirt region from Hips at the waist to the thighs at the hem, with no shin weight, blending over `SKIRT_BLEND_WIDTH` just inside the trouser radius so the skirt/trouser boundary has no seam, and reports `skirt_reweight`. Bones are measured as joint spans (head to child joint), never head to tail;
   - **color correction:** moves the albedo toward the **approved concept** (the palette hex values are the fallback for assets with no concept). It takes 8 main colors from the concept, clusters the texture starting from them, restores hue and saturation fully, and lifts lightness (never lowers it) to the matched concept tone. Colors further than 30 ΔE from every cluster don't move. **Sourced assets** (`source: download`) are measured over their UV footprint and may be darkened as well as lifted (see Sourced assets). Reported in `color_correction` (or `palette_correction` for the fallback) with each cluster's color before and after;
   - **texture overlays** (brief `texture_overlays: [assets/overlays/<name>.png]`): composites checked-in overlay PNGs over the albedo after color correction. Make them with `blender -b --factory-startup -P scripts/make_texture_overlay.py -- --glb <cleaned glb> --uv-source <the clean stage's input glb> --out assets/overlays/<name>.png --size <texture_size> --stroke-z <m> --half-width <m>`. The clean stage fails if the overlay's sidecar hash doesn't match its input, so regenerate overlays after any model or rig regeneration;
   - records **mesh health** as a baseline and never fails on it: triangle/quad/n-gon counts and ratios, non-manifold edges, boundary edges and loops (holes), wire edges, loose vertices, degenerate faces, zero-length edges, and the **part count** (welded connected pieces, each with its triangles, vertices, size and open boundary loops). The part count is a rigging risk to watch on characters before auto-rigging. Everything is counted twice: as imported, and welded at 0.01 mm. The glTF importer doesn't merge vertices, so every UV seam shows up as an "as imported" boundary; the welded numbers are the real topology;
   - records the true dimensions (`true_dims_m`, `true_length_m`) after alignment;
   - checks the **triangle** count (n-gons count n−2), and **fails loudly when over budget. It never decimates, and a rigged mesh is never touched.** The fix is to regenerate at the brief's `face_limit`;
   - exports the GLB, then reads it back and fails if a texture was dropped.
4. **validate**. Runs `godot --headless -s scripts/godot_validate.gd` and imports the GLB with `GLTFDocument` at runtime (no `.import` files). It reports:
   - the bone names and a proposed mapping onto `SkeletonProfileHumanoid` (a name heuristic; confirm it in the editor's BoneMap), including missing required bones, which fail a character;
   - whether every socket in `socket_map` resolves to a bone;
   - the triangle count against the budget, and whether it matches stage 3's Blender count (GPU vertices are recorded as a metric only);
   - textures (size, count, extra maps; no albedo *and* no vertex colors fails);
   - each material's imported roughness, metallic and specular. It warns when specular is above 0; Godot 4.6 ignores glTF specular, so this currently always warns;
   - material transparency;
   - animations against the brief (missing ones only warn, since they'll come from the shared library).

   Once validate passes, it runs a headless editor import (Godot extracts the GLB's texture to `assets/meshes/<id>_<image>.png`) and gives that texture's `.import` what the editor's 3D detection would (VRAM compressed, mipmaps, detection off; `scripts/tools/texture_imports.py`), so opening the editor doesn't rewrite it. Commit the GLB's and the texture's `.import` files with the GLB. CI's `texture_imports.py --check` fails a committed 3D texture still awaiting detection.

## Judge (after every stage)

Scripted assets have no judge step: `pipeline.py` prints no `judge:` line for them, and the numeric checks and your own look at the photos take its place.

A fresh-context subagent rules on each stage's output from an evidence packet: `pass`, `revise` (with a concrete edit), or `escalate` (to the user). **Checkable questions only:** does it match the concept (or, with no concept, the brief's prompt), are the colors within tolerance, is anything missing or malformed, is it in budget, does the motion drift, slide, stretch or break. Style and taste always escalate.

```
python3 scripts/judge.py packet <asset-id> --stage concept|multiview|model|mesh|motion [--subject N] [--clip NAME --motion-dir DIR]
python3 scripts/judge.py record <packet-dir> <verdict.json>      # exit 0 pass, 5 revise, 6 escalate
python3 scripts/judge.py resolve <asset-id> --stage KEY --decision TEXT
python3 scripts/judge.py log <asset-id>
```

1. `pipeline.py` prints a `judge:` line after each stage that has something to judge: concepts while they wait for approval, then multiview, model (the raw download, **before** rig spend) and mesh (after validate).
2. `packet` copies every image the judge will see into `assets/manifests/<asset-id>/judge/<stage>-<n>/` (so the log keeps the exact render behind each verdict; the images stay local and gitignored, and the committed `packet.json` and log hold their SHA-256), adds metrics and numeric assertions (tolerances from the art bible's **Judge tolerances**, the only source), the stage's questions, and the brief's recorded design decisions. The model stage cleans the raw download into the packet's scratch `work/` and adds Tripo's uncorrected preview, because color correction can repaint a wrong color (blade attempt 1's olive blade came out bone).
3. Spawn the **`asset-judge`** subagent (`.claude/agents/asset-judge.md`, Read-only) with the packet path. Agent definitions load at session start, so in a session that began before the file existed, spawn a general-purpose agent told to Read that file, follow it, and use only Read. Save its reply to `verdict.json`.
4. `record` validates the reply, appends it to the manifest's `judgments` (with the images' hashes, and any the judge didn't report reading), and prints the next action:
   - **pass:** go on. A `pass` with failing assertions is recorded as `escalate`.
   - **revise:** one auto-refine per stage (`AUTO_REFINES_PER_STAGE`). `refine_concept` prints the `--refine N --edit` command and `reroll` a re-run: **both are paid, so they go through the tripo skill's confirmation like any other spend.** `library_change` (motion) is free: apply it, rebuild the library, re-run the motion review and judge again. A second `revise` for the same stage is recorded as `escalate`, regardless of what the judge said.
   - **escalate:** show the user the reason and findings. After they decide, `resolve` records the decision and resets the stage's refine budget.
   - **Old evidence is refused:** `packet` stops when the motion review's model, library or clips (or the mesh's clean and validate reports) don't match the files on disk, and prints the re-run command. `judge.py log` marks a verdict STALE once its files change.
5. **Replays** (`--replay NAME`, plus `--input`, `--concept`, `--no-design-notes`) judge historical inputs into `assets/manifests/judge_replays/NAME/` without touching the asset's manifest or mesh. Use `--no-design-notes` for an input judged before a recorded decision existed; otherwise the judge reads the decision.

**Motion review** (the motion stage's evidence), a windowed Godot run:

```
scripts/tools/quiet_godot.sh /Applications/Godot.app/Contents/MacOS/Godot --path . res://scripts/review/motion_review.tscn -- --model res://assets/meshes/<id>.glb --library res://data/animations/<lib>.tres \
    [--clips a,b] [--ground-speed run=<m/s>] [--raw UAL1:Death01=death_raw] --out .tripo-out/<id>/motion[/<variant>]
```

For each clip it writes a timestamped 14-frame strip (side and three-quarter, origin marked), an onion skin (every frame overlaid blue to red over a 0.25 m grid, with the Hips path), plots (Hips offset, heights, ground-relative foot vs root speed with contacts shaded, per-frame bind deviation and stretch), a close-up of the worst skin-stretch frame, and `<clip>_metrics.json`. Pass each locomotion clip's gameplay speed (the table below) as `--ground-speed`, or the foot-slide numbers mean nothing. `--raw` reviews a pack clip before the build options (how the pre-fix death fling is replayed). Judge one packet per clip (`--stage motion --clip <name>`).

**Sizes and gait.** The motion limits are per body height (art bible → Judge tolerances, adopted 2026-10-02): the review measures the rig's bind-pose height (`body_height_m`) and reports root travel, foot slide and bind deviation in metres and per body height (`root_travel_max_bh`, `foot_slide_p90_bhps`, `bind_deviation_max_bh`); the judge asserts the relative ones, and the contact thresholds scale with the body too. Every humanoid is 1.8 m, the reference the metre limits were set on, so humanoid results are unchanged. Every clip also reports each foot's `gait`: its lift above its contact level and its swing relative to the root, in metres and body heights (also in the plots' header). In a **locomotion** clip (a name with a walk, run, jog, trot, gallop or sprint word, or `--locomotion <clip>=true|false`) the judge asserts that every foot lifts and swings (`motion_gait_lift_bh`, `motion_gait_swing_bh`): a frozen foot reads as planted with no slide, so slide alone passed Tripo's boar walk with its front legs locked. A locomotion name also makes the clip `in_place` by default (`--kind` overrides).

**Limb maps (any body plan).** Which bones are feet, hands and the root comes from a per-rig `LimbMap` (`scripts/review/LimbMap.gd`), passed with `--limbs res://data/rigs/<rig>_limbs.tres`; without it the review uses the humanoid map (`data/rigs/humanoid_limbs.tres`, the same as the defaults), so humanoid results don't change. A map lists each foot's contact candidates (the lowest wins), the hands or striking parts the game-path pass watches, the root bone, and `tips`: bone-space points for leaf bones with no child joint (a stub leg's sole). `--own-clips all|a,b` reviews the clips a sourced rig ships with (not `--embedded`, which Godot takes for itself). Example, the Gobkit boar: `--model res://assets/meshes/gobkit_Boar.glb --own-clips all --limbs res://data/rigs/gobkit_limbs.tres --kind dead=death`.

## The human check: a photo page

The user's preferred way to approve looks (2026-12-29) is a private Claude artifact with the photos side by side, not image files or loose pictures in chat.

**When it's needed:** the first of a new kind of thing, a new character or level, a choice between options, a change to the art style, or a judge's `escalate` about looks. **When it isn't:** another piece of an approved family that passes its checks and the agent's own look. Don't ask for those.

1. **Take the photos** with a committed shot scene, never by hand: the same cameras, light and size for every option. Include the gameplay camera, and the current version or something already approved beside the new one.
   - **Something many people will wear** (a garment, hair, a hood) is shown on a slim, an average and a heavy wearer, not only on the person it was designed for. The apron looked right on the heavy miller, but its skirt puffed out like a bell on slim people, and the user had to ask (2026-12-30).
   - **Photograph the build that will ship,** made by `pipeline.py` with the person's own `library`. A preview posed with somebody else's clips drapes the clothes differently, so the user approves something that never ships.
2. **Look at every photo yourself first** and fix what you can. Write what's still wrong in `known_flaws`, including what the worker's report says is wrong on other bodies.
3. **Build the page:** `python3 scripts/review/photo_page.py spec.json <new-dir>` (the format is in its docstring), into the session's scratchpad folder, because the publishing tool can't read other worktrees. It refuses a missing view, mismatched sizes or missing flaws. Use `"blind": true` when comparing methods.
4. **Create a private artifact** from the folder with `mcp__claude-artifacts__publish_files`. For another round, update the same artifact. Never include the `.key.json`. Without that tool, show the user the images directly.
5. **Ask one question in chat** with the link, your pick (except on a blind page, where a pick would bias them) and what happens next. Record the answer in the backlog item, with the link.

Photos can't show movement, camera or feel. Those still need a build to play (the playtest-branch skill).

## Animation library (Quaternius, CC0)

`assets/animations/quaternius/UAL1_Standard.glb` and `UAL2_Standard.glb` (the Universal Animation Library 1 and 2, **Standard** tier, 43 clips each, non-root-motion) are committed. The extracted packs next to them are gitignored and have `.gdignore`. Both packs share one 65-bone Unreal-mannequin-style skeleton.

**Retargeting.** There are two BoneMaps onto SkeletonProfileHumanoid, one per bone-naming scheme: `data/rigs/quaternius_bone_map.tres` (both packs) and `data/rigs/mixamorig_bone_map.tres` (Tripo rig v1.0 characters). Both are generated by `scripts/tools/make_bone_maps.gd`. Each GLB's `.import` sets `retarget/bone_map` on `Armature/Skeleton3D`, and the characters also set `retarget/rest_fixer/fix_silhouette/enable`: the Barrow-levy is rigged in an A-pose and the library in a T-pose, and without it the levy's arms over-rotated down and behind the back in every clip. **Shared-body characters leave it off:** their skeleton is the packs' own, and the fixer levels the feet, which stood him on his heels. Then Godot renames bones to profile names (`Hips`, `RightHand`, …) under a unique `%GeneralSkeleton`. Socket maps therefore use profile names; validate translates them back through the brief's `bone_map`.

**Libraries.** `scripts/tools/build_animation_library.gd` resamples each clip at 30 fps with its speed and trim baked in, keeps only the characters' 23 bones (fingers dropped, unless a clip's `fingers` option keeps them: the player's hands close on the sword), saves each unique clip once in `data/animations/clips/`, and adds the `MARKERS` table's timing marks (`tell`, `contact`; source seconds, measured from RightHand speed) to every clip built from that source as Animation markers, and writes one AnimationLibrary per character: `player`, `levy_frontfile` and `levy_backfile` in `data/animations/*_library.tres`. Each character scene has an `AnimationPlayer` under its model (`root_node ..`) using its library. Godot's importer strips a `_Loop` suffix from clip names. Contact sheets: `scripts/review/anim_sheet.tscn` (→ `assets/manifests/animation/*_sheet.png`); in-game check: `scripts/review/level1_play_capture.tscn`.

**Locomotion rule:** pick the clip whose native speed (root travel in the `_RM` file) is closest to the gameplay speed, keep playback within 0.75–1.5×, and change the gameplay speed rather than distort the clip. No loop in either pack sits between 1.05 and 5.36 m/s. **Native speeds are the Quaternius mannequin's; retargeting scales travel by the character's size** (the Barrow-levy is about 13% larger, so its jog at 0.75× plants its feet at 4.6 m/s, not 4.0). Set the gameplay speed to what the motion review measures on the character, not to native × playback; `tests/unit/test_locomotion_foot_slide.gd` fails when a character's `run` and its scene's speed drift apart.

| Code plays | Character | Clip (pack) | Baked | Notes |
|---|---|---|---|---|
| `idle` | player | `Idle_Loop` (UAL1) | loop, fingers | upright, the sword low; was `Sword_Idle`, which the user found hunched |
| `idle_guard` | player | `Sword_Idle` (UAL1) | loop, fingers | the crouched guard, only while locked on (`Player.gd` `_standing_clip()`) |
| `run` | player | `Jog_Fwd_Loop` (UAL1) | 0.82×, loop, fingers | the shared body's feet plant at 5.0 m/s, the player's speed |
| `dodge_roll` | player | `Roll` (UAL1) | trim 0.12–1.02 s, 1.8× → 0.5 s, fingers | dodge raised to 0.5 s at 8.4 m/s (the same 4.2 m) |
| `attack_cut_1` | player | `Sword_Regular_A` then `Sword_Regular_A_Rec` (UAL2) | trim 0.07–0.50 s; marker contact 0.25 | first light blow, right to left. Lands 0.18 s after the press |
| `attack_cut_2` | player | `Sword_Regular_B` (UAL2) | trim 0.07–0.50 s; marker contact 0.25 | second light blow, back the other way |
| `attack_cut_3` | player | `Sword_Regular_C` (UAL2) | trim 0.50–1.00 s; marker contact 0.683 | third light blow, down from the shoulder: the second of C's two swings. The first ends turned so far that every blend out of it flips an arm (30 to 60 m/s) |
| `attack_cleave` | player | `Sword_Heavy_Combo` (UAL2) | trim 2.10–3.30 s; markers charge 2.5, contact 2.617 | the heavy: the overhead blow that ends the combo. He's held in the `charge` pose, blade overhead, while the key is down. Tapped, it lands after 0.52 s |
| `attack_light`, `attack_heavy` | none | `Sword_Regular_A`, `Sword_Regular_C` | whole clips | nothing plays them. The hero's body and clothes are built and measured in them, so trimming them would change his meshes |
| `attack_jab` | player | `Punch_Jab` (UAL1) | trim 0–0.80 s, fingers; marker contact 0.17 | empty hand, first light punch, left fist. Trimmed at 0.6 s or less, the roll out of it snaps |
| `attack_cross` | player | `Punch_Cross` (UAL1) | trim 0.07–0.80 s, fingers; marker contact 0.23 | second light punch, right fist |
| `attack_hook` | player | `Melee_Hook` then `Melee_Hook_Rec` (UAL2) | joined (`then`), 0.8×, in place, fingers; markers charge 0.176, contact 0.28 | the unarmed heavy, held in its `charge` pose. The pack ends the hook in its lunge and stands him up in a second clip |
| `walk` | player | `Walk_Loop` (UAL1) | 1.5×, loop, fingers | his legs while he blocks, at 1.2 m/s (`Guard.WALK_SPEED`); backwards, it plays in reverse. Nothing in the packs sits between this and the run |
| `guard_shield` | player | `Idle_Shield_Loop` (UAL2) | loop, fingers | his upper body, blocking with a shield (`GuardPose`) |
| `guard_blade` | player | `Sword_Block` (UAL2) | trim 0.20–0.60 s, fingers; marker guard 0.4 | the same with a blade, held at the mark |
| `guard_fists` | player | `Punch_Jab` (UAL1) | trim 0–0.10 s, fingers; marker guard 0.0 | the same with bare arms: the jab starts from a raised guard |
| `death` | player | `Death01` (UAL1) | in place | Hips/Root horizontal travel held at the first frame (the clip falls about 0.5 m backward) |
| `idle` | Front-file | `Sword_Idle` (UAL1) | loop | reads hunched and forward, the art bible's Front-file posture |
| `run` | Front-file | `Jog_Fwd_Loop` (UAL1) | 0.75×, loop | 4.6 m/s: **chase speed raised from 3.0 to 4.0, then to 4.6** (the levy's size; slid 0.80 m/s at 4.0) |
| `attack` | Front-file | `Sword_Attack` (UAL1) | markers tell 0.32, contact 0.38 | was `Sword_Regular_A` (0.17 s lead-in, a low wind-back); `Sword_Attack` raises the blade overhead, the longest readable lead-in in either Standard pack. The windup (`BaseEnemy.MELEE_WINDUP`, 0.6 s) eases into `tell`, holds it, and lands `contact` as the hitbox opens |
| `idle` | Back-file | `Idle_Loop` (UAL1) | loop | upright, the art bible's Back-file posture |
| `run` | Back-file | `Walk_Loop` (UAL1) | 1.44×, loop | 1.5 m/s: **speed lowered from 2.5 to 1.4, then raised to 1.5** (the levy's size). Not `Walk_Formal_Loop`, which clasps the hands behind the back |
| `attack` | Back-file | `Spell_Simple_Enter` (UAL1) | markers tell 0.47, contact 0.53 (release) | raises the bow arm and aims (was `OverhandThrow`, which swung the bow down and away); the draw (`ArcherEnemy.DRAW_TIME`, 0.9 s) is fitted the same way; a bow clip replaces it by re-measuring its markers, not the draw time. **STAND-IN for a bow draw.** No bow clip in either Standard pack; Quaternius's setup sheet shows `Bow_Aim_*` / `Bow_Notch` in a non-Standard UAL2 tier (not bought yet) |
| `idle` | Keeper Idrenna | `Idle_FoldArms_Loop` (UAL2) | loop, fingers, posture `old_idle` | guarded, and unlike the player's stance; the pack's wide stance and straight back read as an athlete (Postures, below) |
| `walk` | Keeper Idrenna | `Walk_Loop` (UAL1) | loop, fingers, posture `old_walk` | nothing plays it yet; her clothes are measured in it. Its stride is shortened to 80%, so its speed is 0.8 m/s |
| `idle` | villagers, man and woman | `Idle_Loop` (UAL1) | loop, fingers, posture `easy_man` or `easy_woman` | any shared-body character who isn't old or a fighter: feet together, shoulders let go |
| `walk` | villagers | `Walk_Loop` (UAL1) | loop, fingers | nothing plays it yet; clothes are measured in it |
| `stagger` | both levies | `Hit_Chest` (UAL1) | | 0.33 s for the 0.4 s stagger |
| `death` | both levies | `Death01` (UAL1) | in place | the enemy's velocity and navigation stop the frame death starts; it's freed after the clip (2.4 s), fading over the last 0.3 s through material alpha |

**Postures.** A clip's `posture` option names an entry in the build script's `POSTURES`: how one character carries themselves, laid on every frame by `scripts/tools/clip_posture.gd` (spine bends, a level gaze, where the feet are planted, a shorter stride). Use it when the pack's body language is wrong for the character's age or state; every standing idle in both packs shares one wide, straight-backed stance, except `Zombie_Idle` and `Idle_Rail`, which bend from the hips. The keys are explained at the top of that file.
- It's solved on the character's own skeleton (`rig`), so a man needs his own entry with the male one.
- The posture's name is in the clip's file name, so other characters' clips don't change. Delete the clip file it replaces.
- Bend the upper back and neck, then turn `Head` back until she looks ahead. Move the hips up a little when the feet come together, or the knees read as a squat.
- Pin a new one with a test like `tests/unit/test_keeper_posture.gd`, then rebuild a shared-body character's mesh: it's fitted to its clips.

### Fixing a bad clip (the fix ladder)

**Quaternius stays the source.** This ladder fixes how its clips are applied to a character's rig. Step 3 means another Quaternius clip, and step 6 fills a gap the library can't cover; it never replaces the library.

**Step 0: diagnose before fixing.** Run the motion review and judge the clip. Then:
- The whole body is wrong (hip travel, drift, fling, foot slide) or the pose is wrong (arms behind the back, twisted limbs): use this ladder.
- The skin is wrong (stretch, tearing, clipping): it's a rig or weights problem, not animation. Fix it in the clean stage (skirt reweight, rigid rebind), as with the player's hem.
- It only happens in the game (the motion review looks fine): go straight to step 4. The game-path pass (`motion_review.tscn -- ... --game-path-only true`) plays each handover the way the game does (`play()` with the scene's blend settings). A wrong-clip frame is a code bug: fix the play path, not the clip. A handover snap over `motion_handover_snap_mps` is fixed first with a blend time on the AnimationPlayer, then with a clip whose start pose meets the previous clip.
- Every clip wrong the same way points to step 1; a single clip points to steps 2 or 3.

| Step | What changes | Where | Signs it's this step | Past case | Who decides |
|---|---|---|---|---|---|
| 1. Import and retarget | BoneMap, Fix Silhouette, rest-pose handling; the character's own rig if Tripo's rigger got it wrong | the character GLB's `.import`, `data/rigs/` | every clip wrong the same way | levy arms behind the back: Fix Silhouette | free; do it |
| 2. Build options | trim, speed (0.75–1.5×), loop, `in_place`, `then` (play on into the pack's recovery clip) | `build_animation_library.gd`, per clip | one clip's timing, length, drift, or an opening lurch | death fling: `in_place`; dodge roll trimmed to 0.5 s | free; the judge's auto-refine |
| 3. Different Quaternius clip | another clip from UAL1 or UAL2 | the library table above | the clip's pose is wrong for the character, not just its playback | `Walk_Formal_Loop` → `Walk_Loop` | free; the judge's auto-refine; note why in the table |
| 4. Game side | velocity and navigation, gameplay speed matched to the clip, blend times, held-prop alignment, upper-body layering | scripts and scenes | fine in the motion review, wrong in play | knockback carried into death; chase speed raised to the jog's; hard cuts fixed with per-transition blend times | free, but it changes gameplay: show the user before merging |
| 5. Scripted correction | a held-pose clip or a per-bone rotation offset over a time range, generated by the build tool | `build_animation_library.gd`: `POSTURES` for whole-clip offsets (Postures, above); held poses and time ranges aren't built yet | a static pose or small offset no clip provides | Idrenna's stoop, asked for by the user | postures: free, when the user asked for the look. Held poses and time ranges: the first use needs the user's OK |
| 6. Fill a gap | the UAL2 tier with `Bow_*` clips, another CC0 pack, or Tripo presets (fallback) | outside the repo | a motion with real timing that neither pack has | the bow draw (open) | money or credits: always the user's call |
| 7. Accept and record | nothing; a `docs/decisions.md` entry | — | not visible at gameplay distance, or not worth the cost | player knee creases (POC) | the user |

**A short reaction over whatever is playing** (a flinch, a recoil) is laid over the pose, not played as a clip: 0.2 s is too short to blend a full-body clip in and out, and it would cut off the swing or the run. `scripts/combat/FlinchPose.gd` is a `SkeletonModifier3D` that adds how far a library clip has moved each upper-body bone from its own first frame; held props follow it. The clip needed 2.2 times its own motion to read at the gameplay camera.

**A pose held over moving legs** (a guard) is laid over them by `scripts/combat/GuardPose.gd`, a `SkeletonModifier3D`: the legs play a stand or a walk, and the upper body comes from another clip. Undo the hips' turn at the lowest bone the clips move above them (`Chest`: they have no `Spine` track), or he swings 30 degrees between standing and walking. `get_bone_global_pose()` outside a modifier gives the pose before it: measure the result with a `BoneAttachment3D`.

**A shield faces where its strap turns it, not where the clip's arm points.** The Line Shield is strapped 60 degrees round his arm to clear his legs while it hangs, so raised, it faced the floor. `guard_turn` in `make_held_props.gd` says how far it turns back as he blocks. Check a new shield's face against his heading, as `test_blocking.gd` does.

**A colour over a whole character for a moment** (a hit, a status) is each instance's `material_overlay` (`scripts/combat/HitFlash.gd`): it fits every material and changes none. Use one `.gdshader` file for it. A `StandardMaterial3D` made on the spot compiles its shader every time, a 0.1 s freeze, and even a shared shader freezes on its first draw, so `HitFlash.warm_up()` draws it unseen as the level opens. A `--fixed-fps` recording hides such freezes: time them in a normal run.

**Particles** (`scripts/combat/HitBurst.gd`) are `CPUParticles3D` with small meshes and the three `hit_burst_*.tres` materials:
- **They aren't ready until they've been drawn.** `warm_up()` draws each too small to see as the level opens. Loop them there: a level's first frame can last longer than a one-shot piece, and nothing gets drawn.
- **A lit material has one shader in lamplight and another out of it,** and each freezes its first draw. Each lit burst carries its own lamp, too faint to see and on a render layer of its own, so one shader does for every place.
- **Time it cold.** Shaders are cached on disk between runs, so a second run hides a freeze of 0.2 s (it showed 20 ms). For one run, add a throwaway flag such as `disable_fog = true` to the materials. Keep what's measured on screen while the level opens.
- **Pick blood darker than it should look.** Torchlight turned `#a3180f` scarlet; `#2a0403` to `#640805` reads as blood.
- Start them a few hundredths of a second in (`preprocess`), or the hit-stop freezes them in a clump.

**A new attack clip:** measure the hand's path at 30 fps on the hero's rig first (position ahead of him, and speed), put `contact` where the arm is all but straight (for a blade, where its tip reaches furthest within 0.35 m of his centre line), and add its pairs to `HANDOVERS` and `CUTS` in `scripts/review/game_path.gd`. A trim that ends in fast motion can't be blended out of: end it where the hand has slowed, or carry on into the pack's recovery clip with `then`. A hitbox that follows a bone reads the pose drawn last frame, so a fist that covers a metre in one key needs its mark just after it arrives.

**Holding a pose in the middle of a clip** (a charge): play the same clip again with a new speed, `play(clip, 0.0, speed)`; it goes on from where it is. `AnimationPlayer.speed_scale` would also slow the blend. Creep through the last 0.07 s of the draw instead of stopping dead, or he looks frozen. **Turning one attack into another mid-swing:** set the old clip's speed to 0 first. A blend goes on playing the clip it leaves, so the light blow swung on underneath and looked like a miss.

**Blend times:** each character scene's AnimationPlayer sets `playback_default_blend_time` 0.2 s plus `blend_times` pairs (Godot 4 has no wildcards): dodge 0.18 s, attacks 0.15, stagger 0.15, death 0.18, the archer's attack→idle/run 0.25. Keep the blend into `dodge_roll` under about 0.19 s: a blend still running when the roll's Hips pass a half turn swings them back the short way. Enemy windups play the attack at speed 0 (`scripts/combat/AttackWindup.gd`), never `pause()`, which freezes the crossfade. `tests/unit/test_anim_blends.gd` holds every handover to `motion_handover_snap_mps`; after a clip swap, re-run it and the game-path pass.

Rules:
- **One step at a time.** Re-run the motion review and the judge after each, and stop when the numeric checks and the judge pass.
- **Fix at the most general level:** a fault in every clip is fixed once at step 1, not in each clip.
- **Don't trade one defect for another.** A fix that moves the problem elsewhere hasn't worked (`in_place` on `Death01` moved the hip travel into the feet).
- **Loosening a tolerance is not a step.** It's the user's decision, recorded with its reason in the art bible and `docs/decisions.md`.
- **Auto-refines cover steps 2 and 3 only,** within the judge's one-refine budget. Step 4 changes gameplay, and steps 5 to 7 need the user.
- **Never hand-key clips in Blender** (Rigging rules, below).

## Rigging rules

Never build armatures, paint weights or keyframe by hand or through an MCP. The four exceptions are deterministic algorithms or committed scripts, never unreproducible hand-tuning:

1. **Rigid rebinding** (brief `rigid_parts: true`, e.g. the Barrow-levy): characters built from rigid, disconnected parts get each part bound at weight 1.0 to its nearest weighted bone. Never on continuous-skin characters.
2. **Skirt reweighting** (brief `skirt_reweight: true`, e.g. the old Tripo player's tunic): the skirt is the region between knee and waist further than a trouser radius from both thigh bones. It's graded from Hips at the waist to the thighs at the hem, with no shin weight, because auto-riggers bind skirts to the legs and they stretch when walking. No separate skirt bones: the Quaternius clips wouldn't drive them.
3. **Scripted keyframe clips,** for motions the library can't supply (non-humanoid body plans first): a committed script, `scripts/tools/keyframe_clips/<asset>_<clip>.py`, that headless Blender re-runs. The manifest carries the reference's provenance (video hash, prompt, model), and the clip passes the same motion gates as library clips. Weights still come from the rigger or a deterministic clean step.
4. **Weight transfer onto clothing shells** (brief `parts` on a generated character): the clean stage copies weights from one continuous body, or a body proxy, onto each garment shell (nearest-face interpolation or weight inpainting), and hides body faces a garment fully covers. Rigid pieces keep rule 1.

- **Rig model follows the body plan:** Tripo rig `v1.0-20240301` for humanoids, `v2.5-20260210` for creatures (`--rig-model`).
- **Measure a bone as its joint span** (head to its child's head), never head to tail: Blender's glTF importer invents display tails, and they differ between files.
- **Sockets:** every new character needs `hand_r`, `hand_l` and so on mapped in a `SocketMap` at `data/rigs/<rig>_sockets.tres`, assigned to the scene's `socket_map` export. It uses SkeletonProfileHumanoid names, as retargeted bones do, and it's the single place to update when a rig changes. Characters hold props through `held_props` (socket → PackedScene) and `scripts/combat/HeldProps.gd`, aligned in a generated `scenes/props/Held*.tscn` wrapper.
- **Edit geometry before a mesh is skinned,** never after.

**Blender to Godot:** models face −Y in Blender, which exports (`export_yup=True`) as +Z in Godot, backward against its −Z forward. So the model node is turned 180° about Y, and a character's also sits at Y −0.9 to put its feet on the bottom of the 1.8 m capsule: `Transform3D(-1, 0, 0, 0, 1, 0, 0, 0, -1, 0, -0.9, 0)`. Blender (X, Y, Z) is roughly Godot (X, −Z, Y); the exporter converts bones and mesh alike.

## Resuming and idempotency

Every stage records the SHA-256 of its inputs (brief, source GLB, spend records, and the stage's own script) and outputs. A re-run skips a stage whose recorded hashes still match what's on disk, so editing the brief or a script re-runs exactly the affected stages. Nothing depends on a stored Tripo `task_id`: generated URLs expire about 5 minutes after success, so the tripo skill downloads in the same run, and the pipeline only ever reads files.

## Adding an asset

These steps are the Tripo route. Scripted and shared-body assets have their own sections.

1. Write the brief in `docs/art-bible.md`, including the budget, `face_limit`, scale and pivot, and palette.
2. Copy it into `assets/briefs/<asset-id>.yaml`, with its `tripo_reason` (Pick the route first). Pick an ID that isn't an existing file name, because stage 3 refuses to overwrite its own input.
3. Run `python3 scripts/pipeline.py <asset-id> --stage all --dry-run`.
4. Run `--stage concept`, run the printed command through the tripo skill, and show the user the result. Repeat (`--variants`, `--refine`) until they approve one, then record it with `--approve-concept N`. Then `--stage multiview` and `--stage model` the same way: run each printed command through the tripo skill, then re-run the stage.
5. Run `--stage all` until it exits 0. Read the manifest's `clean.report` and `validate.report`.
6. Wire the asset in. Characters need a `SocketMap` (`data/rigs/<rig>_sockets.tres`) and a BoneMap in the GLB's import settings; props go into `held_props`.

**If it's an item he can carry,** give it a picture for the inventory: a line in `MODELS` in `scripts/tools/make_item_icons.gd`, run it (a quiet window; 192 x 192), and set `icon` in the item's `.tres`. A long thin model leans 45 degrees to fill the square. Without a model, leave `icon` empty and the menu shows its slot's symbol. A new gear slot needs a symbol in `scripts/tools/ui_symbols.py`.

### Sourced assets (downloaded CC0 kits)

Kit pieces (KayKit, Quaternius, Kenney) go through the same clean and validate stages as generated assets. There's no spend and no concept.

1. **Download** the pack with `curl` from its official URL (the author's own site or GitHub organisation) into `.downloads/<pack>/`, keep the zip, and extract it beside the zip. Never use the Blender MCP's library tools (`search_assets`, `import_asset`), Sketchfab included: they skip the provenance. If a download needs a browser login, stop and ask the user.
2. **Import** the pieces with the pack helper. The first import of a pack records its provenance and settings in `assets/sources.json`; later runs read them back:
   ```
   python3 scripts/tools/import_pack.py .downloads/<pack>/<extracted> --pack <pack> --pieces wall floor_tile_large box_large:obj ...
       [--glob 'wall_*'] [--describe NAME=TEXT]
       # first import only:
       --title T --homepage URL --url <archive URL> --author A --license CC0-1.0 --version V --archive <zip> --license-file <path in pack>
       --palette "Wet Slate,Rain Stone,..." --budget "Sourced props (kit dressing)" --source-scale 1.0 --prefix <prefix>_ [--atlas-source <path in pack>]
   ```
   For each piece it writes `assets/briefs/<prefix><piece>.yaml` and the piece's `sources.json` entry, runs `pipeline.py <id> --stage all`, and prints the triangle count against the budget. It's idempotent. `--budget` names the art-bible budget line (`**Sourced props (kit dressing):**` under Budgets), or a section whose `**Budget:**` line supplies the triangle budget and texture size, so no number is written anywhere else. `--describe` gives the prompt the judge checks the piece against, so describe what the piece actually is.
3. **Judge** each piece at the mesh stage (`judge.py packet <id> --stage mesh`); the packet's `sourcing` block tells the judge there's no concept.

**The brief** has `source: download` plus `pack`, `source_url`, `author`, `license` and `source_file` (under `.downloads/`), and no Tripo fields (`face_limit`, `tripo_model`). It also has:
- **Orientation:** `orientation: source` (the default for sourced assets) keeps the kit's axes, since a wall or stair lives on the kit's grid. `principal_axis` (with `tip_end`) aligns a downloaded held prop the way generated props are aligned.
- **Pivot:** `pivot: source` keeps the kit's origin, which is its snap point (KayKit stairs start at their front edge). `base` and `center` recentre as usual.
- **Scale:** `source_scale` is the pack's uniform scale into metres, which keeps every piece on one grid. `target_size_m` instead fits the piece to a size.
- **Atlas:** `atlas` and `atlas_source` are for kits that share one texture atlas.
- **Derived:** `derived_from: <sourced asset id>` marks a sourced asset a vendor reworked (the Gobkit boar rigged and animated by Tripo: `gobkit_boar_tripo`). Its `source_file` may then be the vendor output under `.tripo-out/`, and its `sources.json` entry needs a `derived` record: `from`, and `steps` with each one's `tool`, `type`, `task_id` and `credits` (paid steps still go through the tripo skill).

**Stages:**
- concept, multiview and rig report "not needed".
- **model** checks that `source_file` is on disk, that its SHA-256 matches `sources.json`, and that the licence is allowed.
- **clean** imports glTF, OBJ or FBX (a rigged glTF at its own node rest pose, not one Blender guesses from the inverse bind matrices, which pitched Gobkit's animals 90° nose-down). It then keeps or sets orientation, pivot and scale as above, and applies the usual albedo rebuild, flat shading and triangle budget (it fails over budget and never decimates). Colour correction uses the palette fallback, since there's no concept, with two differences from generated assets: the groups are measured only over the texels the piece's UVs sample (its **UV footprint**: every texel whose center is inside a UV triangle, plus the texel under each UV vertex and centroid), and **lightness may be lowered as well as lifted**, since a kit's colors are its author's, not a darkened copy of the design. Generated assets keep lift-only and whole-texture metrics.
- **validate** runs as usual, and also fails when the asset has no `sources.json` entry, when its licence isn't CC0 (`ALLOWED_LICENSES` in `pipeline.py`), or when its provenance disagrees with the brief. CI runs the same check (`ci/validate_assets.py`, `ci/test_sources.py`).

**Shared atlases.** Kits usually put every piece on one texture atlas. The clean stage builds `assets/atlases/<pack>/<atlas>_<texture_size>.png` **once**: `blender_cleanup.py --atlas` downscales the atlas to `texture_size` and runs `palette_correct` on it, measured over the **union of the UV footprints of every piece on the atlas** (every brief naming it), with darkening allowed; the shift is applied to the whole atlas as one function of color. The JSON sidecar records the source hash, the palette, the clean script's hash, the pieces (with their source hashes and footprint sizes) and the correction report, and the atlas is rebuilt whenever one of those changes. **Importing another piece therefore re-corrects the atlas, and every piece's clean stage re-runs** on the next `pipeline.py` run (their input hashes include the atlas); re-run `import_pack.py` with the whole piece list, or `--stage all` per piece, then re-judge. Each piece's clean stage checks, by pixel hash, that its embedded texture is that atlas (it fails otherwise), then swaps in the corrected pixels without re-correcting them, so every piece ships byte-identical texture pixels. Each piece's `palette_correction` is measured over its own footprint (the embedded atlas downscaled the same way, before, against the corrected pixels, after), with the atlas-level correction kept as `atlas_correction`.

**Judging kit pieces.** The palette assertions read the piece's footprint metrics. Holes use the sourced-kit rule `mesh_kit_max_loops_per_part` (art bible → Judge tolerances) instead of `mesh_max_holes`: kit parts are open-backed shells (a wall body plus raised blocks flush on its face), so open loops are counted per welded part, and they're allowed only where none shows in the views, which the judge checks.

**Licences:** CC0 only. Any other licence fails validation, and allowing one is the user's decision, because it brings attribution duties this pipeline doesn't track.

### Scripted assets (hard-surface props and level pieces)

Built by a committed, seeded Blender generator in `scripts/scripted_props/`. No spend and no concept. First set: `docs/trials/scripted-crypt-set.md`.

1. **Generator:** one module per family in `generators/`, with `build(b, variant)`, on the shared `builder.py`. Pictures come from the shared 256 px atlases painted by `atlas.py` (`stone`, `clutter`, `wares` for small carried things, and `arms` for painted shields: a second emblem is a new region there).
2. **Brief:** `source: scripted` plus `generator`, `variant`, `seed`, `atlas`, `size_m`, `size_tolerance_m`, `pivot` (`base`, `edge`, `surface`, or `soffit` for pieces that hang overhead: the underside sits at y 0) and `palette`; budget and texture size as in the other `crypt_*` briefs; optionally `joins_x_m` and `join_family` (pieces of a family must interlock at the 4 m joins), `upright` and `tip_end`. A new look is usually a new seed: copy a brief.
3. **Look first:** `build.py [ids]` writes to `.replay-out/scripted/`, `check.py --dir .replay-out/scripted` checks it, and `shots.tscn` photographs it in the level lighting (command in `shots.gd`, always through `quiet_godot.sh`; add a new piece to a sheet in `SHEETS` first). Look at every sheet, then at the piece in a room from the gameplay camera. At most three fix rounds.
4. **Ship:** `pipeline.py <id> --stage all`. The clean stage builds the mesh, validate adds the numeric checks, and the manifest records the hashes of the brief, generator and helper. Changing `atlas.py` or `builder.py` makes every scripted asset stale, so re-run them all.
5. **Determinism:** `check.py --rebuild` rebuilds every piece and compares it byte for byte. CI has no Blender, so it only runs the checks and the hashes.
6. **Put it in the game:** a level piece gets a wrapper scene in `scenes/world/crypt/` (a StaticBody3D with the mesh and box or cylinder collision that spans it, like `CryptChest.tscn`), and is placed by the level-building skill. A held prop gets a `Held*.tscn` from `make_held_props.gd`; one the hero can equip, see Things he holds (below).

### Shared-body characters (`source: shared_body`)

A character assembled from CC0 body and outfit parts on a locked skeleton. No concept, model or rig stage: `clean` builds it and nothing is paid. A new man or woman needs a brief, not code.

#### The recipe: a new man or woman

1. **Look at the cast first:** `python3 scripts/tools/cast.py` lists everyone, their height and who each is nearest to. Open the briefs of the nearest two or three. Then read who this one is in `docs/world/`.
   Choose in this order, because that's the order a player notices: **height and build, hair and beard, the kind of head, then the face settings.** Take a height, a build and a head nobody of their sex and role has. Colours come last: the same man with other hair is the same man (the user, 2026-12-29).
   An apron shows a trade (`apron`, `f_apron`: floury with a bib for a miller, dark and tied at the waist for a smith or an alewife). There are no baskets or tools to wear yet, so say other trades in the brief, and let build, height and hair carry the person.
2. **Get the packs** (next section). In a fresh worktree, import once: `scripts/tools/godot_timeout.sh GODOT_TIMEOUT_IMPORT 900 import /Applications/Godot.app/Contents/MacOS/Godot --headless --path <worktree> --import`.
3. **Copy a brief** to `assets/briefs/<id>.yaml`: `line_soldier.yaml` for a man, `keeper_idrenna.yaml` for a woman. Keep the budget lines. Set `skeleton`, `library` and `animations` from the table, then `palette`, `height`, `face`, `build` and `parts`.

   | | Man | Woman |
   |---|---|---|
   | `skeleton` | `assets/shared_body/male_skeleton.glb` | `assets/shared_body/female_skeleton.glb` |
   | `library`, young to middle-aged (`[idle, walk]`) | `data/animations/villager_man_library.tres` | `data/animations/villager_woman_library.tres` |
   | `library`, old | add one with a stoop: copy `old_idle` and `old_walk` with `MAN_RIG` (Postures) | `data/animations/keeper_library.tres` |
   | Skin | `head`, and `bare_arms` (with the peasant tunic) or `hands` (ranger sleeves) | `f_head`, `f_hands` |
   | Hair, dyed the same as the brows (Hair, below) | `hair_parted`, `hair_parted_mirrored`, `hair_buzzed`, `hair_long`, `beard`; none for a bald man | `f_hair_long`, `f_hair_up`, `f_hair_buns`, `f_hair_buzzed` |
   | Always | `brows`, `eyes` | `f_brows`, `f_eyes` |
   | Village clothes | `peasant_tunic`, `peasant_cuffs`, `peasant_trousers`, `peasant_boots`; `ranger_hood` | `f_loose_tunic`, `f_sleeves`, `f_loose_trousers`, `f_boots`; `f_hood` |
   | Made by script, listed last, after what they cover (Clothes made by script, below) | `wool_sleeves`, `robe`, `apron` | `f_wool_sleeves` (loose sleeves over the tight ones), `f_robe` (a long robe), `f_apron` |

4. **Give them a height, a head, a face and a build** (settings below). Start from a `head` and move four to six settings by about 0.2 to 0.5. **Believable beats distinct:** at most one setting past 0.7, and only one that suits their age and trade. The first eight pushed several, and the user saw "sims created by a drunk". Then run `cast.py <id>` until it passes: it names the nearest person and what would tell them apart soonest. Two people of one sex also need different features (nose, mouth, eyes, brow), whatever their outline: a wider face with the same nose is a sister. When it fails, reach for height, build, hair, beard and age before the face.
5. **Build:** `python3 scripts/shared_body/record_sources.py <id>`, then `python3 scripts/pipeline.py <id> --stage all` (about a minute). It imports the result into Godot too. It fails on a wrong name or value and says which are allowed, when they read as someone who exists, and when the finished head is outside real people's proportions (`proportions.py`: it names the measurement and the settings to ease). A comment in the brief needs its own line.
6. **Look,** beside the player and Idrenna, before anyone else does. It refuses a mesh that's older than its brief:
   ```
   scripts/tools/quiet_godot.sh /Applications/Godot.app/Contents/MacOS/Godot --path <worktree> --resolution 1280x720 \
       res://scripts/review/people_photos.tscn -- <out dir> line_soldier:player keeper_idrenna:keeper <id>:<library, without _library>
   ```
   Open every sheet it writes; `line_up` shows them side by side at their heights. At most three fix rounds. Ask of each: could they be a relative of anyone else in the row? Are the sleeves cloth, not bare arm? Is any of the pack's own colour or a stray buckle left? Does hair or skin come through cloth? And of each face: would I believe this person exists in this place?
7. **Judge:** run the printed `judge:` command. There's no concept, so the judge compares the mesh with the brief's text. On `escalate`, sort each finding: the brief's text promises something the parts can't do (a basket, a flowing robe), so correct the text; a plain mistake, so fix it within your rounds; a matter of taste or a limit of the packs, so put it on the photo page for the user and `resolve` it with their answer. Never resolve it yourself.
8. **Show and place:** a photo page (The human check), then a scene like `scenes/npcs/NPC.tscn`. Their `height` in the brief is the scale of its `Model` node: `cast.py` prints the number, and `tests/tools/test_cast.py` fails a scene that shows them at another. The collision and talking range stay the NPC's own.

#### Height, face and build

Top-level lines in the brief. `height` is needed; leave out what you don't need of the rest.

```
height: <metres to the crown>
face: {head: <kind>, age: <0 to 1>, <setting>: <-1 to 1>, skin: <tone>, eye_color: <colour>, scar: <where>}
build: <-1 to 1>
```

**`height`:** men 1.62 to 1.98, women 1.48 to 1.84. Most are within 6 cm of 1.78 and 1.66; keep the ends for one or two people in a village. The player is 1.81 and Idrenna 1.68. 10 cm shows at once side by side, and little when they stand apart.

**`head`,** the whole shape of the skull and face, and the strongest setting up close. No two people who share a scene and a sex should have the same one while others are free:

| Kind | Looks like | Suits |
|---|---|---|
| `plain` (the default) | even and oval, the pack's own | the player; few others |
| `round` | wide, full, short chin | the young, the well fed |
| `square` | straight sides, broad flat chin | the strong, the stern |
| `long` | tall, narrow, long nose | the lanky, the gloomy |
| `wedge` | broad brow, small pointed chin | the slight, the sharp |
| `pear` | narrow top, heavy jowls, short chin | the heavy, the idle |
| `craggy` | wide cheekbones over hollows, humped nose | the old, the weathered |

| Setting | -1 | 1 | Reads |
|---|---|---|---|
| `build` (its own line) | lean: narrow waist, thin limbs and neck | heavy: a belly, thick limbs and neck | across a room, with height and hair |
| `length` | short, broad face | long, narrow face | across a room |
| `jaw` | narrow, small | wide, strong | across a room |
| `ears` | small, flat | large, sticking out | across a room on cropped or pinned hair; long hair hides them |
| `chin` | weak, set back | long, jutting | talking, best from the side |
| `forehead` | low, sloping back | high, upright | talking; hair hides it |
| `nose_hook` | dished, tip up | humped, tip down | talking, turned |
| `nose` | short, turned up | long, high bridge | talking, turned |
| `nose_width` | narrow | broad | talking |
| `cheeks` | hollow, high bones | full | talking |
| `brow` | high and soft | low and heavy (stern) | talking |
| `mouth` | small | wide | talking |
| `eye_spacing` | close together | far apart | talking |
| `broken_nose` | bent to their right | to their left | talking |
| `uneven` | their left brow higher, jaw askew | their right | talking, faintly |
| `eyes` | narrow | large | close up |
| `lips` | thin | full | close up |

- **`age`** is how old the skin is, not how old the person looks: 0 is skin of twenty, 0.08 the player's (mid twenties), 0.33 forty, 0.5 fifty, 1 Idrenna's. It lines and hollows the face and spots the skin; from 0.5 on the skin is as weathered as it gets. **Grey hair or a bald head adds about 10 to 20 years** to how somebody reads: fresh eyes took a bald miller at 0.45 for 60 and a grey weaver at 0.5 for 70. So choose the hair and `age` together (`grey_hair` is a dye you set yourself), and state in the brief the age people will see.
- **`skin`:** `pale`, `fair`, `tan` (the default, and the player's), `brown`, `dark`, on the head and hands together. Torchlight makes every tone look lighter.
- **`eye_color`:** `brown`, `grey`, `green` or `blue`. Up close only.
- **`scar`:** `brow_`, `cheek_` or `lip_`, then `left` or `right`, their own side. One each. Hair can hide it.
- **`stubble: true`** on a man's `head`: several days' growth. Lighter on the young. Every man without a beard already has a shaven shadow.
- **`eyeshadow: true`** keeps the dark violet painted round her eyes, and heavy lashes. Only for someone who would paint her face.
- **`grounded`** (a top-level line) is on unless the brief says `false`: smaller eyes, thinner brows, and skin and hair with form, wear and dirt painted in (`skin.py`). Nobody is `false` any more; the switch is there for a comparison. Under a hood the eye sockets are painted lighter (`skin.HOODED`), because the hood shades them already and black ones read as a skeleton.
- **A young woman:** the pack's head frowns, so use a `brow` from -0.4 to -0.6. Her skin has no lines or hollows by itself. Large `eyes` with a short `nose` and `length` read as a child: keep `eyes` under 0.4.

#### Planning a village

The packs have three hair styles for men (and a mirror of one), four for women, bald and one beard, so hair can't carry a village alone. Before the first brief, write one line for each person (height, build, hair, beard, head, main garment and its dye) and check three things:

- Everyone of one sex has their own pair of hair and beard while there are free ones: a man has eight (parted, cropped, long or bald, each with a beard or without). After that, people who share hair differ in height by 8 cm or more, or in build by a full step.
- A hood is a hair style too, but not with `linen`.
- Give the strongest looks (bald and heavy, very tall, long and grey) to the people the player talks to.

#### Hair

Everyone's hair is the pack's shape in our own paint, with a painted hairline and painted brows (`hair.py`; the user chose it, `decide-hair-way`). It's on by itself: name the parts and one dye.

| Part | Reads as | Under a hood |
|---|---|---|
| `hair_parted` | a wave swept from a side parting; the hero's | fits: only the front of the wave shows |
| `hair_parted_mirrored` | the same, parted on the other side. Not another style: `cast.py` counts it as `hair_parted` | fits |
| `hair_buzzed`, `f_hair_buzzed` | cropped | fits: only the front edge shows |
| `hair_long`, `f_hair_long` | to the shoulder, parted in the middle | the front locks show, as on Idrenna. His leave a small shred at the back of `ranger_hood`, so look from behind |
| `f_hair_up` | pinned up, with a fringe and two loose locks | fits: the fringe and locks show |
| `f_hair_buns` | the same with two large side buns. It suits another genre: only when a brief wants it | refused: the buns come through it |
| `beard` | a full beard; one shape | fits |

- **Settings:** only `dye` and `keep` (0.6 to 0.8). The head part needs nothing. Keep the `brows` or `f_brows` line even on a bald person: its `dye` colours the painted brows.
- **`painted_hair: false`** (a top-level line) keeps the pack's own paint and brow mesh. Nobody has it: the user chose the new hair for Idrenna too.
- **A new pack hairstyle** needs a line in `PARTS` with `grows`, and maybe an entry in `GROWTH`: where its crown or knot is, and where to trust the direction the artist laid.
- **Faint is right.** Strands are 10% of the light; broad light and shade carry the form. If it reads as wood, lower `STRENGTH`.
- **Extra styles** (`own_hair.py`): hair of our own shape, grown on any head. Not the normal route. Use it when a named character needs a style the pack lacks, when two people the player meets in one place would share a shape and colour, or when a pack shape has had two fix rounds without passing (`hair-styles-own`). The part is `hair` or `f_hair`, with `style` and `way`:
  - `broad2` is good at buns, tied and long hair, and hair seen from behind (`framed_thick`, `swept_over`). Known faults: on short hair the front edge reads as a cap, and the crown is lumpy.
  - `locks` is good at short men's hair in close-ups (`swept`, `pinned`). Known fault: it breaks up into dots at talking distance.
- **See them all:** `python3 scripts/tools/trials/hair/styles.py build`, then `photos`, then `clean`. It writes `.replay-out/hair/sheet.png` with every style and both extra ways from the front, turned and behind.

#### Dyes

`cloth` is every garment's main colour and `leather` its trim, whatever the pack painted. Boots, belts and bracers are mostly `leather`. Torchlight reddens browns:

| Dye | In torchlight | On skin-tight sleeves it reads as |
|---|---|---|
| `peat` | dark grey-brown | cloth on any skin but `dark` |
| `olive` | near black, faintly green | cloth on any skin but `dark` |
| `leather` | dark wine-brown | cloth on any skin but `brown` and `dark` |
| `teal` | deep blue-green, the player's: not for villagers | cloth |
| `iron` | blue-grey | cloth, or metal |
| `oak` | warm tan, brighter than its swatch | a bare arm on `tan` and `brown` |
| `linen` | pale grey-tan | a bare arm on `pale`, `fair` and `tan` |
| `dark_hair`, `brown_hair` | black, dark brown | |
| `red_hair`, `fair_hair`, `grey_hair` | dull auburn, straw, pale grey | |

- **How sure this is:** every dye was seen on a swatch in the crypt's torchlight. On sleeves, only `leather` on `pale` and `olive` on `fair` were photographed for this table; the rest of that column is judged from the swatches, so look at your photos.
- **Factions own colours** (`docs/art-bible.md` → Faction color groupings): check the row before dyeing. Living Hessane villagers may wear `olive`, and `linen` as the main cloth of a shirt or tunic. The brief check refuses `linen` with a hood or an `age` from 0.7: in a dark level that reads as a skeleton. Keepers stay in `peat` and `oak`.

#### What went wrong before

- **Sleeves that look like bare arms.** `f_sleeves` and `ranger_sleeves` are skin-tight. A dye near the skin's own tone reads as an arm in torchlight (Dyes, above).
- **The pack's own colours or shapes showing.** Give each clothing part `cloth` and `leather` dyes (ranger parts `metal` too). An area without its own dye takes the next one. The loose tunics lose their buckles and buttons in the build.
- **Two people who are the same person.** Two agents copied the recipe's example numbers and picked the same beard, so the smith and the miller were one man in two hair colours. `cast.py` now fails that; don't get past it with colours or by moving many settings a little.
- **A caricature.** A strong head with strong settings on top adds up. The miller's lower cheeks were wider than his cheekbones and the ploughman's face was longer than 999 men in 1,000. `proportions.py` now fails both.
- **Hair through the hood.** Hair is pulled inside `f_hood` and `ranger_hood` by itself. A new hood needs a line in `HOODS` (`build.py`).
- **Boots from the wrong body** sink into the floor: take them from an outfit of the same body.
- **A tunic darker than its palette colour:** compare dyes in the photos, not as numbers.
- **Hair like wood grain.** Strands painted along the pack's texture ran sideways, met in a seam at the back, and were too even. They now follow a growth direction in space (`GROWTH` in `hair.py`). Judge hair from behind and at true game size first: close-ups passed locks that broke into dots in play.

#### How it works

- **Two bodies:** same bone names, joints up to 8 cm apart (`lock_skeleton.py -- male|female`), so each pack file in `catalog.py` is tied to one body and a brief can't mix them. To put one body's garment or hair on the other, add its file again with refit `True` and the other body (`f_loose`, `hair_long`).
- **Faces:** `faces.py` and `aging.py` hold one set of tables, placed on the female head. A man's head is read through its landmarks (`LANDMARKS`), so a change there shows on both: look at both, at -1 and 1. The kinds of head and eight of the settings come from MakeHuman's CC0 shapes instead: `make_heads.py` holds their mixes and writes `assets/shared_body/heads.npz`, which is what the build reads. Its data goes in `.downloads/makehuman/` (`sources.json` has the commit); only `make_heads.py` needs it. Eyes, brows, beard and hair move with the skin, and paint stays where the unshaped face had it.
- **Proportions** (`proportions.py`): 17 ratios between landmarks on the head, after every setting has moved them. The ranges are real people's (a survey of 3,997 adults) or MakeHuman's shapes at three quarters strength, stretched to take in the smith, carter and weaver, whom the user called well proportioned. If a face you believe in fails, ask; don't widen a range to pass. If one you don't believe in passes, that's a missing measurement: file it.
- **Skin** (`skin.py`): a smooth head in even colour reads as play dough beside clothes whose folds and wear are painted. So the planes of the face are painted (`SHADOWS`, `LIGHTS`), with a baked map of how closed in each spot is, broken-up colour, pores and dirt. It's soft-edged and the same on both sides, so it holds under any torch. **Real isn't old:** each line has two strengths, at twenty and once aged. Crisp creases, a clear lip, blood in the cheeks, nose and ears, freckles, pores and grime are at full strength at any age (but little of the mottling and grime on a young forehead, where the user saw sunspots); hollows, bags, folds, blotches and grey come with `age`. One dial for both gave play dough at one end and a thirty-year-old ploughman of twenty at the other. The face is also shaded a little crisper than its mesh (`faces.firmer`), which sets nose, cheekbone and jaw apart without moving a vertex; in full it ages the young, so they get half.
- **`keep`** is the share of its triangles a part holds before the final fit to budget.
- **Clean:** Godot dumps what every clip does to each joint (`dump_poses.gd`), then Blender (`build.py`) refits, shapes, removes hidden faces, reduces, seats sleeves and neck, paints one albedo and measures. It fails when soft clothes stretch past `outfit_stretch_p99_ratio`. Rebuilds are byte-identical. A changed clip needs a rebuild.
- **Provenance:** `record_sources.py <id>` after changing parts. Changing any script in `scripts/shared_body/` makes every shared-body character stale: re-run them all and check that the ones you didn't mean to change are byte-identical. **Do it last, after the final script edit,** even one that only deletes a duplicate function: CI's `validate` fails otherwise.
- **Other views:** the player in play, `scripts/review/player_photos.tscn` and `scenes/world/trials/PlayerCompare.tscn` (M swaps the model, N the stance). The NPC scene in Level 1, `scripts/review/npc_photos.tscn`.

#### Clothes made by script

**A variation is settings only, no code.** The robe is one design with a dial for each thing that changes how it reads. In the brief, on `f_robe` (or `robe` for a man), listed after the clothes it covers:

```
- {part: f_robe, cloth: olive, mantle: olive, cord: leather, length: -0.6, width: -0.3, folds: -0.5, wear: 0, patches: [left], stitched: false}
```

| Setting | Range | What it does |
|---|---|---|
| `length` | -1 .. 1 | to the knee .. mid-shin at 0 (Idrenna's) .. to the ankle |
| `width` | -1 .. 1 | narrow .. full skirt |
| `folds` | -1 .. 1 | few and shallow .. many and deep |
| `wear` | 0 .. 1 (0.5 without) | a new, stitched hem .. a torn, frayed, muddy one |
| `patches` | a list of `left`, `right`, `back_left`, `back_right`, `front_left`, `front_right` | square patches with big stitches, in the `mantle` dye, then the `cloth` dye, in turn. None without |
| `stitched` | `true` (without) or `false` | the row of stitches on the shoulder layer's edge |
| `loose` | `true` or `false` (without) | hangs in the pattern's own full shape, not close to the wearer's hips. Idrenna's; the build doesn't hold it to the hip limit |
| `cloth`, `mantle`, `cord` | dyes | the robe, its shoulder layer (mixed with some `cloth`), and the cord with all its stitches |

- **It follows the body:** either sex, any `build`, a stoop or an upright stance, with or without a hood. `robe-on-an-upright-woman` was the shoulder layer's fixed heights; it now reads the hood's edge and the neck in the pose they stand in all day.
- **Needs before it:** a loose tunic, loose trousers, boots and tight sleeves (`f_loose_tunic`, `f_loose_trousers`, `f_boots`, `f_sleeves`; `peasant_tunic`, `peasant_trousers`, `peasant_boots`, `ranger_sleeves`), and usually `f_wool_sleeves` or `wool_sleeves` over those. The robe takes the tunic away.
- **Try it before anyone ships:** `python3 scripts/tools/trials/clothes/people.py build <name>`, then `photos <name>`, then `clean`. A name is a brief, with changes after `@`: `"plain_robe@f_robe.length=1"`. About two minutes each, two at a time. Look at `neck_back`, `walk_side` and `talk_near`.
- **Read the build's numbers** (manifest, `report.garments`): `leg_through_cm`, `back_hem_rises_cm`, `fold_depth_cm`, and `bare_neck_cm`, the tallest strip of neck between hood and shoulder layer from any side.

**The apron** (`apron`, `f_apron`) goes over the loose tunic, trousers and boots, and takes nothing away:

```
- {part: apron, cloth: linen, cord: linen, flour: 0.8, wear: 0.6}                       the miller's
- {part: f_apron, cloth: peat, cord: linen, bib: false, length: 0.3, width: -0.6}     an alewife's, tied at the waist
```

| Setting | Range | What it does |
|---|---|---|
| `length` | -1 .. 1 | mid-thigh .. the knee at 0 .. mid-shin |
| `width` | -1 .. 1 | how far round the hips it wraps (75 .. 95 .. 115 degrees each side), and how full it is |
| `folds` | -1 .. 1 | few and shallow .. many and deep |
| `wear` | 0 .. 1 (0.5 without) | clean, straight hem .. grimy and frayed |
| `flour` | 0 .. 1 (0 without) | dust on the chest and the lap, and finger streaks where the hands are wiped |
| `bib` | `true` (without) or `false` | the bib and its neck loop |
| `loose` | as the robe's | |
| `cloth`, `cord` | dyes | the apron, and its ties and loop. `linen` only where linen is allowed (Dyes, above) |

**The cloak** (`cloak`, `f_cloak`) is short, pinned under the throat, open in front over both arms and hanging behind them. It goes over the loose tunic, trousers and boots, and takes nothing away. **Women only for now** (the user, 2026-12-30): the men's idle holds the elbows out and back, and the cloak bulges over the left one, until `cloaks-on-men` is done. Not with a robe, a hood or long hair:

```
- {part: f_cloak, cloth: olive, metal: iron}                            the herb seller's
- {part: cloak, cloth: oak, metal: iron, length: 0.5, wear: 0.9}        a heavy man's, for the road
```

| Setting | Range | What it does |
|---|---|---|
| `length` | -1 .. 1 | the back's hem: the waist .. just under the seat at 0 .. mid-thigh |
| `width` | -1 .. 1 | the back a little narrower than the shoulders .. as wide as they are |
| `folds` | -1 .. 1 | few and shallow .. many and deep |
| `wear` | 0 .. 1 (0.5 without) | clean, whole edge .. muddy and frayed |
| `cloth`, `metal` | dyes | the cloak; its ring pin (`iron` without) |

**Things at the belt** (`belt_goods.py`): `belt_pouch` and `herb_bundles` (`f_` for a woman), worn alone, together, with or without the cloak. They need only the loose tunic and trousers. `side: left` or `right` (a pouch hangs right and herbs left without it; never both on one side), dyes `leather` and `metal`, or `cord` for the twine. The herbs keep their own muted colours.

**A new garment** is a short file like `robe.py` (a closed tube), `apron.py` (an open panel) or `cloak.py` (laid over the shoulders, no simulation): a pattern in plain numbers, a `dress` that puts the kit's pieces together (`clothes.py`: `bodice`, `hung` skirt, `lap_front`, `Layer`, `cord`, `cover`) and a `paint`. A new design is shaped live in Blender first (live-blender skill), so tell the user. Then give it an entry in `PARTS` (`catalog.py`): `made`, what must be listed before it (`needs`), whose stretch it's held to (`instead_of`) and the settings it `takes`; and a line in `LAYERS` (`measure.py`).

- **A setting at 0 changes no number, not even its last digit.** The cloth simulation jumps with the smallest change, so settings are added on, and what's read off a pose is rounded. That's how Idrenna stays the same byte for byte while the kit grows. Compare her hash after every change to it.
- **After a clip or pose change, only rebuild.** The folds are simulated from plain numbers, with no clip or body in them, so they stay. The room for the legs and the weights are worked out again, smoothly. Then look at the walk.
- **The simulation is repeatable** on one machine and Blender version. Another version may settle the folds a little differently: rebuild and look.
- **An open panel is still a full ring of columns,** so every kit step works on it: `hung(..., panel=mask)` keeps only the panel's columns off the legs, and only those are put on the sheet. `cloth.hang(close=False)` drops it with free sides.
- **A skirt that swells below the tie had four causes on slim people** (`skirts-on-slim-people`). In the order to check them:
  1. **The pattern.** Its ovals are drawn on fuller hips and only shrink a little with `build`, so a lean person's skirt swells before any clip is played. `drawn_in` brings the hung cloth in to a line pulled tight round the wearer's own hips, folds and all.
  2. **What's under it.** The tunic's flared tail holds an apron out like a hoop; `tuck` presses it flat where it's hidden.
  3. **Legs nobody sees.** `make_room` pushes the cloth by the deepest leg in any frame. The middle of a skirt hangs between two legs, so no weights can make it follow whichever leads: it's the *inner* side of the leading thigh that comes through, and slimming that saves twice what slimming the front does. Don't make room for legs the garment deletes, but do let them guide the weights (`legs_from`).
  4. **How the room is spread.** Straight from the tie to the widest point, a heel at the hem fills out the hips. `FLARED` opens it lower down.
  Then check just below the tie: `ROOM_BY` fades the room in there, and once an apron hung close, a slow fade let the hip crease through by 0.4 cm.
- **The build measures it:** `stands_off_cm` in the garment report, at the hips and the hem, folds left out. Over `OFF_HIPS_MOST` it fails, unless the brief says `loose: true`. Idrenna's does: her robe was approved with that shape. Look from the front as well as the side; the number is the worst point all round.
- **What the build refuses on a cloak:** an arm, a sleeve, the tunic or the trousers more than 0.5 cm through it in any frame of any clip (`arm_through_cloak_cm`, `clothes_through_cloak_cm`), any cloth through itself (`cuts_itself_cm`), or a hem much narrower than its back (`hem_to_shoulders`). At the belt: a thigh or a hand more than 1 cm over the front of a pouch or a bundle (`buried_cm`, `in_the_hand_cm`).
- **Lay a cloak in every frame, seen square to the chest.** The idle turns the chest about 18 degrees and holds the elbows 5 cm behind the back. A cloak laid once, or laid square to the world, has an arm in it. `cloak.py` lays it again on each frame, then finds weights that follow (`closest`).
- **Look between the grid's points, on the posed points.** A cuff cut through a face whose corners were all clear. Take the point halfway between two *posed* corners: posing a halfway point with halfway weights gives a place the mesh never goes, and reported 0.9 cm that wasn't there.
- **A cloak's back hangs plumb from the shoulders' points,** as wide at the hem as there, with folds that start at the shoulders and deepen all the way down. **The front falls no lower than the top of the arm:** any lower, and the cloth over the upper arms makes the whole cape bulge there and taper to the hem, whatever the back does. Then the arms show past its sides. The first version was laid round the arms and drawn in to the hem to look slimmer, and looked like a beetle's shell with every clipping number at 0.0. `hem_to_shoulders` now refuses that (under 0.60; the shells were 0.46 to 0.51, this cut is 0.63 to 0.79).
- **Numbers for clipping say nothing about the shape.** Look at `back` and `walk_back` at full size. **Measure the silhouette the viewer sees:** a first `hem_to_shoulders` left out the cloth over the arms and gave a tapering cape 0.98.
- **Columns that turn from lying on the arm to hanging need room** (`ACROSS`, and the smoothing in `lay`), or they cross each other in the walk. Try all settings at 1 on all nine bodies: that's where it shows.
- **What hangs below an elbow stays out as far as the elbow holds it** (`Fitted.plumb`), or the cloth swings back in under it and shows a hump from the side.
- **Where two layers overlap, push both the same** (`both_fronts`): a push for one front brought it out through the other, under the pin.
- **A hem below mid-thigh needs the skirt's leg handling.** At the back of the knee, the heel swinging back pushed the whole hem out 24 cm. The cloak's `length` stops before that.
- **Where a rigid thing can hang at a belt:** in front, within about 50 degrees of the middle. At the side of the hip the hand passes 2 to 8 cm into it on most bodies; a pouch fits at about 35 degrees, over the front of the hip. Below about 15 cm under the belt a thigh lifts over it. Measure along the belt, not in degrees, or on wide hips it lands at the side (`Hips.hung`), and let each thing find its own place (`placed`).
- **A trade reads by contrast.** Dark olive over a dark olive tunic hides both the cloak and what hangs at the belt at play distance. Over linen or oak, both read.
- **The build refuses clipping** (`clothes.THROUGH_MOST`, in every frame of every clip): a leg through a skirt (`leg_through_cm`), the tunic through an apron or its bib (`tunic_through_cm`), the trousers through the tunic beside an apron (`trousers_through_tunic_cm`), and cloth through itself (`cuts_itself_cm`: how much of its height, counting only what goes 5 mm deep or more).
- **Clipping on an apron had four causes** (`apron-clipping`). A notch in a fold or a border that goes in and out of sight is the first:
  1. **Folds lapped over themselves.** The simulation leaves some, and drawing the skirt in laps more. `opened` lays each row's columns back in order round the middle. It runs *before* `shape` as well as after it: a lapped fold hides how deep it is, and the leg then pushes it 2 cm further out. Work out `hips` again after it, because the columns have moved.
  2. **A deep fold beside a free side** hides the border, and right under the tie it tips over when the thigh lifts. `BESIDE` flattens it, and `no_shelf` keeps each row below the last.
  3. **A tunic pressed flat lets the trousers through beside the apron,** which looks like a ragged hem. `tuck` sinks them under it (`UNDER_TAIL`).
  4. **The tunic has its own belt,** at another slant than the ties, and a bib's sides sink into it. `belt_off` removes it after everything is fitted over it; taken off first, the waist shrinks and the tie sinks into the bib. An apron without a bib keeps the belt.
- **Measure between a grid's points, not only at them** (`cloth.finer`): the belt came 1 cm through the bib and every corner of the grid was clear of it.
- **Columns aren't angles.** The robe's grid starts in front and the apron's behind, so column 36 is the back of one and the front of the other.
- **Pale dust needs edges.** Flour painted as soft light on the folds looked like satin; broken patches in a flat colour read as flour. Warming the linen made it a leather apron at play distance.
- **A strap is a flat tape without a back** (`cloth.tape`). Closed all round, smooth shading rounded it into a hose.
- **Look at the live shape and the script's side by side,** on the same posed body, and measure the distance between them. A strap sewn to one corner and mirrored stood off the other: folds aren't the same on both sides.
- **Fit cloth in the pose they hold all day,** with their own library's clips, and carry that pose's normals into the file (`Sheet` does). In the rest pose the cloth is crumpled, and normals taken there show as hard dark patches that look like shadows or holes.
- **Weights:** try every split over the few bones that matter (`closest`). Smoothing them too little makes a cape break into plates; check `stretch` and look, both.
- **A cape over folded arms can't also wrap hanging arms.** It's cut shorter at the sides (`SIDES`); about 3 cm of Idrenna's right sleeve still shows through its edge in the walk (`cape-over-hanging-arms`).
- **Poke-through in the motion review** can be a false alarm: it compares with the nearest point in the rest pose, so a forearm folded in front of a cape counts. Look before fixing.

#### Clothes the hero can take off

The hero is one nude body, `hero_body`, and a mesh for each piece he wears (`source: gear`). `scenes/player/GearModel.gd` joins what's worn into one surface. Villagers stay one mesh. Why it works this way: `docs/trials/swappable-gear.md`.

**Adding a piece:**

1. **Get the packs** (next section), and run `python3 scripts/gear/gear.py build` once: checking needs every piece built on this machine.
2. **Copy the nearest `assets/briefs/gear_*.yaml`.** Set `slot`, the body regions it `hides`, its `parts` and dyes, and the budget from the art bible (the dressed hero). `gear_catalog.REGIONS` lists the regions. Hide a region only if the piece covers all of it.
3. **Fit it, only if it needs it,** in `gear()` and `seat()` in `scripts/gear/build_gear.py`: to the body and the shared lines (neck, belt line, waistband, knee, elbow), never to another piece. A chest piece gets the neck and belt line from `seat()`: add its part's name there.
4. **Build:** `python3 scripts/shared_body/record_sources.py <id>`, then `python3 scripts/pipeline.py <id> --stage all`. That also rewrites `data/gear/pieces.json`, which the game reads.
5. **Measure:** `python3 scripts/gear/gear.py check` (about a minute). It tries every full outfit in every clip and compares it with the one-mesh hero the user approved. Each number names the parts and the height on him where it's worst.
6. **Look:** `python3 scripts/gear/gear.py photos [stand] [close] [collar] [move] [bare] [held] [only=<outfit>]`, in `.replay-out/gear/photos/`. `collar` follows the neck through every clip; `cost` times him instead. Check the collar from behind, the waist, the hems and the knees at full size.
7. **Make the item** in `data/items/`: `type = 1`, `slot`, `gear = "<asset id>"`. Then its picture (`make_item_icons.gd`): a skinned piece goes in as it is, arms out, so turn one with sleeves 45 to 58 degrees or it comes out tiny.

**Things he holds** (weapons, shields) aren't joined into him. The item names a scene, `held = <Held*.tscn>`, and `Player.show_gear()` hangs it on the socket its slot has under `sockets` in `data/gear/slots.json`; the bone behind a socket is only in `data/rigs/player_sockets.tres`. To add one:

1. Make the model (Scripted assets, above; worked examples `generators/shield.py` and `line_shield.py`) and its entry in `make_held_props.gd`. The offsets are in the bone's own frame, and **the forearm's frame is a quarter turn from the hand's**: print the bone's rest before guessing.
2. **Anything on the arm: measure the turn about the bone, don't judge it by eye.** Pose every clip, skin his mesh, and count the points inside the shield's volume at each 15 degrees. A round shield of 62 cm clears him in every clip at one turn only, 30 degrees from the back of the arm towards the little finger; straight off the back of the arm it cut into him in both attacks and the run. A rectangle swings level whenever the arm bends, so keep it modest: 40 x 60 cm, curved round the arm, clears him at 60 degrees towards the little finger, but for a touch in the heavy attack (2 points of his mesh) and in the death (20). At that turn its painted face also shows from behind. At 44 x 66 cm he meets it about twice as much. A long blade needs the same count: straight along the thumb the arming sword cut into his jaw as he ran, and 15 degrees towards the back of the hand cleared it. The game's camera, behind him, hides both faults.
3. The item in `data/items/`, its picture (`make_item_icons.gd`), then `gear.py photos held`: each thing standing, running and attacking, and everything he can drop on the floor.

**A dropped item** shows its own model: `Item.model` if it has one, else what it is held or worn as. It lies on its back if it's less than half as deep as it's tall.

**A new slot** is one word in `data/gear/slots.json` (and `needs`, if it can't be worn without another; and `sockets`, if it's held). The inventory, saves, menu and checks read it from there. In the menu it also needs a symbol (`scripts/tools/ui_symbols.py`) and a line in `BODY_PLACES` and `SLOT_KINDS` (`InventoryUI.gd`). The joined shader has room for 8 albedos, body included.

**Moving an item to another slot, or adding one he always seemed to have, changes old saves.** `SaveManager` puts each saved item where it goes now; a key missing from the saved slots dates the save. Add a case to `tests/unit/test_old_saves.gd` first.

**CI fails** a piece that's stale, over budget or over a limit, an outfit nobody measured, and armour whose item and piece disagree. A miss that's known and reported goes in `data/gear/pending.json` with its number: it may not get worse, and must be dropped once it's fixed. Never put one there to get past the check.

**Traps:**

- **Never drop a face because another garment covers it:** that one can come off. Drop it against the piece itself and a thinned body.
- **Metal came out nearly white** when a piece's atlas had no head in it: the empty atlas counted as part 0. `paint.bake(first=1)`.
- **Cloth that stretches at an elbow** may only have lost its hidden, unstretched faces, which moves the 99th percentile. Cut what's always covered, then even out the weights (`even_weights`): the tunic went from 1.22 to 1.12 times the artist's.
- **Trousers over a shin keep the artist's weights.** With the skin's own they turned inside out behind a bent knee.
- **A standing collar has no room between his full neck and a hood.** Moved off the skin point by point it crumples; moved a side at a time it comes through the hood. Leave the collar as the artist made it and slim the neck: the brief hides `neck` and has `shows: [collar_neck]`, a second neck in `hero_body` that shows only then. It fits the Ranger vest and hood; another collar needs its own (`collar_neck()` in `build_gear.py`, a name in `gear_catalog.STAND_INS`).
- **A strap or tab that stands off the cloth** swings out when a joint turns. Take it off (`drop_tabs`), and check the count: a first cut also took the sleeves' linings, and `inside` rose.
- **Godot exits 0 after a script error.** `gear.py photos` looks for `SCRIPT ERROR` itself.
- **Mesh edits in `scripts/gear/` don't touch the villagers;** any edit in `scripts/shared_body/` does.

### Getting the outfit packs

Rebuilding a shared-body character needs the original packs on disk. Playing, testing and CI don't. Their versions and hashes are in `assets/sources.json` → `packs`, recorded by hand; `record_sources.py` only adds a character's own files.

| Pack (Quaternius, CC0, Standard tier) | Page | Zip goes to | Zip's SHA-256 starts |
|---|---|---|---|
| Universal Base Characters: bodies, hair | https://quaternius.itch.io/universal-base-characters | `.downloads/ubc/u.zip` | `fdbf1804` |
| Modular Character Outfits - Fantasy: Ranger, Peasant | https://quaternius.itch.io/modular-character-outfits-fantasy | `.downloads/mco/m.zip` | `d7d11966` |

MakeHuman's head shapes (CC0 data, none of its AGPL code) are needed only to change `make_heads.py`: the folder `makehuman/data` of https://github.com/makehumancommunity/makehuman at commit `a8bc2d54ff0ac92e78ff71431b1023eda42bf482` goes to `.downloads/makehuman/data`. `sources.json` has its hash.

- **A new worktree on this Mac:** copy them from the main checkout: `cp -Rc /Users/zach/Documents/repos/project-whiskeyjack/.downloads <worktree>/` (`-c` clones, so it takes no space). Don't symlink: `pipeline.py` resolves the path and refuses files outside the repo.
- **A new machine:** itch.io has no direct link, so ask the user to download the free Standard zip from each page. Save them under the names above, compare `shasum -a 256` with `archive.sha256` in `sources.json`, then `unzip` each one inside its own folder.
- **If the hash differs,** the pack was updated. Don't build from it: joints may have moved, and Quaternius's newer licence forbids redistribution. Check the licence file inside and ask the user (`docs/trials/shared-base-body.md` → Licence).

## Tools

`scripts/tools/import_pack.py` imports sourced kit pieces (above).

`BLENDER` and `GODOT` environment variables override the defaults: `blender` / `godot` on PATH, then `/Applications/Blender.app/Contents/MacOS/Blender` and `/Applications/Godot.app/Contents/MacOS/Godot`.

## Known limits

- The Cycles bake path (albedo from a node chain) hasn't yet been exercised on a real asset.
- The humanoid mapping is a name heuristic (it covers Blender, Sketchfab and Mixamo naming). The editor's BoneMap is authoritative.
- The prop up-direction isn't detected; the socket's child `Transform3D` absorbs flips.
- Stage 4 renders `front`, `right`, `back` and `top` **with the albedo texture in true color** (the Standard view transform, since the default AgX made albedo look like grey clay), plus `clay_front` (grey, form only) and `wireframe_front` PNGs into `assets/manifests/<asset-id>/` (Blender Workbench, offline; `assets/manifests/.gdignore` keeps Godot from importing them). Gross-failure flags are warnings only: missing geometry (no triangles, or a view under 0.5% coverage) and holes (welded boundary loops). Fused parts need a human look at the renders.
- The budget unit is triangles. Vertex counts (as imported, split at UV seams; and welded) are recorded as metrics only; the first blade was 1,454 split and 519 welded for 1,026 triangles.
