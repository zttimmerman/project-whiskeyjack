---
id: level1-crypt-rebuild
title: "Rebuild Level 1 with the scripted crypt set"
status: done
kind: feature
targets: [lvl_interior_ceiling, lvl_bare_wall_run_max, lvl_floor_luminance_min]
after: [judge-scripted-crypt-set]
phase: C
branch: feature/level1-crypt-rebuild
pr: 81
updated: 2026-12-29
---
## Goal

Level 1 looks like the crypt room the user approved, with no KayKit in view. The user approved replacing the shipped level's pieces (2026-12-28).

## Scope

- Swap Level 1's walls, floors, pillars, doorways, stairs, crates, barrels and lights for the `crypt_*` set. Keep the layout, routes, encounters, pickups, triggers and node names that scripts and scenarios use.
- **Ceiling:** a scripted ceiling piece family. The camera must still work under it.
- **Variety:** barrels, crates and pillars that read as different from each other; lit candles.
- **Lighting:** keep the room's torchlit mood and meet the floor target. The player should stand out from what's behind him. Use level-side levers only; the fill light and the player belong to `shared-body-production`.
- Avoid spaces tight enough to force the camera overhead.
- Re-bake the navmesh. Update replay baselines only for reasons the PR explains.
- `scenes/world/crypt/CryptRoom.tscn` stays as the reference room. Level 2 isn't touched.

## Acceptance

- No KayKit piece in Level 1; `lvl_interior_ceiling` met; `lvl_bare_wall_run_max` at most 8 m
- Pieces pass `check.py --rebuild` and validate; every replay, clearance and navmesh check passes
- Floor luminance and player contrast measured at every waypoint, before and after
- Frame time at 1920x1080 no worse than today's worst reading
- Before and after photos from the gameplay camera at the same spots. **The PR stays unmerged until the user has seen them.**

## Serves

`kit-replacement`, `lvl_interior_ceiling`, `lvl_bare_wall_run_max`, `lvl_floor_luminance_min`.

## Outcome

Merged in PR #81 on 2026-12-29, after the user played it with the new player. Every space is roofed and no KayKit piece is left. The light was then dimmed (`decide-crypt-lighting`). The weapon rack, potion and capsule NPC are still to replace (`level1-leftover-props`, `keeper-idrenna-character`).
