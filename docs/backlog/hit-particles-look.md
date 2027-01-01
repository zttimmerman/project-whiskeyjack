---
id: hit-particles-look
title: "Blood and bone on a hit, and no freeze on the first one"
status: in-progress
kind: fix
targets: []
after: [hit-feedback]
phase: gameplay-2
branch: feature/blood-and-bone
pr: null
updated: 2026-12-31
---
## Goal

The particle burst on a hit helps the hit read. Found in `hit-feedback`; both faults were there before it.

## Scope

- The burst is flat grey squares: `HurtboxComponent` gives it a warm yellow, but the quads have no material that uses it
- The first burst after a start freezes the game for about 0.11 s on the development Mac, while its shader compiles (later ones: 5 ms). Draw one unseen as the level opens, as `HitFlash.warm_up()` does
- **Blood from the living, the hero included; bone chips and dust from the dead.** The user, 2026-12-31: "blood splatter, for both the PC and others that get hit". Short and dark, in the art bible's colours; no pools or stains yet

## Acceptance

- The first hit after a start costs no frame over 20 ms in a normal run (not `--fixed-fps`)
- Frames of a hit on a levy and on the hero, looked at in the game's lighting

## Serves

Design bible §3, feedback on every hit.

## Outcome

- Blood, bone chips and dust, sparks, or splinters, by who was struck and what stopped the blow (`scripts/combat/HitBurst.gd`). Dark drops and small low-poly pieces, lit by the room; only sparks light themselves
- The longest frame around each first hit is 16 ms with no shader cached, in torchlight and out of it. The freeze had been up to 225 ms
- The direction is away from the striker, not along the swing: a hitbox doesn't know which way its blade is moving
