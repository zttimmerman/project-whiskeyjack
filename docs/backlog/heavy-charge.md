---
id: heavy-charge
title: "A heavy attack that charges, with its own motion"
status: ready
kind: feature
targets: []
after: []
phase: gameplay-2
branch: null
pr: null
updated: 2026-12-31
---
## Goal

The user, 2026-12-31, after playing the heavy: "It's like one hit kill. We probably need to change heavy to be a charge up type of attack, and a new animation yes." A blade's heavy does 43 to a levy with 30 HP, and it's the third light blow's motion, slowed.

## Scope

- **Hold to charge, let go to strike.** A tap is a quick heavy: more than a light, but it doesn't kill a fresh levy at equal level. A full charge (start from about 1 s) may
- **Being hit while charging cuts it.** Once he lets go, the blow goes through, as now. That's the price of the damage, and it makes interrupts something the player notices
- **Its own clip,** CC0, that reads apart from the light blows at the game camera: look through the packs we have first (UAL has `Sword_Heavy_Combo`), then others. The held pose is part of the clip or a hold on its wind-up frame, never hand-keyed
- The charge can be read without a bar: his pose, and one cue when it's full
- Fists: the hook charges by the same rule
- **Right click is the heavy too,** keeping K (part 1 of `adjust-keybinds`)
- Damage against tougher enemies is for later areas: the user pictures "other starting levels where heavy attack doesn't do much to one hit kill, until you outlevel your area"

## Acceptance

- Tests first: tap and full-charge damage, the cut while charging, no cut after release, a dodge out of a charge, right click
- Simulated fights against two levies: heavies only no longer beat a mix of both
- Clips compared in photos at the game camera before one is picked; design bible §3 updated

## Serves

Design bible §3, the heavy attack
