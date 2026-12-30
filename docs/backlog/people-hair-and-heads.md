---
id: people-hair-and-heads
title: "What still looks like a cartoon: a head only new geometry can change"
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

- **Only another base head could change:** thick lids that all have one shape, a mouth without modelled corners, ears as simple cups, and the way brow, eye and nose meet. They have too few triangles to carry more, and shapes carried by position can't be finer than 8 mm.

**Done elsewhere (2026-12-29):** hair in `hair-kit` (PR #98), young skin in `younger-faces` (PR #99). What's left here is another base head.

## Scope

- Compare two ways on one man and one woman: another CC0 head (MakeHuman's own, reduced and refitted to the skeleton); leave it
- Say what each does to the triangle budget, the clothes' collars and hoods, and the two approved characters

## Acceptance

- One photo of the two ways in the crypt's light, for the user to choose from

## Serves

Every NPC and human enemy.
