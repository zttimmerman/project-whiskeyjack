---
id: level1-leftover-props
title: "Replace Level 1's weapon rack and placeholder Keeper"
status: proposed
kind: asset
targets: []
after: [level1-crypt-rebuild]
phase: C
branch: null
pr: null
updated: 2026-12-28
---
## Goal

Nothing in Level 1 looks out of place beside the crypt set.

## Scope

- **Weapon rack:** `prop_weapon_rack.glb` predates the pipeline. It has no brief, manifest or recorded source, and its flat orange wood stands out. Script a crypt one.
- **The NPC in the start room** is still a plain grey capsule. It needs a character, probably on the shared base body.

## Acceptance

- The rack passes the scripted checks and sits in the exit room; the NPC is a rigged character with an idle clip

## Serves

`kit-replacement`.
