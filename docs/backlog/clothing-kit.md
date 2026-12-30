---
id: clothing-kit
title: "A clothing kit: robes, aprons, cloaks and skirts from settings"
status: in-progress
kind: feature
targets: []
after: [keeper-robe]
phase: C
branch: feature/herb-seller-cloak
pr: 106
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

## Part 2 (2026-12-30): the miller's apron

Heavy undyed linen with a bib, a neck loop and ties in a bow at the back, dusted with flour. A test person wears it (`tests/fixtures/people/clothes/miller_apron.yaml`); nobody who ships changed.

- **Shaped live in the user's Blender first,** in about 3 minutes and 6 looks, then written as `scripts/shared_body/apron.py`, the kit's first open panel. On the posed miller the bib lies on the live shape, and the skirt hangs 1.5 cm from it at the median and 5.6 cm at most, because the walk needs room.
- **Settings:** length, width, folds, wear, flour, bib or not, and the two dyes. The table is in the asset-pipeline skill.
- **It fits both bodies** at `build` -1, 0 and the wearer's own, and no leg comes through in the idle or the walk. It rebuilds byte for byte.
- **A second apron is settings only:** `alewife_apron.yaml`, dark and tied at the waist.
- **Fixed on the way:** a skirt like a bell (it took more than three small tuning runs), flour that looked like satin, straps that looked like a hose.
- **Still short of the live shape:** the skirt is fuller, more so on slim wearers, and it bulges over the leading thigh in the walk.

## Part 3 (2026-12-30): the herb seller's cloak

A short, worn cloak in dark olive, pinned under the throat, open over both arms, with a pouch and three bundles of dried herbs at the belt. The herb seller wears it as a test person (`tests/fixtures/people/clothes/herb_seller_cloak.yaml`); nobody who ships changed.

- **Shaped live first,** in 2.5 minutes and 6 looks, then written as `scripts/shared_body/cloak.py` and `belt_goods.py`. The pouch and the herbs are rigid, on the hips' bone, and are worn with or without the cloak.
- **Settings:** length, width, folds, wear and dyes for the cloak; the side and dyes for what hangs at the belt. The tables are in the asset-pipeline skill.
- **The build refuses clipping:** more than 0.5 cm of arm, sleeve, tunic or trousers through the cloak, any cloth through itself, or 1 cm of thigh or hand over a pouch or a bundle, in any frame of the wearer's clips. On nine bodies, both sexes, slim to heavy, the cloak measures 0.0 at seven combinations of its settings.
- **The back was made twice.** The first bulged over the arms and narrowed to the hem like a beetle's shell. Shaped live again on the slim man and the herb seller in their idle, it now hangs plumb from the shoulders in folds, and the build refuses a back that narrows (`hem_to_shoulders`).
- **Slim and heavy men wear it by settings only:** `slim_man_cloak.yaml`, `heavy_man_cloak.yaml`.
- **What's left on the men:** the left side rounds out over the elbow, which the idle holds up and back. Changing that takes a cloak that ends above the elbow, an idle with quieter arms, or a simulated back. And the collar still stands a little off a man's neck, where it lies on the tunic and the slope of the shoulders.
- **The user's word on it:** `decide-herb-sellers-cloak`.

**Left:** the skirt, and then the fresh-agent test. New designs start live in the user's Blender, so the user is asked first.

## Serves

Every villager and human enemy; `player-gambeson-skirt`.
