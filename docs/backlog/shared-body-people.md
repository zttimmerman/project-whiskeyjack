---
id: shared-body-people
title: "Make any new man or woman from a brief: faces, ages, builds and a recipe"
status: ready
kind: feature
targets: []
after: [keeper-idrenna-character, keeper-posture]
phase: C
branch: feature/shared-body-people
pr: null
updated: 2026-12-29
---
## Goal

A fresh agent can make a new male or female character from a brief alone, and no two look related. Asked for by the user on 2026-12-29: update the tooling and skills "such that we can create other female (or male) characters from what you learned with the idrenna test".

## Why it isn't true yet

- The free packs hold one male head and one female head (`Superhero_Male_FullBody`, `Superhero_Female_FullBody`), so faces differ only if we reshape them.
- `scripts/shared_body/aging.py` is one fixed old woman: its pushes and lines are placed by position on the female head, with no brief setting but `aged: true`. The male head has nothing.
- Skin tone is fixed (the packs have a light and a dark texture for each), and body size is only a scale in the scene.

## Scope

- **Faces from the brief:** named, bounded settings on both heads (for example jaw, cheeks, nose, brow, lips, age from 0 to 1, skin tone, scars), placed from landmarks recorded once per head. Idrenna's face becomes one set of values.
- **Hair, brows and beards** already in the packs are in the catalog for the body they fit, and work under a hood.
- **Build and posture** use what `keeper-posture` made, chosen per character.
- **The recipe:** numbered steps in the asset-pipeline skill's shared-body section, from brief to photo page, with what went wrong on Idrenna (skin-coloured sleeves, leftover buckles, hair through the hood, boots from the wrong body).
- Not clothes: that's `spike-garment-two-ways`. No paid calls.

## Acceptance

- `line_soldier` and `keeper_idrenna` rebuild byte for byte, or the change is shown in photos and approved by the user
- Tests cover the settings' limits and unknown names
- **The real test:** two fresh agents with no context, given only the skill and one sentence each, make a middle-aged village man and a young woman. Each takes at most two fix rounds and adds no code to `scripts/shared_body/`. They're test pieces, not shipped
- The user sees all four people side by side on a photo page
- Requests for a man and a woman in `docs/tests/asset-routes.md` pass

## Serves

Every NPC and human enemy, and the shared-body direction (`docs/decisions.md`).
