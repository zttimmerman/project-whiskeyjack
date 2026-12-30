---
id: inventory-menu
title: "A full-screen inventory you can use by keys, that never acts on a mere look"
status: in-progress
kind: feature
targets: []
after: [talk-and-dialogue]
phase: gameplay-2
branch: feature/inventory-menu
pr: null
updated: 2026-12-30
---
## Goal

The user, 2026-12-30, on the inventory menu: it isn't full and it isn't usable. Selecting an item today equips or uses it at once (`InventoryUI._on_item_selected`), so clicking a potion to read about it drinks it. Nothing has keyboard focus when it opens, and what an item changes isn't shown.

## Scope

- **Looking and acting are separate:** moving over an item shows it; a named key or button equips, uses or drops it
- **Full screen:** the items by kind, the equipped slots, the player's stats, and what the selected item would change ("Attack 10 > 15")
- **Keys and mouse both do everything,** with the keys on screen
- **On the shared UI theme** from `talk-and-dialogue`
- Slots are read from `Inventory.equipment`, not written into the menu, so `spike-swappable-gear` can add some

## Acceptance

- Tests first: selecting never changes the stats or the inventory; equip, unequip, use and drop do what they say; the comparison is right for a filled and an empty slot
- It opens with an item selected, works with an empty inventory and with a full one, and closes back to the game with the mouse captured
- The user sees it on a photo page, then plays it once

## Serves

Gear that matters (design bible, "Gear"); `spike-swappable-gear`.
