---
id: inventory-menu
title: "A full-screen inventory you can use by keys, that never acts on a mere look"
status: done
kind: feature
targets: []
after: [talk-and-dialogue]
phase: gameplay-2
branch: null
pr: 112
updated: 2026-12-30
---
## Goal

The user, 2026-12-30, on the first inventory menu: it wasn't full and it wasn't usable. Selecting an item equipped or used it at once, nothing had keyboard focus, and what an item changes wasn't shown.

## Outcome

PR #112, played and approved by the user on 2026-12-30: "overall much better than inventory version 1". Looking never acts, the comparison runs the real action on copies, dropped items lie in the world and are saved, and the HUD panel and pause menu are on iron and leather.

It left:
- `inventory-at-scale`: a clearer divide between the pack and the man, and finding things among many
- `held-weapon-follows-slot`: the hero always holds the levy blade (the user noticed it too)
- `quest-log-parchment`, `gear-max-hp-heals`, `speed-stat-does-nothing`
