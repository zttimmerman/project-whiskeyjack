---
id: blocking
title: "Block with a shield, a blade or bare hands"
status: ready
kind: feature
targets: []
after: [heavy-charge]
phase: gameplay-2
branch: null
pr: null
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
