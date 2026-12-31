---
id: gear-to-ship
title: "Put the swappable gear in the game"
status: in-review
kind: feature
targets: []
after: [decide-gear-slots, inventory-menu]
phase: C
branch: feature/gear-to-ship
pr: 115
updated: 2026-12-30
---
## Goal

Equipping a piece in the inventory shows it on the hero, with the method from `docs/trials/swappable-gear.md`.

## Scope

- Move the builder out of `scripts/tools/trials/gear/` into the asset pipeline, with a brief and a manifest per piece
- The slots the user picks in `Inventory.gd`, an armour item's slot in `Item.gd`, the rules in one place, and old saves still loading
- `Player.gd` wears the joined surface; the hero starts in the gambeson and greaves
- Fix both misses first: the tunic's stretch in the dodge, and the look into the gambeson's collar (line it, or show his neck there)
- The smaller flaws listed in the trial: rivets, the elbow seam, the band over the trousers

## Acceptance

- Tests first for the slots, the rules and the save
- Every allowed pair that touches passes the stretch limit and clips no more than today's hero
- One hero costs no more to draw than today's
- The user sees it on a photo page, then plays it once

## Serves

`inventory-menu`, `helmets-to-ship`, `player-gambeson-skirt`, loot and traders.

## Outcome

- Six slots and six pieces are in the game (PR #115). `gear.py check` measures all four full outfits
- The tunic's stretch in the dodge passes: 1.12 times the artist's, limit 1.15
- The gambeson's collar is clean, with a slimmer neck inside it (`gambeson-collar`). 12 clipping numbers stay slightly over today's hero, 11 of them the gambeson's, in `data/gear/pending.json`
- The tunic's sleeve tabs, which swung out as he rolled, are off
- One hero costs 0.29 ms of render CPU, as the one-mesh hero does; a change of clothes takes 2.2 ms (`gear.py photos cost`)
- Flaws that show only when he's undressed: `bare-skin-seams`
