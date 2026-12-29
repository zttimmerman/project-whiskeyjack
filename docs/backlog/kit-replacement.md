---
id: kit-replacement
title: "Replace the KayKit pieces with brush shells and a kit closer to the chosen look"
status: proposed
kind: feature
targets: []
after: [art-rules-b2]
phase: C
branch: null
pr: null
updated: 2026-12-28
---
## Goal

Move away from KayKit's toy-like style (user, 2026-10-02): the crypt brush room sits with the smoothed player better than the KayKit room (`docs/trials/look-dev.md`).

## Scope

- Research CC0 kits closer to the chosen look (dark-fantasy, PS2-era stylised), or rely on func_godot brush shells with Material Maker tileables plus fewer, better props
- Rebuilding Level 1 without KayKit is a wholesale level change: **ask the user before replacing the shipped level**

## Acceptance

- A kit or brush-first plan the user approves from a comparison render

## Serves

`lvl_dressing_density`, the art direction.

**Update 2026-12-28:** the user chose the scripted crypt set over another kit. Level 1 is `level1-crypt-rebuild`; Level 2 follows once the user has seen it.
