---
id: hair-kit
title: "Hair of our own: a pilot style, then a kit"
status: in-progress
kind: spike
targets: []
after: [people-variety]
phase: C
branch: feature/hair-kit
pr: null
updated: 2026-12-29
---
## Goal

Hair stops looking like a solid cap and stops repeating. The user, 2026-12-29: "let's start building harnessing / tooling for hair." It's now the weakest part of our people: thick smooth lumps, a hard jagged hairline, and three styles per sex from the packs.

## Scope

- **Pilot first, one man and one woman.** Compare two or three ways on the same heads: solid locks (thinner, overlapping, tapered, with painted strands); strips with a cut-out edge; a mix, solid underneath with strips only at the hairline and ends. Shape them live in Blender first.
- **The hairline** is its own problem: scalp paint and small locks so it no longer ends in a hard jagged edge. Beards and brows have the same edge.
- **Then the kit:** a style is a short list of settings (length, volume, parting, fringe, curl, tie or braid, thinning, mess), fitted to any of our heads by script, reproducible byte for byte.
- Include how it sits under hoods and collars, and how it moves with the neck and head in the clips we have.
- One texture per asset and albedo only. A cut-out edge needs alpha, which the art bible doesn't mention: measure it, show it, and leave the choice to the user.

## Acceptance

- One photo page of the ways on both heads, in crypt light, beside the pack's hair, for the user to choose from
- The chosen way makes four styles for each sex without new code
- Triangles stay in the character budget
- A fresh agent makes a fifth style from the skill alone

## Serves

Every NPC, human enemy, and the player.
