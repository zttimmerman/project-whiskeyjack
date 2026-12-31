---
id: inventory-mouse
title: "The inventory works as well by mouse as by keys"
status: in-progress
kind: feature
targets: []
after: [inventory-at-scale, gear-to-ship]
phase: gameplay-2
branch: feature/inventory-mouse
pr: null
updated: 2026-12-30
---
## Goal

The user, 2026-12-30, after playing `inventory-at-scale`: "we should make inventory both keyboard and mouse friendly, its more just the former now. Should we be able to drag inventory items to their slots, as that feels intuitive? And should we allow double clicking an item to equip it without relying on just keys?" Both: yes.

## Scope

- **Double-click** an item for its main action, and a filled slot to take it off
- **Drag** an item to its slot or onto the hero to put it on, and from a slot to the pack to take it off. The slot it fits lights up, the others dim, and a refused drop says why
- One click still only looks. Pointing at a row lights it and leaves the mark. The wheel scrolls, and the key caps beside the kinds are buttons
- What the keys do doesn't change, and the rules stay in `Inventory` and `InventoryActions`

## Acceptance

- Tests first, by real mouse events at 1280x720 and 1920x1080
- Photos: mid-drag, a refused drop, pointing at a row

## Serves

`inventory-at-scale`, loot and traders.

## Outcome

- Everything in the scope works, tested by real mouse events in both window sizes. What the keys do is unchanged, except that they wait while something is dragged, and Escape then lets go instead of closing
- **Dropping into the world by dragging is left out.** The two halves fill the screen, so all that's outside them is a rim of 6 pixels, where it would only happen by accident. X and the Drop button stay
- **The hints don't switch with the device.** The keys on the buttons are clickable anyway, and one line at the foot of the pack says what the mouse can do
- An item that isn't worn is refused with the reason, also over the hero: a potion is drunk by a double-click, not by dragging it onto him
