---
id: shared-body-production
title: "Build the shared body and a first artist-made outfit as pipeline assets"
status: proposed
kind: asset
targets: []
after: [decide-shared-body, decide-shared-body-triangles]
phase: C
branch: null
pr: null
updated: 2026-12-23
---
## Goal

Turn the trial's character 1 into a shippable player through the asset pipeline, with the parts reusable for NPCs.

## Scope

- Move the lock skeleton, the body refit, hidden-face removal and atlas baking from the trial scripts into the pipeline, with a brief
- Fix the trial's defects: the sleeve through the vest at the right armhole, the collar's stretch and teal sliver, teal reading green under the fill light
- Make rebuilds repeatable (character 2 changed slightly between two runs) and strict about skin through clothing

## Acceptance

- Passes every pipeline stage, the judge and the motion review
- p99 stretch within 15% of the artist's weights in all 6 clips
- The user approves it in play

## Serves

`player-model-rework`, later NPCs and human enemies.
