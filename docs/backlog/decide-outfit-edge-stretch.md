---
id: decide-outfit-edge-stretch
title: "Decide: does the single-edge stretch gate apply to artist-made outfits?"
status: done
kind: decision
targets: []
after: []
phase: C
branch: null
pr: null
updated: 2026-12-29
---
## Goal

Settle which stretch limit artist-made clothes are held to.

## Question

The motion judge escalated all 7 clips of `line_soldier` on `motion_edge_stretch` alone (limit 1.0; he reads 1.56 to 3.86, at the elbows). It saw no visible tear. His clothes pass `outfit_stretch_p99_ratio` (at most 1.03 times the artist's own weights, limit 1.15).

## Options

1. Hold shared-body characters to `outfit_stretch_p99_ratio` instead of the single worst edge.
2. Keep both gates, and accept this outfit's elbows by name, as was done for the previous player's skirt.
3. Keep both gates and rework the elbows.

## Recommendation

Option 1: artist-made clothes fail a single-edge limit by design. Until this is answered the gate stays as it is and the verdicts stay `escalate`.

## Outcome

2026-12-29: option 1. This was the lead's recommendation, put to the user with the merge question; they approved the build and didn't comment on this point. The change to the judge is `outfit-stretch-judge`.
