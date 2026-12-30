---
id: belt-for-villagers
title: "Give villagers the belt as its own piece"
status: proposed
kind: chore
targets: []
after: [spike-swappable-gear]
phase: C
branch: null
pr: null
updated: 2026-12-30
---
## Goal

One belt for the hero and the villagers, so pouches and herbs hang from it and `clothes.belt_off` can go.

## Scope

- `belt` in `catalog.PARTS`, split from the loose tunic; the tunics lose theirs and sit on the belt line (`BeltLine` in `scripts/tools/trials/gear/build_gear.py`)
- `belt` in every tunic brief except those with a bib apron; delete `clothes.belt_off`
- The women's belt line, which the trial didn't try

## Acceptance

- Every shipped character is rebuilt, and each changed one is looked at in the game's light
- Aprons look as they do now

## Serves

`clothing-kit`, `gear-to-ship`.
