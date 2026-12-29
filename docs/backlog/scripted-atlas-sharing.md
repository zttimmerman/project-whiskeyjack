---
id: scripted-atlas-sharing
title: "Share one imported atlas between the scripted pieces"
status: proposed
kind: chore
targets: []
after: [judge-scripted-crypt-set]
phase: C
branch: null
pr: null
updated: 2026-12-23
---
## Goal

One copy of each scripted atlas in the game, not one per piece.

## Scope

Every scripted GLB embeds its atlas, and Godot extracts a PNG per GLB, so the 32 crypt pieces import 32 copies of two 256 px images. Point their materials at `assets/atlases/scripted/` instead. The KayKit pieces have the same duplication.

## Acceptance

- The pieces of one atlas share one texture resource, and validate still passes.
- Texture memory in the crypt room is measured before and after.

## Serves

`kit-replacement`.
