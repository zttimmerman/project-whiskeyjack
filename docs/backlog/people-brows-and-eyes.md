---
id: people-brows-and-eyes
title: "Give people different eyebrows and eyelids"
status: proposed
kind: feature
targets: []
after: [people-variety]
phase: C
branch: null
pr: null
updated: 2026-12-29
---
## Goal

After `people-variety`, eyes and brows are what the people of one sex still share: every man has the same brows and every woman the same lids, only moved, thinned or dyed. They're the last strong "family likeness" at talking distance.

**Since `hair-kit` (PR #98):** brows are painted hair by hair in the hair's dye (`BROW` in `hair.py`), no longer the pack's mesh, so shapes are numbers now: a line of points with a width at each. There's one shape for each sex. What's left is more of them, and the eyelids.

## Scope

- Two or three painted brow shapes for each sex (thin, bushy, flat), as entries beside `BROW`, picked by name in `face`.
- Heavier and hooded eyelids. The eye corners in MakeHuman's data were tried: carried over by position they're too fine to show on our heads.

## Acceptance

- Two people who differ only in brows and lids are told apart in the talking photo
- `line_soldier` and `keeper_idrenna` rebuild byte for byte (Idrenna still has the pack's brow mesh)

## Serves

Every NPC and human enemy.
