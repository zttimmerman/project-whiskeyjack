---
id: level1-leftover-props
title: "Replace Level 1's weapon rack and red potion with scripted ones"
status: ready
kind: asset
targets: []
after: [level1-crypt-rebuild]
phase: C
branch: null
pr: null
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
