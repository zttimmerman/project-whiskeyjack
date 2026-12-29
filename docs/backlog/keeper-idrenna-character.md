---
id: keeper-idrenna-character
title: "Replace the grey capsule in Level 1 with Keeper Idrenna"
status: ready
kind: asset
targets: []
after: [shared-body-production, level1-crypt-rebuild]
phase: C
branch: null
pr: null
updated: 2026-12-29
---
## Goal

Idrenna is a real character, made the same way as the player and clearly not the player. Approved by the user on 2026-12-29: the shared body, with different facial features, hair and clothes.

## Scope

- **Body:** she's a woman (`docs/world/07-mvp-slice.md`), and the shared-body route has only the male body so far. The CC0 packs in `.downloads/ubc` and `.downloads/mco` have a female one with the same bone names but different joint positions, so lock one female rest skeleton first, then add her parts to `scripts/shared_body/catalog.py`.
- **Look:** an older Hessane barrow-keeper: hood or shawl, worn layered cloth, a different face and hair from the player's. Colours from the art bible's Hessane row (Peat Black, Barrow Oak, a little Old Bone, Torch Amber accent). No armour.
- **In game:** an idle clip, and she replaces the capsule in `scenes/npcs/NPC.tscn` or a scene built on it. Dialogue and the quest are unchanged.
- **Record what the second character cost** against the first (time, fix rounds, new code). If it isn't much easier, stop and tell the user before making an enemy this way.

## Acceptance

- Passes the same checks as the player, and rebuilds byte for byte.
- At the gameplay camera's distance she can't be mistaken for the player.
- The user has seen photos of her beside the player before the merge.
- The asset-pipeline skill's shared-body section covers the female body.

## Serves

The shared-body direction (`docs/decisions.md`).
