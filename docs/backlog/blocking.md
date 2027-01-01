---
id: blocking
title: "Block with a shield, a blade or bare hands"
status: in-review
kind: feature
targets: []
after: [heavy-charge]
phase: gameplay-2
branch: feature/blocking
pr: 133
updated: 2026-12-31
---
## Goal

The user, 2026-12-31: "Do we need a block button / animation / move? Even without a shield, most rpgs, if no offhand, allow for blocking, whether by blade or fist."

## Scope

- The input asks what's in the off hand, so a second weapon (`dual-wielding`) or a spell (`off-hand-spells`) can answer it later
- Hold to block what comes from in front. A shield stops most of the damage, a blade less, fists least
- What holding it costs is the open question: there's no stamina bar (design bible §1). Proposed: he walks slowly, can't strike, and a heavy blow breaks the guard
- A well-timed block that staggers the attacker is a later step
- Clips: the CC0 packs have `Sword_Block`, `Idle_Shield_Loop`, `Shield_OneShot` and `Idle_Shield_Break`
- **Right click, held** (the user, 2026-12-31: "skyrim like combat, so shield/block on right click"). It's the off hand's button: a shield there, or an empty hand, blocks. With an empty off hand he blocks with his blade, or his fists. The pad: the left trigger

## Acceptance

- Tests first: how much each stops, from which side, arrows too, and what breaks it
- Dodging stays worth using: simulated fights with block only, dodge only and both

## Serves

Design bible §3; gives the Line Shield a use beyond its number

## Outcome

- Hold right click: a shield stops 80% of a blow, a blade 50%, bare arms 25%, from the front 120 degrees. Only a shield stops arrows. The numbers are `block` on each item
- It costs a slow walk (1.2 m/s, the packs' only walk) and his blows. A heavy blow breaks the guard; no enemy has one yet
- Clips, picked from photos at the game camera: `Idle_Shield_Loop`, `Sword_Block`, and the raised guard that opens `Punch_Jab`. `Shield_OneShot` and `Shield_Dash` are blows with the shield, and `Idle_Shield_Break` throws his arms wide. The Line Shield faced the floor in the shield clip, so it turns on his arm as he raises it
- The pad has no block yet: the left trigger pages the inventory list. `adjust-keybinds` gives it to the off hand
- Simulated against two levies: with a blade or a shield, block and dodge together are nearly as safe as dodging alone, and a little quicker. Blocking alone saves only 1 or 2 HP over no defence, and costs 5 with bare arms: these fights are too short for it to matter (0.4 blocks each). Its worth needs a playtest, longer fights, or `timed-block`
