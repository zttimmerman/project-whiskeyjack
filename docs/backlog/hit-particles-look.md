---
id: hit-particles-look
title: "Hit particles: their colour, and the freeze on the first one"
status: proposed
kind: fix
targets: []
after: [hit-feedback]
phase: gameplay-2
branch: null
pr: null
updated: 2026-12-30
---
## Goal

The particle burst on a hit helps the hit read. Found in `hit-feedback`; both faults were there before it.

## Scope

- The burst is flat grey squares: `HurtboxComponent` gives it a warm yellow, but the quads have no material that uses it
- The first burst after a start freezes the game for about 0.11 s on the development Mac, while its shader compiles (later ones: 5 ms). Draw one unseen as the level opens, as `HitFlash.warm_up()` does
- Whether flesh and bone should burst differently (blood, bone chips)

## Acceptance

- The first hit after a start costs no frame over 20 ms in a normal run (not `--fixed-fps`)
- Frames of a hit on a levy and on the hero, looked at in the game's lighting

## Serves

Design bible §3, feedback on every hit.
