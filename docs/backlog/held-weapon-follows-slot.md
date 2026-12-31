---
id: held-weapon-follows-slot
title: "What he holds and wears is what the slots say"
status: in-progress
kind: feature
targets: []
after: [spike-swappable-gear]
phase: gameplay-2
branch: feature/held-weapon-follows-slot
pr: null
updated: 2026-12-30
---
## Goal

`inventory-menu` shows the hero beside his slots, and they disagree: he always holds the levy blade, even with an empty weapon slot or another weapon in it (`Player.held_props` is fixed in the scene). And the Elder's Shield still goes to the chest slot, where it shows the gambeson as a stand-in (`gear-to-ship`). It needs an off-hand slot in `data/gear/slots.json`.

## Scope

- A weapon names its model, as armour names its piece (`Item.gear`)
- An off-hand slot for the shield (old saves still load: they store slot and id)
- `held_props` follows the weapon slot, and a dropped item shows its own model instead of one per kind (`DroppedItem.tscn`: a sword, a bottle or a small case)
- Whether the first sword starts equipped (design bible, "Gear": most players fight at base attack)

## Acceptance

- Tests first: equipping changes what he holds, in the game and in the menu's picture; unequipping empties the hand

## Serves

Design bible §6: "equipping must be visible and matter".
