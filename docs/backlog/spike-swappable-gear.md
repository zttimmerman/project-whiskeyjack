---
id: spike-swappable-gear
title: "Spike: the hero wears separate, swappable pieces of gear"
status: in-progress
kind: spike
targets: []
after: []
phase: C
branch: spike/swappable-gear
pr: null
updated: 2026-12-30
---
## Goal

Can the hero change clothes in the game without gaps or clipping, at a fair cost? The user, 2026-12-30: "things like tunics, pants, shoes, belts would be separate items".

Today `scripts/shared_body/build.py` joins a character into one mesh and drops every face the clothes hide, so nothing can be taken off. `Inventory.gd` has four slots: weapon, helmet, chest, boots.

## Decided (the user, 2026-12-30)

- **The hero's gear is swappable. Villagers stay one mesh,** built from the same pieces
- **It comes before any new gear for the hero** (`helmets-to-ship`, `player-gambeson-skirt`)

## Scope

- Two chest pieces and two pairs of boots on the hero, swapped at run time on one skeleton, each hiding only the skin under it
- Proposed slots: helmet, chest, legs, boots, gloves, belt, cloak. No shirts under armour
- **The belt as its own piece,** split from the tunic it's modelled into, for pouches and herbs. That also replaces `clothes.belt_off`, which deletes the tunic's belt under a bib apron
- Rules that keep combinations few (boots over trousers, one long garment at a time), and the clipping checks run on every allowed pair

## Acceptance

- All four combinations in idle, run, attacks and the dodge, with no gap and no clipping over the limits
- Draw calls, memory and frame time against today's one mesh
- A decision, with the cost per new piece of gear, and the slots the user picks

## Serves

`inventory-menu`, `helmets-to-ship`, `player-gambeson-skirt`, loot and traders.

## Outcome

Yes, with two misses to fix before it ships: `docs/trials/swappable-gear.md`. Joined into one surface at each change of clothes, he costs what today's mesh does; as separate pieces he costs six times the render time. The tunic misses the stretch limit in the dodge (1.22 against 1.15), and the gambeson clips more than today's hero. The slots are the user's: `decide-gear-slots`. Next: `gear-to-ship`, `belt-for-villagers`.
