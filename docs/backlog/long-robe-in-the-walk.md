---
id: long-robe-in-the-walk
title: "Keep a long, full robe down behind in the walk"
status: proposed
kind: fix
targets: []
after: [clothing-kit]
phase: C
branch: null
pr: null
updated: 2026-12-30
---
## Goal

A robe with `length` and `width` at 1 hangs as well in the walk as Idrenna's does.

## What was seen

`clothing-kit` part 1 built one on a scratch villager (2026-12-30). It stands well. In the walk its hem rises 21.9 cm behind (Idrenna's 10.9) and a leg comes 1.9 cm through. At `build` -1 the ordinary length lets a leg 1.0 cm through. The room made for the legs is capped (`MOST_ROOM` in `cloth.py`), and the longest robe reaches the cap.

## Scope

- Try a larger shin share for a long hem before raising the cap
- Idrenna stays byte-identical

## Acceptance

- `length: 1, width: 1` and `build: -1`: no leg more than 0.5 cm through, and the hem rises less than 15 cm
- Idrenna's hash is unchanged

## Serves

Anyone in a long robe or skirt who walks.
