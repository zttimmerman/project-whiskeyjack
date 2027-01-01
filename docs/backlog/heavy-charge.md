---
id: heavy-charge
title: "A heavy attack that charges, with its own motion"
status: done
kind: feature
targets: []
after: []
phase: gameplay-2
branch: feature/heavy-charge
pr: 131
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
- **One button for both attacks** (user, 2026-12-31, "we should do skyrim like combat"): click for a light, hold for a charge. K stays the heavy's own key. Right click stays free for the off hand
- Damage against tougher enemies is for later areas: the user pictures "other starting levels where heavy attack doesn't do much to one hit kill, until you outlevel your area"

## Acceptance

- Tests first: tap and full-charge damage, the cut while charging, no cut after release, a dodge out of a charge, a click that still lands after 0.18 s, quick clicking that never charges
- Simulated fights against two levies: heavies only no longer beat a mix of both
- Clips compared in photos at the game camera before one is picked; design bible §3 updated

## Serves

Design bible §3, the heavy attack

## Outcome

- The clip is the last blow of `Sword_Heavy_Combo`, picked from photos at the game camera: his arm goes straight up, and nothing else he does looks like it. `Sword_Attack` is the levy's own swing; `TreeChopping_Loop` starts at shoulder height
- A tap does 1.75 times his attack, a full charge 3 times. With the Iron Sword, a full charge kills a fresh levy; with the blade he starts with it doesn't
- One button: a click is a light and still lands after 0.17 s; still down after 0.15 s, it turns into the charge. K charges directly. Right click stays free
- Added, approved by the orchestrator: a heavy lands on one enemy, the one he's locked on to if the blade touches him, else the nearest it touches. The simulated fights showed one charge killing both levies
- Two levies at once, seconds to win with the starting blade / the Iron Sword: lights 3.9 / 3.1, taps 4.5 / 4.5, full charges 7.3 / 3.6, charges mixed with lights 6.8 / 3.6. Heavies alone are never best, but the mix isn't either. It looked best until the levy a heavy spares stopped staggering
- Known: a click held past 0.15 s becomes a quick heavy, landing about 0.67 s after the press; from the combo's second blow the blade crosses in front of him on its way up
