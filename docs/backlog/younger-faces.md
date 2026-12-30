---
id: younger-faces
title: "Crisp young skin, the hero's new face, and noses that part the lookalikes"
status: in-progress
kind: feature
targets: []
after: [people-variety]
phase: C
branch: feature/younger-faces
pr: null
updated: 2026-12-29
---
## Goal

Young people look young without going back to playdoh. The user, 2026-12-29: the weathered look "suits characters 30 to 40+, but may be a tad too aggressive for the younger characters. How will the agents make the models look less playdoh-ey without making them too old?"

## Scope

1. **Split what makes skin real from what makes it old.** Real at any age: broken colour, blood in the cheeks, nose, ears and lips, freckles, pores, soft shadow where skin meets hair, hem, nostril and lid, a crisp lip and lid edge, grime. Old: nose-to-mouth lines, bags, cheek and temple hollows, blotches, sallow or grey skin, thin lips. The first stays at full strength; the second follows `age`, near zero at 20.
2. **Firmer planes if paint isn't enough:** a slightly crisper brow, nose, cheekbone and jaw in shape or normals. Not tried yet.
3. **`age` in years reads right.** The ploughman is 20, the shepherd about 20, the herb seller in her twenties, the alewife about 40.
4. **The hero** (`line_soldier`) gets the grounded face, on the younger side: mid twenties, light stubble, the same man. `line_soldier_detail` follows.
5. **Idrenna** stays as approved; build an unshipped comparison photo only.
6. **The carter's nose** is shorter (the user: "too long, probably need to shorten"), and the men's nose limits go back towards the survey's.
7. **Alewife and herb seller:** the user wants more than a wider or narrower face: "different noses or other differentiators". Give them clearly different noses, and mouths, lids or brows. The sameness check should ask for a difference in features, not only in outline.
8. **The miller:** a small nose change at most; the user isn't worried about him and the smith.

## Acceptance

- A fresh agent guesses each age from one photo to within about 7 years, and still matches 8 of 8
- Nobody young looks like playdoh beside their own clothes
- `keeper_idrenna` rebuilds byte for byte
- The user sees the hero and the eight on a photo page before the merge

## Serves

The player, every NPC and human enemy.
