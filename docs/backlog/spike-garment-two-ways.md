---
id: spike-garment-two-ways
title: "Spike: one long garment, by script and by live Blender"
status: in-progress
kind: spike
targets: []
after: [keeper-idrenna-character, spike-helmet-two-ways, keeper-posture]
phase: C
branch: asset/keeper-robe
pr: null
updated: 2026-12-29
---
## Goal

Find out whether AI tooling can grow the wardrobe beyond the two free outfits, before every NPC looks related. Approved by the user on 2026-12-29.

## Scope

- The garment should suit who she is, an old Hessane barrow-keeper, and hide the trousers and wide stance (the user, 2026-12-29).
- One shawl or robe for Idrenna, from one brief, fitted to her body.
- **Route 1:** a headless script. **Route 2:** Claude live in Blender, then written down as a script. A fresh agent each, same brief and time limit, neither sees the other's work.
- Look for a free CC0 garment first and photograph it as the baseline.
- No paid calls. If neither is good enough, ask the user before trying a Tripo garment.

## The brief both routes get

A long, heavy wool over-robe for an old barrow-keeper, worn over her tunic. It's one sleeveless garment, from the shoulders to mid-shin, tied at the waist with cord. A short shoulder layer closes the gap at the back of her neck under the hood, and stops above her folded arms (y 1.34) or lies over them. It hangs heavy and a little uneven, with a frayed, mud-dark hem and one or two patches. Peat Black and Barrow Oak, no metal, no amber.

- It hides her trousers and narrow hips from every side; boots and hands still show.
- Fits her two clips after `keeper-posture` (measurements in that item's Outcome). Nothing pokes through in `idle` or `walk`.
- The whole character stays within the budget and one albedo. Parts it covers may be dropped.
- 45 minutes at most. Stop at three rounds of the same fault.
- Photos from `scripts/review/npc_photos.tscn` with its cameras unchanged, so the two sets match.

## Acceptance

- Both pass `outfit_stretch_p99_ratio` in her idle and a walk, or the report says why not
- Time, tokens and rounds recorded
- The user picks from unlabelled photos; the winner goes into the asset-pipeline skill

## Serves

The wardrobe for NPCs and human enemies; `player-gambeson-skirt`.

## Outcome

Both worked, for free, and the user chose from an unlabelled page on 2026-12-29: https://claude.ai/artifact/Wq2Bx8CXiERD8rJ2Fyc7yy

| | A: script (`spike/garment-a`, 2646dd8) | B: live (`spike/garment-b`) |
|---|---|---|
| Time | about 30 min | about 28 min |
| Rounds | 9 photo rounds | 9 live looks and 6 game-light builds |
| Tokens | 310,000 | 300,000 |
| Triangles, garment | 5,663 | 5,060 |
| Stretch against the artist's, idle / walk (limit 1.15) | 0.89 / 0.89 | 1.04 / 1.06 |

- **The user's pick:** A's design (they like the patches), with B's folds, which they judged technically better. They want new clothes started live, and a kit for making and improving versions of basic clothing.
- **What made B's folds:** Blender's cloth simulation on the hanging skirt only. A's are mostly painted. Simulating the shoulder layer crumpled it; laying it geometrically worked.
- **What the kit reuses from A:** measuring the posed body, body-to-thigh weights, pushing clear of every clip frame, cords, patches, and dropping covered parts. Move cloth only straight outwards: pushing along surface normals crumpled it.
- **Known limit:** the skirt follows bones, so a long hem looks stiff over a lifting heel.

Set this to done with the PR that carries it (`keeper-robe`). Next: `keeper-robe`, then `clothing-kit`.
