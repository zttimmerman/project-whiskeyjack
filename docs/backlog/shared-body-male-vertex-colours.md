---
id: shared-body-male-vertex-colours
title: "Drop the stray vertex colours from the shared-body men"
status: proposed
kind: chore
targets: []
after: []
phase: C
branch: null
pr: null
updated: 2026-12-29
---
## Goal

`line_soldier.glb` ships two unused vertex-colour layers from the packs (157 KB), left by a loop in `meshkit.import_gltf` that skips entries as it deletes. On the female parts the same loop deleted the UVs, so they already use the fixed version.

## Scope

- Make `clean=True` the only path, rebuild `line_soldier` and `line_soldier_detail`, and check that positions, UVs, weights and texture are unchanged (they were when this was tried on 2026-12-29).

## Acceptance

- One import path; the player looks the same; the stretch numbers don't move

## Serves

Every later shared-body character. Found in `keeper-idrenna-character`, which had to keep the player's file byte for byte.
