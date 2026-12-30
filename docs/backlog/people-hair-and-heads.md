---
id: people-hair-and-heads
title: "What still looks like a cartoon: hair, and a head only new geometry can change"
status: proposed
kind: spike
targets: []
after: [people-variety]
phase: C
branch: null
pr: null
updated: 2026-12-29
---
## Goal

After `people-variety`'s grounded skin, decide whether the rest of the cartoon look is worth fixing, and how.

## What's left (seen in its last photos)

- **Hair is solid lumps.** Locks are thick, smooth-edged shells, worst on the ploughman's quiff and the women's fringes. Paint sets the locks apart but can't thin them. Cropped and hooded people look best.
- **The young look older than they are.** The shadows that take the dough out of a face also age it: the ploughman, twenty, reads as thirty. `WORN` in `skin.py` trades one for the other.
- **Only another base head could change:** thick lids that all have one shape, a mouth without modelled corners, ears as simple cups, and the way brow, eye and nose meet. They have too few triangles to carry more, and shapes carried by position can't be finer than 8 mm.

**Taken out of this item (2026-12-29):** hair is `hair-kit`, young skin is `younger-faces`. What's left here is another base head.

## Scope

- Compare three ways on one man and one woman, free first: scripted hair cut from thinner strips; another CC0 head (MakeHuman's own, reduced and refitted to the skeleton); leave it
- Say what each does to the triangle budget, the clothes' collars and hoods, and the two approved characters

## Acceptance

- One photo of the three ways in the crypt's light, for the user to choose from

## Serves

Every NPC and human enemy.
