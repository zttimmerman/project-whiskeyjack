---
id: player-attack-contact-frames
title: "Measure the player's attack contact frames at the blade's furthest reach"
status: in-progress
kind: feature
targets: [atk_hitbox_sync]
after: []
phase: gameplay-2
branch: feature/blade-contact
pr: null
updated: 2026-12-30
---
## Goal

Give each player attack clip a `contact` marker, so the hitbox can open on contact instead of on the press.

## Scope

- Contact = the frame of the blade's furthest reach, **measured from our clips** (godogen idea; don't copy their frame counts)
- Markers are written by `scripts/tools/build_animation_library.gd` (the generator), like the enemies' `tell`/`contact` markers
- Re-measure when `player-attack-clips` changes the clips

## Acceptance

- each player attack clip has a contact marker, with the measurement recorded (script output in the PR)
- the library rebuild is deterministic

## Serves

`atk_hitbox_sync`.

## Outcome

Marked in the library's generator, from the blade tip's path at 30 fps on his rig: `Sword_Regular_A` 0.25 s, `B` 0.25 s, `C` 0.20 and 0.683 s (it holds two swings).
