---
id: speed-stat-does-nothing
title: "Make the player's speed stat do something, or remove it"
status: proposed
kind: fix
targets: []
after: []
phase: gameplay-2
branch: null
pr: null
updated: 2026-12-30
---
## Goal

`CharacterStats.speed` moves enemies, but the player moves at `Player.move_speed`, so gear that adds speed would do nothing. `inventory-menu` leaves speed off the screen for that reason.

## Scope

- Decide: gear can change the player's speed (camera and encounter targets are measured at 5 m/s), or it can't and the modifier goes
- If it can, add speed to `InventoryUI.STATS` and the stat list

## Acceptance

- Test first, for whichever rule is chosen

## Serves

Gear (design bible §6).
