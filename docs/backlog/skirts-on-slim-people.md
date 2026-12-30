---
id: skirts-on-slim-people
title: "Aprons and robes hang close on slim and athletic people"
status: ready
kind: fix
targets: []
after: [keeper-robe]
phase: C
branch: null
pr: null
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

## Serves

Every villager and human enemy; `player-gambeson-skirt`.
