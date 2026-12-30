---
id: inventory-at-scale
title: "An inventory split into the pack and the man, that finds things fast among many"
status: in-progress
kind: feature
targets: []
after: [inventory-menu]
phase: gameplay-2
branch: feature/inventory-at-scale
pr: null
updated: 2026-12-30
---
## Goal

The user, 2026-12-30, after playing `inventory-menu`:

> We still need a better separation between what's equipped/character model, on the right, with inventory, on the left. And over time this inventory won't scale well; imagine holding a bunch of potions, swords, etc. The subcategories help with sorting, but not with finding stuff quickly. I don't necessarily want a hyper tabbed system like Skyrim, where you can easily compare inventory with equipped and you have a bunch of cross tabs to get to what you want.

## Scope

- **Two halves with a real divide.** Left: the pack, with the marked item's card and the worn item beside it. Right: the man, larger, his slots around him by body part, his stats beneath
- **One list, narrowed, never pages:** a short filter row (All, Weapons, Armour, Supplies, Keys), one key each way, opening on All
- **Start from the slot:** choosing a slot narrows the list to what fits it, best first, and the filter row says so
- **Rows tell before they're marked:** better or worse than what's worn (by sign, not colour alone), a count, and a dot for things picked up since he last looked
- Left and right move between the halves. Keys alone and mouse alone do everything, and looking never acts
- Capacity stays 20 in the game

## Acceptance

- Two rough layouts in the real menu with 60 items, at 1920x1080 and 1280x720; the user picks one
- Tests first: what a filter or a slot shows and in what order, the marks, the dot, both halves by keys and by mouse
- A tested target for the key presses from opening the menu to marking any item among 60
- It works with 200 items and isn't bare with the two he starts with; an old save still loads

## Serves

Gear that matters (design bible, "Gear"); `spike-swappable-gear`, `held-weapon-follows-slot`, loot and traders.
