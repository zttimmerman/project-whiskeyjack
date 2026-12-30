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

`hair-kit` stops here for a choice. Should our own hair replace the pack's, and made which way? Two of the ways cut the hair's edge out of the texture with alpha, which the art bible doesn't mention: it allows albedo only.

## Options

- **A. `broad`:** wide solid locks over a smooth layer, softly painted. No alpha. Holds together at talking distance, where the other three break up into dots.
- **B. Keep the pack's hair** and take only the painted hairline and brows from the pilot. The least work; three styles per sex, repeating.
- **C. `locks`, `mix` or `strips`:** finer strands. Good close up, speckled in the game. `mix` and `strips` also cost a second draw call, twice the texture memory and a new line in the art bible.

Photos: `.replay-out/hair/<way>/` (local), same cameras for all. Judge the `talk` ones first. Numbers: `hair-kit`.

## Recommendation

A. The woman is level with the pack at talking distance or slightly better, and both are better close up. The man's shape is not yet as clear as the pack's, so his first style in the kit should be fewer, larger masses.

## Serves

`hair-kit`, and through it every person in the game.
