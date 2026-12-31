---
id: decide-elders-shield-look
title: "Whether Idrenna's son's shield should be round"
status: done
kind: decision
targets: []
after: [held-weapon-follows-slot]
phase: gameplay-2
branch: null
pr: null
updated: 2026-12-30
---
## Goal

Decide whose shield Idrenna gives him, by its look.

## Question

The shield is round, 62 cm, plain oak with an iron rim and boss. `docs/world/02-factions.md` gives the Frontier Line rectangular shields with a notched teal square. Is this one his own, or the Line's?

The lore pass (PR #110) renamed the Elder's Shield to **Round Shield** and called it her son's own, because that's what the model shows. Say if you'd rather have B.

## Options

- **A. Keep it round and plain,** her son's own, as it is now
- **B. Make it the Line's:** rectangular, with the teal square worn or scraped off. The generator changes, and a long shield points forward or sideways whenever his arm bends, so it may need another place on the arm

## Recommendation

A. It reads well from behind, and it clears him in every clip. Make the Line's shield when a soldier needs one.

## Outcome

User, 2026-12-30: B, the Frontier Line's look. Built in `line-shield`, and the item is called the Line Shield. The round one stays as a spare model.
