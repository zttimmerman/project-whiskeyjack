---
id: keeper-robe
title: "Finish Keeper Idrenna's robe: A's design with B's folds"
status: ready
kind: asset
targets: []
after: [spike-garment-two-ways, shared-body-people]
phase: C
branch: asset/keeper-robe
pr: null
updated: 2026-12-29
---
## Goal

Idrenna wears the robe the user chose on 2026-12-29: A's design with B's folds, cleaned up.

## Scope

- Start from `spike/garment-a`: stitched patches, front seam, trimmed shoulder cape, tied cord, worn colouring.
- The skirt hangs in real folds, as in `spike/garment-b` (cloth simulation on the hanging part). Shape it live in Blender first (live-blender skill; tell the user), then commit it as a script.
- Fix what the user listed: slim her muscular arms, remove the dark slivers on the cape, smooth the back hem in the walk.
- Also: the sleeve poking through the robe that the motion review reports at 9 cm, and the cape blending into the hood at a distance.
- Keep the code in shape for `clothing-kit`: general cloth steps apart from this robe's numbers.

## Acceptance

- Passes budget, stretch, the motion review and the judge in both clips, and rebuilds byte for byte
- `line_soldier` is unchanged byte for byte
- The user approves photos beside A and B before the merge

## Serves

Idrenna, and `clothing-kit`.
