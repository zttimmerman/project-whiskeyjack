---
id: keeper-posture
title: "Give Keeper Idrenna an old woman's posture"
status: in-progress
kind: asset
targets: []
after: [keeper-idrenna-character]
phase: C
branch: asset/keeper-posture
pr: null
updated: 2026-12-29
---
## Goal

Idrenna stands like an old barrow-keeper, not an athlete. The user, approving her on 2026-12-29: she should look "less athletic/straight spined". It comes before `spike-garment-two-ways`, because both garments are fitted to this stance.

## Scope

- A rounded upper back, head carried forward, a narrower stance and softer knees, in both of her clips (`idle` and `walk`). Subtle enough to read as age, not injury.
- First compare the idles already in the two Quaternius packs. Then, if none fits, a deterministic pose offset applied when the library is built, set per character in `scripts/tools/build_animation_library.gd`. No hand keyframes, and no other character's clips change.
- Feet stay planted, and folded arms don't sink into her body.

## Acceptance

- Judged motion review passes for both clips, and the clothes still pass `outfit_stretch_p99_ratio`
- `line_soldier` and both levies keep their clips byte for byte
- Before and after photos from `scripts/review/npc_photos.tscn`, at the same cameras

## Serves

`spike-garment-two-ways`, and any later old or tired character.
