---
id: robe-on-an-upright-woman
title: "Fit the robe's shoulder layer to a woman who stands upright"
status: proposed
kind: fix
targets: []
after: [people-variety]
phase: C
branch: null
pr: null
updated: 2026-12-29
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

## Serves

Everyone but Idrenna who wears a robe, cape or cloak.
