---
id: player-gambeson-skirt
title: "Give the player concept A's knee-length gambeson"
status: proposed
kind: asset
targets: []
after: [shared-body-production, spike-swappable-gear]
phase: C
branch: null
pr: null
updated: 2026-12-28
---
## Goal

Concept A (`docs/trials/target-look.md`) wears a knee-length gambeson. The free packs have no such garment and scripted soft cloth failed in the trial, so the shipped player has a hip-length one with painted quilting.

## Scope

- find a CC0 long coat or tunic on a compatible skeleton, or a paid pack (the user's decision)
- flatten the mantle's sharp corner on the right shoulder, and keep the bracers off the elbow when the arm bends

## Acceptance

- passes the shared-body pipeline and stays inside `outfit_stretch_p99_ratio` in every clip

## Serves

`player-model-rework`; the target look.
