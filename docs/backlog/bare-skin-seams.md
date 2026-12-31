---
id: bare-skin-seams
title: "Tidy the hero's bare skin: the elbows, the shorts and the trouser hem"
status: proposed
kind: asset
targets: []
after: [gear-to-ship]
phase: later
branch: null
pr: null
updated: 2026-12-30
---
## Goal

Small flaws of his skin (`gear-to-ship`). The first three show only when the player takes clothes off:

- a faint row of red marks round each elbow with a bare chest. Two rounds (moving the seam, fading the pack's painted shade) made it fainter; what's left is probably the shading `skins.ground` adds where the two arm meshes meet
- a ragged edge at the back of his shorts
- a ragged trouser hem over bare calves. Hanging the hem looser fixes it and pushes the trousers through the low boots, so it needs another way
- in the gambeson, a dark pinhole at his nape in the middle of the dodge, from close above: the slim neck ends a little higher behind than the one-mesh hero's

## Scope

`scripts/gear/build_gear.py` first. An edit in `scripts/shared_body/` means rebuilding the villagers too.

## Acceptance

- Photos of the `bare` set (`gear.py photos bare`) with none of the first three, and `collar` with no pinhole
- `gear.py check` no worse in any outfit

## Serves

The hero's look in the menu and in play when he's undressed.
