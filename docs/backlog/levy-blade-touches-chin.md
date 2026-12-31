---
id: levy-blade-touches-chin
title: "The short blade brushes his chin as he runs"
status: proposed
kind: fix
targets: []
after: [held-weapon-follows-slot]
phase: gameplay-2
branch: null
pr: null
updated: 2026-12-30
---
## Goal

In the run and the roll the Levy Blade's tip passes through the edge of the hero's jaw (up to 41 points of his mesh in the run's worst frames, 75 in the roll's). It was so before the slots decided what he holds. The camera behind him hides it.

## Scope

- The Iron Sword had it worse, and leaning it 15 degrees in the fist cleared the run (`make_held_props.gd`). The levies share the short blade's holder, so the same lean needs a look at their clips, or a holder of his own

## Acceptance

- No contact in the run, on the hero or a levy

## Serves

`held-prop-tip-check`
