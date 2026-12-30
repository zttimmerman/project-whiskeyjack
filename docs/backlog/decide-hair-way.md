---
id: decide-hair-way
title: "Which way of making hair, and may it use a cut-out edge?"
status: needs-user
kind: decision
targets: []
after: []
phase: C
branch: null
pr: null
updated: 2026-12-29
---
## Question

`hair-kit` stops here for a choice between three ways of making the same two hairstyles. Two of them cut the hair's edge out of the texture with alpha, which the art bible doesn't mention: it allows albedo only.

## Options

- **A. `locks`:** overlapping solid locks with painted strands. No alpha, so no rule changes. One draw call. The crispest fringe and bun; up close the strands can look carved.
- **B. `mix`:** solid locks, with cut-out strips only at the hairline and ends. Softer ends. A second draw call and twice the texture memory for each person, and a new line in the art bible.
- **C. `strips`:** all cut-out strips. The softest on the man, but square ends show on the crown. The same cost as B.

Photos: `.replay-out/hair/<way>/` (local), same cameras for all, beside the pack's hair. Numbers: `hair-kit`.

## Recommendation

A. The painted hairline and brows give most of the gain and are the same in all three; alpha adds little that shows at talking distance.

## Serves

`hair-kit`, and through it every person in the game.
