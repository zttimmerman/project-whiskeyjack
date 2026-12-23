---
id: scripted-crypt-set
title: "Build one full scripted crypt set to replace KayKit in a room"
status: in-review
kind: asset
targets: []
after: [decide-scripted-clutter]
phase: C
branch: asset/scripted-crypt-set
pr: 79
updated: 2026-12-23
---
## Goal

A crypt room with no KayKit in view, built from seeded generators, to show the approach holds for a whole set.

## Scope

- Move the helper, atlas, checks and photo tool out of the trial folders: they are the standard route now.
- Generators for floor, pillar, doorway, half wall, stairs and barrel, on the kit's 4 m grid.
- **Walls:** at least four plain seeds plus separate niche walls, so no niche or crack repeats in one view.
- **The niche:** no cross. The levies were buried standing with their kit, rank upon rank (`docs/world/01-geography.md`, `05-bestiary.md`). Use that: a sealed upright slab, the Keepers' three stacked horizontal lines, bone charms, a jagged Levy Blade set point down without a crossguard.
- Softer stone outlines and less blotchy wood; a simple animated flame.
- A separate room scene under the level lighting standard, with collision, that the player can walk and fight in. Level 1 and Level 2 stay as they are until the user has seen the room.
- Fit the pieces into the pipeline's validate stage and provenance without a second parallel system.

## Acceptance

- Every piece passes the numeric checks and rebuilds byte for byte, within three fix rounds.
- No KayKit piece in view, and no visible repeat from the gameplay camera.
- Photos of the room and its new pieces go to the user, who judges the look before any shipped level changes. Tokens and elapsed time are recorded for the set.

## Serves

`kit-replacement`, `phase-c-cc0-kits`.

## Outcome

In review: 32 pieces and a walkable room, in `docs/trials/scripted-crypt-set.md`. Every piece passes the checks and rebuilds byte for byte within three fix rounds. About 40 minutes from worktree to pull request; tokens are the orchestrator's to record from the transcript. The look is the user's call (`judge-scripted-crypt-set`).
