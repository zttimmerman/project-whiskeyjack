---
name: level-building
description: How to build or change a level, room, corridor or dungeon in this project - layout, assembling the scripted crypt set, ceilings, occluders, light, navmesh, tests, measurements and the user's check. Use for any work on scenes/world/, including adding a room to an existing level, dressing or relighting one, or replacing its pieces. A new piece for the level is made with the asset-pipeline skill.
---

# Building a level

**Execution:** scenes are hand-authored: write the `.tscn` directly, or use the Godot MCP if the agent's editor is already running (godot-mcp skill). Checks run headless. Photos need a window, so they go through `scripts/tools/quiet_godot.sh`.

**Worked example:** `scenes/world/Level1.tscn`, rebuilt from the scripted crypt set in PR #81 and approved in play by the user. `scenes/world/crypt/CryptRoom.tscn` is the small reference room, with stairs, a raised end and braziers. Copy their structure and node names, because the tests and tools look for them.

**Numbers live elsewhere.** Layout, encounter and readability targets are in `docs/design-bible.md` §4, §5 and §9; light values are in `docs/art-bible.md` → Rendering. Read them before drawing a layout. The metres below are only how the pieces fit together.

## 1. Before building

1. **Which kind of job is it?**
   - A new room or level: go on.
   - "The crypt" or "the next room" without a name is ambiguous: Level 1 is the Eastern Road but uses the crypt set, Level 2 is the Hollow Choir and is still grey boxes, and `CryptRoom.tscn` is only a reference room. Say which you'd take, and ask.
   - Replacing or relayouting a level that ships, or one of its rooms: that's wholesale, so **ask the user first**. Rebuild it without changing the layout, routes, encounters, triggers or node names unless they asked for that.
   - The first level in a new style: build one small room, and get the user's yes before a whole level (`docs/backlog/README.md` → When to stop and rethink the method).
2. **Read** the design bible sections above, the place's entry in `docs/world/`, and `docs/backlog/camera-wall-snap-in.md`.
3. **Take the "before" photos and measurements now** if the level exists (step 6), from the untouched scene.
4. **Plan the layout on paper:** each space's floor rectangle, openings, the critical path, where fights happen and what the player sees on entering. Give fights room for the camera and keep pillars clear of where the player moves: in a 4 m side chamber the camera was forced almost overhead.
5. **Write the tests first** (step 5) and commit them failing.

## 2. Assemble it from the scripted set

- **The pieces** are the wrapper scenes `scenes/world/crypt/Crypt*.tscn`: a StaticBody3D with the mesh and box or cylinder collision. Their sizes are `size_m` in `assets/briefs/crypt_*.yaml`. Don't use `scenes/world/kit/` (KayKit); it's being replaced.
- **A piece that's missing** (a sarcophagus, a different door): build it with the asset-pipeline skill → Scripted assets, then write its wrapper scene like `CryptChest.tscn`. Collision must span what you see.
- **Never scale a piece.** Use the half pieces for odd lengths, and turn floors and ceilings by 180° for variety.
- **The grid:** floors, walls and ceilings are 4 m bays that interlock at their joins; half pieces are 2 m. An old room that isn't a multiple of 2 m (Level 2's 5 × 6 m alcoves) needs a small size change or a new piece; put it in your question to the user.

| Piece | Where it goes (as in Level 1) |
|---|---|
| Floors | top surface at y 0, centred on the bay |
| Walls, niches, doorways, halves | y 0, centre line 0.25 m outside the floor's edge |
| Piers | in corners and at the sides of openings, to cover the joins |
| Buttresses | on long corridor walls, over a join |
| Sills | across an opening, over the joint between two floors |
| Hall pillars (round, banded, broken) | they reach a hall's ribs; pillars A and B are only 4 m, as in the crypt room |
| Torches | on the wall's face at about 2.45 m |
| Candles | in niches, and nowhere floating |
| Stairs, ledges | a 1 m rise |

- **Scene tree:** `NavigationRegion3D` holds `Floors`, `Walls`, `Pillars`, `CorridorPillars`, `Piers` and `Dressing`. `Occluders`, `Ceilings`, `Torches`, `Candles`, `Player`, enemies and `CanvasLayer` (HUD and menus) sit beside it.
- **Enemies come after `Player` in the scene.** An enemy placed before him never finds him and stands still (`enemy-player-lookup-order`).
- **Repeats are what makes a set look cheap.** Walls have two different faces: no room shows the same face twice, no two neighbouring floor tiles match, and no prop stands beside its twin.

## 3. Ceilings and occluders

