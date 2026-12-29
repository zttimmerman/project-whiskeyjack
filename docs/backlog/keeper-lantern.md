---
id: keeper-lantern
title: "Give Keeper Idrenna a lamp"
status: proposed
kind: asset
targets: []
after: [keeper-idrenna-character, spike-garment-two-ways]
phase: C
branch: null
pr: null
updated: 2026-12-29
---
## Goal

Idrenna gets the Hessane accent. The art bible keeps Torch Amber for fire and lamps, so she wears none; a lamp would supply it, light her face in Level 1's dark start room, and say what she does.

## Scope

- A scripted lantern (clutter family), held through a `HeldLantern` wrapper on `hand_r` with a small `OmniLight3D`, or set down beside her.
- If held, her idle becomes UAL2's `Idle_Lantern_Loop`, already in the repo.

## Acceptance

- Her face reads at talking distance in the start room; the level's luminance targets still pass

## Serves

The Hessane row of the art bible's faction colours. Found in `keeper-idrenna-character`.
