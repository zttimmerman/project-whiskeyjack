---
id: keeper-idrenna-character
title: "Replace the grey capsule in Level 1 with Keeper Idrenna"
status: in-progress
kind: asset
targets: []
after: [shared-body-production, level1-crypt-rebuild]
phase: C
branch: asset/keeper-idrenna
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

## Outcome

Built 2026-12-29 as `keeper_idrenna` (14,769 triangles, one 1024 px albedo), free. She's in `scenes/npcs/NPC.tscn` at 95% size, arms folded. Level 1's scene file didn't change.

| | First character (`line_soldier`) | Idrenna |
|---|---|---|
| Time to the final mesh | not logged. Commits: 44 min for the trial (plan to write-up), 50 min for production (branch to code) | 34 min, including reading, waits for other builds, and judging |
| Code in `scripts/shared_body/` | 1,261 lines | about 230 added |
| Fix rounds | 3 in the trial, production not logged | 6 (7 builds photographed): 3 from my own look, 3 after the judge. The tunic colour took 3 of them |
| Build time | about a minute | 45 s |

- **Checks:** the judge passed the final mesh and both clips. It escalated twice before that: leftover buckles and sleeve straps, then a tunic far darker than Barrow Oak. Clothes stretch 1.04 (idle) and 1.01 (walk) times the artist's, limit 1.15. Two forced builds are identical, and `line_soldier.glb` is unchanged byte for byte.
- **For an enemy on this route:** a man needs only a brief and dyes. The female body and the ageing were most of the new code. The limit is clothes: the free packs hold two outfits per body, so the look depends on `spike-garment-two-ways` or scripted armour.

**For `spike-garment-two-ways`:** build on `assets/shared_body/female_skeleton.glb` over `f_loose_tunic`.
- A shawl rests on `spine_03` and the two `clavicle` bones, with the upper arms taking over past the shoulder. Its neck edge goes under the hood's lower rim (about 1.47 m), and it should cover the gap at the back of the neck.
- A robe hangs from `pelvis` at the belt (1.03 to 1.12 m), its hem graded onto the thighs.
- Measure it in both clips of `keeper_library.tres`. `idle` folds the arms, which is hard on a shawl; judge that before blaming the garment.
- New parts go in `catalog.py` and `measure.LAYERS`. She's at 14,769 of 15,000 triangles, but covered faces are dropped and `keep` shares out the rest.

Follow-ups: `npc-faces-player`, `keeper-lantern`, `shared-body-male-vertex-colours`.