- **Every walkable spot is roofed.** Ceiling tiles go at y 4.05 over corridors, resting on the 4 m walls, and at y 5.45 over halls.
- **Halls need the step from wall to ceiling:** corbels along every wall (y 3.985, 0.55 m outside the floor's edge) and ribs under the ceiling (y 5.03). Without them you see a gap above the walls.
- **Occluders:** `rendering/occlusion_culling/use_occlusion_culling` is already on in `project.godot`. In the level, put one `OccluderInstance3D` with a thin `BoxOccluder3D` (0.06 m) **inside** each solid run of wall, as tall as the wall and ceiling edge, and one above each opening. None may stick out into a room or cross an opening, or visible things vanish. In Level 1 this roughly halved the draws in the worst view.

## 4. Light

- **Roofed crypt interiors use the warm key the user approved.** Copy Level 1's `DirectionalLight3D` and `Environment_level1`; the values and their reason are in the art bible → Rendering. The cool standard key in `CryptRoom.tscn` isn't the one for levels.
- **Every other light sits on a visible flame.** `CryptTorch.tscn` carries its own light. Never add a light with no source, and never brighten a texture to fix a dark room.
- **If the floor or the characters read too dark,** move or add torches first, then change ambient or key energy, and measure again. A different key or mood is the user's decision, and so is a place whose world-bible light isn't warm flame (the Hollow Choir's grey shafts).
- **Key and environment belong to the whole level.** Rebuilding one room of a level relights the others too, so photograph those as well.

## 5. Register it, and test

| For a new level | Where |
|---|---|
| Name it `scenes/world/Level<N>.tscn` with its `.gd` | CI's stale-navmesh check only watches `Level*.tscn`, the crypt room and the trial |
| Navmesh | a line in `LEVELS` in `scripts/tools/bake_navmeshes.gd` |
| Critical path (waypoints on the floor) | `tests/critical_paths/<level>.json` |
| Layout tests | copy `tests/unit/test_level1_kit.gd`, and change its paths, room rectangles and counts |
| A walk, and a fight if there is one | `tests/scenarios/<name>.json`, like `crypt_room_walk.json` and `crypt_room_fight.json` |
| Photo spots | an entry in `ROOMS` in `scripts/scripted_props/shots.gd` |
| The way in | `GameManager.change_scene()` from the level before, as in `Level1.gd` |

**A room added to Level 1** goes into `ROOMS` or `CORRIDORS` in `test_level1_kit.gd`, and into its photo spots. Add a waypoint only if the critical path goes through it.

From the repo root, with `G=/Applications/Godot.app/Contents/MacOS/Godot`, after **any** change to floors, walls, props or collision:

```
$G --headless --path . --import                                                    # once in a fresh worktree
$G --headless --path . -s res://scripts/tools/bake_navmeshes.gd                    # writes *_navmesh.tres; commit them, never edit them
$G --headless --path . -s res://scripts/tools/check_path_clearance.gd -- --strict  # every segment PASS
$G --headless --path . -s res://tests/test_enemy_pathfinding.gd                    # Levels 1 and 2: enemies find a path on the bake
tests/run.sh -a res://tests/unit/test_level1_kit.gd                                # then tests/run.sh for everything
scripts/review/run_scenario.sh tests/scenarios/*.json                              # each run twice, compared, scored
python3 scripts/scripted_props/check.py --rebuild                                  # if you made or changed a piece
```

A replay value that moved needs a reason in the PR before its `baseline` is updated.

## 6. Measure and photograph

Mac only, in a window. Run each through the time limit: put `scripts/tools/godot_timeout.sh GODOT_TIMEOUT_CAPTURE 600 "<label>"` in front. Make the output folder first.

```
Q="scripts/tools/quiet_godot.sh $G --path ."      # in zsh, run it as ${=Q}
$Q res://scripts/review/level_luminance.tscn -- --path tests/critical_paths/level1.json --out <dir> --shots 1
$Q --resolution 640x360 res://scripts/scripted_props/shots.tscn -- --room level1 --out <dir>/after.png
$Q --resolution 640x360 res://scripts/scripted_props/shots.tscn -- --time res://scenes/world/Level1.tscn
```

- **`level_luminance`** prints the floor's brightness and the player's and enemies' contrast at each waypoint. Compare with `lvl_floor_luminance_min` and `read_char_contrast_min`. Level 1's exit door misses the contrast target (1.04); that's known (`docs/backlog/decide-crypt-lighting.md`).
- **`--room`** photographs every spot in `ROOMS` through the player's own camera. Run it with the same spots before and after, so each pair matches.
- **`--time`** gives the frame time at the spawn, looking four ways. It varies between runs, so take two of each and compare them on the same machine.
- **Look at every photo yourself** before showing any. Look for: gaps against black at the top of walls, slits of light between blocks, repeated faces, floating props or candles, a camera pushed overhead, and anything that isn't from the set. Fix it, at most three rounds, then stop and report.

## 7. The user's check

A new or rebuilt level always gets both, before the merge:

1. **A photo page,** before against after at the same spots, or the new room against the crypt room (asset-pipeline skill → The human check).
2. **A build to play** (playtest-branch skill). `--play` starts in Level 1. For any other scene, open the copy with `--no-launch`, then run `/Applications/Godot.app/Contents/MacOS/Godot --path ../project-whiskeyjack-review res://scenes/world/<scene>.tscn`. Photos can't show the camera, pace or feel.

A small change made of approved pieces (one more prop, a moved crate) needs neither if the checks and your own look pass.

Afterwards, update the "current" values in the design bible's §9 table for what you measured.
