---
id: robe-on-an-upright-woman
title: "Fit the robe's shoulder layer to a woman who stands upright"
status: in-progress
kind: fix
targets: []
after: [people-variety]
phase: C
branch: feature/clothing-kit
pr: null
updated: 2026-12-30
---
## Goal

`f_robe` closes at the neck on anyone, not only on Idrenna's stoop.

## What was seen

`people-variety` built a scratch young woman in `f_robe` and `f_wool_sleeves`: 1.54 m, a round head, `build` 0.4, standing with the villager woman's clips (2026-12-29).

- **Works:** the robe follows the build and the height. No leg comes through in either clip, the folds are 5.2 cm deep (Idrenna 5.4), and the back hem rises 12.0 cm in the walk (10.9). The sleeves hold, and the new head sits in the hood.
- **Doesn't:** standing upright, the shoulder layer gapes at the throat. Bare chest shows between the hood's edge and the layer, up to about 5 cm, clear at talking distance. At the back a few specks of neck show between hood and layer. `CAPE_NECK`, `CAPE_AXIS` and `BEHIND_EARS` in `keeper_robe.py` are heights and depths for her stoop.
- **A limit, not a fault:** both patches, the cord and the folds are the same on everyone who wears it, because the robe takes no settings. `clothing-kit` adds them.

## Scope

- Work the neck opening out from the hood and the pose instead of fixed numbers, and measure bare skin between hood and layer in the build's garment report
- Do it inside `clothing-kit` if that starts first

## Acceptance

- The same scratch woman shows no skin between hood and shoulder layer, front or back, in either clip
- Idrenna is unchanged at play distance, and the user sees any change to her up close

## Result (2026-12-30, in `clothing-kit` part 1)

The shoulder layer starts inside the hood all round, at a height read from the hood's edge in the pose they stand in, and stands round the neck as a collar where the neck is upright. On the same scratch woman the bare strip went from 2.5 cm (idle) and 3.0 cm (walk) to 0.5 cm in the build's own report (`bare_neck_cm`), and the photos show no skin, front or back. Idrenna's files didn't change by a byte.

## Serves

Everyone but Idrenna who wears a robe, cape or cloak.
