---
id: gear-second-light-blow
title: "Measure the hero's clothes in his second light blow and his heavy"
status: proposed
kind: chore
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

- his body and gear briefs list `attack_light` and `attack_heavy`, the pack's whole `Sword_Regular_A` and `C`. His second light blow is `Sword_Regular_B` (`attack_cut_2`), which nothing measures. Nor is his heavy since `heavy-charge`: `attack_cleave` is the end of `Sword_Heavy_Combo`, with his arm straight up, and he can hold it. Nor are the poses he blocks in (`guard_shield`, `guard_blade`, `guard_fists`, laid over his legs by `GuardPose`), which looked clean in photos
- add both to the briefs, rebuild the gear, and fix or record any new gaps

## Acceptance

- `scripts/gear/gear.py check` covers `attack_cut_2` and `attack_cleave`

## Serves

Found in `player-attack-clips`.
