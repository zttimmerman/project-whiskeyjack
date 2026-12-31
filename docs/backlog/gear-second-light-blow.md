---
id: gear-second-light-blow
title: "Measure the hero's clothes in his second light blow"
status: proposed
kind: tooling
targets: []
after: []
phase: gameplay-2
branch: null
pr: null
updated: 2026-12-30
---
## Goal

Clothes the hero can take off are measured in every swing he makes.

## Scope

- his body and gear briefs list `attack_light` and `attack_heavy`, the pack's whole `Sword_Regular_A` and `C`. His second light blow is `Sword_Regular_B` (`attack_cut_2`), which nothing measures
- add it to the briefs, rebuild the gear, and fix or record any new gaps

## Acceptance

- `scripts/gear/gear.py check` covers `attack_cut_2`

## Serves

Found in `player-attack-clips`.
