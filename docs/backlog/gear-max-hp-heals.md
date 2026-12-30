---
id: gear-max-hp-heals
title: "Swapping gear that adds health must not heal"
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

`Inventory._apply_modifier` adds `max_hp` to current health on equipping and leaves current health alone on unequipping. So taking such a piece off and on heals for free, and leaves him above his maximum (120 of 100). No item adds health today, and `inventory-menu` makes swapping two key presses.

## Scope

- One rule for both ways, for example: unequipping caps current health at the new maximum, and equipping never adds current health
- `test_unequip_reverses_every_modifier` pins today's behaviour, so it changes with it. The menu's preview follows by itself

## Acceptance

- Test first: any number of swaps never raises current health, and it never exceeds the maximum

## Serves

Gear (design bible §6). Do it before the first item with `max_hp`.
