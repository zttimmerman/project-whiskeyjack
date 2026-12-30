---
id: hair-under-ranger-hood
title: "A man's long hair comes through the back of the ranger hood"
status: proposed
kind: fix
targets: []
after: [hair-kit]
phase: C
branch: null
pr: null
updated: 2026-12-29
---
## Goal

`hair_long` under `ranger_hood` leaves a small shred of hair or bare edge low on the back of the hood. Nobody shipped wears the two together, so fix it when someone does.

## Scope

- `seat_hair` and `HOODS` in `scripts/shared_body/build.py`: draw the ends in further at the back, or drop them there
- Look with `python3 scripts/tools/trials/hair/styles.py build hood-long_man`, then `photos hood-long_man`

## Acceptance

- Nothing shows from behind, standing and running
- The three shipped people rebuild byte for byte

## Serves

Hooded men with long hair.
