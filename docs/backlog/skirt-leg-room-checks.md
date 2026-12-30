---
id: skirt-leg-room-checks
title: "Fail a build whose leg comes through a skirt, and stop widening it for nothing"
status: proposed
kind: fix
targets: []
after: [skirts-on-slim-people]
phase: C
branch: null
pr: null
updated: 2026-12-30
---
## Goal

Two weak spots in `cloth.make_room` found by `skirts-on-slim-people`.

## Scope

- `leg_through_cm` is only reported. An apron with 0.4 cm of thigh through it in the walk said "pass"; a person found it by reading. Give it a limit in `clothes.fit_errors`
- `make_room` runs six rounds when what's left stops shrinking, and each round spreads the push wider: about 1 cm more at the hem and 0.7 cm at the hips on the slim woman's apron. Stop when a round gains nothing

## Acceptance

- A test shows the build refusing a leg that comes through
- The slim woman's apron stands off less than 5.0 cm, with no leg through on any fit
- Idrenna's files don't change by a byte

## Serves

Every skirted garment.
