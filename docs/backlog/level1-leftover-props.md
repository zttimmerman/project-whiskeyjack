---
id: level1-leftover-props
title: "Replace Level 1's weapon rack with a scripted one"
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

## Acceptance

- The rack passes the scripted checks and sits in the exit room

## Serves

`kit-replacement`.
