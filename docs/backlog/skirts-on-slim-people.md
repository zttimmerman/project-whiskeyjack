---
id: skirts-on-slim-people
title: "Aprons and robes hang close on slim and athletic people"
status: done
kind: fix
targets: []
after: [keeper-robe]
phase: C
branch: fix/skirts-on-slim-people
pr: 104
updated: 2026-12-30
---
## Goal

Clothes fit the person. The user, 2026-12-30, on the miller's apron: "its more wide/frumpy around teh middle due to the character's builds, right? If so that's fine. i just dont want the clothes to all look very wide and ill fitting aroudn the waste if its a more athletic/slim character".

## What was seen

The apron was photographed on the miller's and the alewife's bodies at `build` -1, 0 and 1. The waist and bib follow the body in. Below the tie the skirt doesn't: at -1 and 0 it puffs out at the hips like a bell, standing still too, because the room the thighs need in the walk is pushed into its resting shape (`cloth.make_room`). On the heavy miller his own hips hide it.

**Do this before any new skirted garment, and before a slim person ships in an apron or robe.**

## Scope

- Get the walk's room from the cloth following the thigh, not from a wider shape at rest
- Check the robe on slim people for the same fault
- Measure it: how far the skirt stands off the hips at rest, by `build`, in the garment report, with a limit the build enforces

## Acceptance

- At `build` -1 and 0, on both bodies, an apron and a robe fall from the tie without a bulge, standing and walking
- No leg comes through in either clip
- The miller's apron looks the same at play distance, and Idrenna's files don't change by a byte
- The user sees a slim man and a slim woman on a photo page

## Outcome

A skirt now follows the wearer's own hips (`clothes.drawn_in`, `tuck`, `slim_under`, and `FLARED` in `cloth.make_room`). Room for the walk was only part of the cause: the pattern itself was too full for lean hips, the tunic's tail held the apron out, and room was made for legs nobody sees.

`stands_off_cm` in the garment report, limit 5.5 cm at the hips, enforced by the build. The old shape, rebuilt to the same hashes, is refused:

| At the hips, cm | Before | After |
|---|---|---|
| slim man, bib apron | 7.3 | 3.7 |
| slim woman, waist apron | 8.7 | 5.0 |
| slim woman, robe | 11.1 | 2.6 |
| miller's body at `build` 0 / -1 | 7.6 / 7.4 | 3.5 / 4.0 |

Every other fit at 0 and -1, on both bodies, is 2.5 to 4.3 cm, and no leg comes through in idle or walk. Idrenna keeps her approved shape with `loose: true` in her brief. The user approved the fit (`slim-skirts-look`). What's left: `apron-clipping` and `skirt-leg-room-checks`.

## Serves

Every villager and human enemy; `player-gambeson-skirt`.
