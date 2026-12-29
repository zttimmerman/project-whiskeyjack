---
id: level1-leftover-props
title: "Replace Level 1's weapon rack and red potion with scripted ones"
status: in-review
kind: asset
targets: []
after: [level1-crypt-rebuild]
phase: C
branch: asset/level1-leftover-props
pr: 87
updated: 2026-12-29
---
## Goal

Nothing in Level 1 looks out of place beside the crypt set.

## Scope

- **Weapon rack:** `prop_weapon_rack.glb` predates the pipeline. It has no brief, manifest or recorded source, and its flat orange wood stands out. Script a crypt one (approved by the user, 2026-12-29).
- The grey capsule NPC is its own item, `keeper-idrenna-character`.

- **Potion:** `scenes/items/ItemPickup.tscn` is bright red stacked cylinders, which the user called "very roblox" (2026-12-29). Script a small dark-glass bottle that still reads as a pickup. The scene's collision, script and group stay as they are.

## Acceptance

- The rack passes the scripted checks and sits in the exit room

## Serves

`kit-replacement`.

## Outcome

- **Rack:** `crypt_weapon_rack` (1,108 triangles): worn oak and iron with an axe and two boar spears, plus the shipped `crypt_sword` hung on its pegs. Same node, transform and collision; the navmesh didn't change. `prop_weapon_rack.glb` is deleted.
- **Potion:** `crypt_bottle` (918 triangles), 0.32 m tall where the old one was 0.49 m. Its glass, cork and wax are on a third shared atlas, `wares`.
- **Fix rounds:** one for the rack (weapon heads too small to read), two for the potion (cap, size and red; then its tag).
- **Left:** from about 15 m the bottle is a small dark shape, where the old one was a red beacon (`pickup-feedback`).
