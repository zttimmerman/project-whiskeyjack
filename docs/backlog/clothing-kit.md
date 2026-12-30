---
id: clothing-kit
title: "A clothing kit: robes, aprons, cloaks and skirts from settings"
status: in-progress
kind: feature
targets: []
after: [keeper-robe]
phase: C
branch: feature/clothing-kit
pr: null
updated: 2026-12-30
---
## Goal

New versions of basic clothing are quick to make and improve, so villagers stop sharing one tunic. The user, 2026-12-29: "we should make a kit to make it easier to make new versions of basic clothing and enhance them".

## Scope

- **One set of cloth tools,** taken from `keeper-robe`: hang, fold, weight, clear every clip frame, cord, hem, patch, wear.
- **Basic garments** as short files with settings in the brief (length, width, folds, colours, patches, wear): robe, apron, cloak, skirt. On both bodies and at any `build`.
- **How a new design starts:** live in Blender, then into the kit as a script. A variation of an existing garment is settings only.
- **Extras that show a trade,** if cheap: a flour-dusted apron, a belt pouch.
- Sleeves and trousers need their own work; file it if the kit can't do them.

## Acceptance

- Idrenna's robe rebuilds from the kit
- The miller's apron and a second garment for the herb seller are made from it, and each reads as their trade at play distance
- A fresh agent makes a variation from the skill alone, with no new code
- The user sees them on a photo page

## Part 1 (2026-12-30): the kit and the robe

Done, and nothing new ships: `scripts/shared_body/clothes.py` is the kit, `robe.py` the garment file (it replaces `keeper_robe.py`), and the settings are checked in `catalog.py`. How to use them: the asset-pipeline skill, "Clothes made by script".

- **Idrenna rebuilds byte for byte,** mesh and texture. So do both hero files.
- **The robe fits both bodies** at `build` -1, 0 and 1, with or without a hood. The shoulder layer now closes on an upright woman (`robe-on-an-upright-woman`).
- **A short, plain robe is settings only:** `tests/fixtures/people/clothes/plain_robe.yaml`.
- **Try clothes on scratch people** with `scripts/tools/trials/clothes/people.py`.

**Left:** the apron, a garment for the herb seller, the cloak and the skirt. New designs start live in the user's Blender, so the user is asked first. Then the fresh-agent test and the photo page.

## Serves

Every villager and human enemy; `player-gambeson-skirt`.
