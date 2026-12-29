---
id: keeper-robe
title: "Finish Keeper Idrenna's robe: A's design with B's folds"
status: in-review
kind: asset
targets: []
after: [spike-garment-two-ways, shared-body-people]
phase: C
branch: asset/keeper-robe
pr: 96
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

## Outcome

Built by script from the live shape, at 14,766 of 15,000 triangles (robe 5,299, wool sleeves 924). Stretch is 0.88 of the artist's in idle and 0.89 in the walk (limit 1.15). Photos: `.replay-out/robe/`.

| Asked for | Now |
|---|---|
| B's folds in A's design | Simulated folds 5.4 cm deep, a narrower bell, square patches |
| Muscular arms | Loose wool sleeves, 10.4 cm across at the widest, with a stitched cuff |
| Dark slivers and a dark patch | Not shadows or holes: normals from the crumpled rest pose. Clothes now carry the normals of the pose they're fitted in |
| Hem kicking up in the walk | Rises 10.6 cm behind her, measured the same way as A (15.9) and B (17.0) |
| Sleeve through the cape, 9 cm | A false alarm in idle: the forearm is folded in front. Real in the walk; halved, up to 2.8 cm left (`cape-over-hanging-arms`) |
| Cape and hood one colour | The cape is lighter and browner |

- **For `clothing-kit`:** `cloth.py` is general already (the steps are listed at its top); `wool_sleeves.py` fits either body. In `keeper_robe.py`, `chest`, `lay_cape` and `cord` are still this robe's.
