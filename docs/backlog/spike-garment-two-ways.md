---
id: spike-garment-two-ways
title: "Spike: one long garment, by script and by live Blender"
status: in-progress
kind: spike
targets: []
after: [keeper-idrenna-character, spike-helmet-two-ways, keeper-posture]
phase: C
branch: null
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
