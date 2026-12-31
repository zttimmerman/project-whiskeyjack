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

## Decided (the user, 2026-12-30)

- Layout B: the details beside a full-height list, looking like a different thing from the list
- Slots as pictures round the hero, the name on pointing at one
- Plain key hints: "What he wears" said nothing

## Outcome

- Any item is marked within 6 key presses among 60 (3.8 on average) and 10 among 200 (5.6): `test_any_item_is_found_within_a_few_presses` marks every one of them by real keys. The targets, set first, were 6 and 12; pages of 8 rows missed the first by one, pages of 7 meet it
- 16 rows in view with 60 items (the rough layout had 13), and the hero's picture no smaller
- The rough layout failed eight menu tests. Seven expected the old order or the old slot click; one was a real fault: long details squeezed to one line. The plate now holds the fullest item with a name of 30 characters and a description of 120, and a test keeps the game's items to that
- The new-item dot isn't saved: it lasts until the menu closes or the game is left
- Capacity stays 20. Recommended when loot arrives: 60, which this list was measured for
