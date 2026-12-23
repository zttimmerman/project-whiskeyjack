---
id: scripted-crypt-set
title: "Build one full scripted crypt set to replace KayKit in a room"
status: proposed
kind: asset
targets: []
after: [decide-scripted-clutter]
phase: C
branch: null
pr: null
updated: 2026-12-23
---
## Goal

A crypt room with no KayKit in view, built from seeded generators, to show the approach holds for a whole set.

## Scope

- Move the helper, atlas and checks out of the trial folder.
- Generators for floor, pillar, doorway, half wall, stairs and barrel, on the kit's 4 m grid.
- At least four plain wall seeds, so a niche doesn't repeat in one view.
- An animated flame for the brazier.
- Wire the assets into the pipeline's briefs, manifests and validate stage.

## Acceptance

- Every piece passes the numeric checks and rebuilds byte for byte, within three fix rounds.
- One room shown to the user in Level 1's lighting, with tokens recorded per piece.

## Serves

`kit-replacement`, `phase-c-cc0-kits`.
