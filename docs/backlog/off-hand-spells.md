---
id: off-hand-spells
title: "A blade in one hand and a spell in the other"
status: proposed
kind: feature
targets: []
after: [blocking]
phase: later
branch: null
pr: null
updated: 2026-12-31
---
## Goal

The user, 2026-12-31: "allow dual spell casting, one sword one cast, like skyrim?" Magic takes a hand, as a shield does, so choosing it means giving up the block.

## Scope

- A spell can go in the off hand, and right click casts it: tap or hold, as the spell asks. The hero's first is Kindle (`docs/world/03-magic.md`; read the `lore` skill)
- One blade and one spell first. A spell in each hand, and the same spell in both for a stronger cast, come after it works
- What a spell costs to cast is open: there's no magic bar and no stamina bar yet
- Lock-on and the camera's ray aim it, never his facing (design bible §2)

## Acceptance

- Tests first: what's in the off hand decides what right click does; the cost; a hit during a cast
- Clips from the CC0 packs, seen at the game camera

## Serves

Design bible §3 and §6
