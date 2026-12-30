---
id: shared-body-people
title: "Make any new man or woman from a brief: faces, ages, builds and a recipe"
status: done
kind: feature
targets: []
after: [keeper-idrenna-character, keeper-posture]
phase: C
branch: feature/shared-body-people
pr: 95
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

## Outcome

A brief can now hold `face: {...}` and `build:`, and the recipe is in the asset-pipeline skill (Shared-body characters). Built free.

- **Settings:** eight shapes from -1 to 1 (`length`, `jaw`, `cheeks`, `nose`, `nose_width`, `brow`, `eyes`, `lips`), `age` from 0 to 1, five `skin` tones, six `scar` places, and `build` from lean to heavy. One set of tables, placed on the female head; the man's is read through six landmarks. Each was looked at on both heads at both ends, alone and combined.
- **Idrenna** is `face: {age: 1}`. She, `line_soldier` and `line_soldier_detail` rebuild byte for byte.
- **Added from the packs:** `hair_long` for men, `f_hair_up` and `f_hair_buzzed` for women, the men's hood, cuffs and bare arms, three hair dyes and `linen`. Hair fits under either hood.
- **Standing:** `villager_man` and `villager_woman` libraries, with feet together. An old man still needs his own stoop (the recipe says how).
- **Proved on two unshipped people** (a heavy smith in his fifties, a young shepherd), in 3 look rounds. They, and the fresh agents' two, are compared with `scripts/review/people_photos.tscn`.
- **Still visible:** the women's sleeves are skin-tight and everyone wears the same loose tunic (`spike-garment-two-ways`); the female head has eyeshadow painted in; a tiny ragged edge of skin at the bottom of her open collar, up close.
- **The fresh-agent test:** both agents worked from the skill and one sentence, a miller in 2 fix rounds and a herb seller in 1, with no code added to `scripts/shared_body/`.
- **Fixed from what they found** (2 look rounds): muted hair dyes; no hard edge on a bald or cropped head; `build` now thickens or thins the arms, legs and neck too; `cloth` is the main colour of every garment; `eye_color`; a clear error for a comment after an inline part; `people_photos` refuses a mesh older than its brief. The recipe says how each dye looks in torchlight, what `escalate` means without a concept, and where height goes.
- **Open:** may Hessane villagers wear olive and linen (`decide-hessane-commoner-dyes`); trades can't be shown until there are aprons and things to carry.
- **The user's look (2026-12-29),** on https://claude.ai/artifact/AvH5xQzros3zeaAFLG5Zsy: tools approved and merged. The faces are still too similar (the smith and miller read as one man with different hair) and everyone of a sex is the same height: `people-variety`.
