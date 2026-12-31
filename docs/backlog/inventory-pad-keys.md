---
id: inventory-pad-keys
title: "Work the whole inventory with a controller"
status: proposed
kind: feature
targets: []
after: [inventory-at-scale]
phase: gameplay-2
branch: null
pr: null
updated: 2026-12-30
---
## Goal

A controller has no button for the inventory's kinds (All, Weapons, Armour, Supplies, Keys): they share the camera's Q and E, and its shoulder buttons are the quest log and Drop. The hints on screen name keyboard keys only.

## Scope

- Buttons for the kinds, without one button on two actions (`test_input_bindings.gd`)
- Hints that follow the device last used (`scripts/ui/KeyNames.gd`), in every menu

## Acceptance

- Tests first: everything the keys do, by controller events

## Serves

`inventory-at-scale`, every menu
