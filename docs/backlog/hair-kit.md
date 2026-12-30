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

## Pilot results (2026-12-29)

`scripts/shared_body/hair.py` grows hair on any of our heads from a list of numbers: it finds the hairline, combs locks over the skull and paints their strands. `scripts/tools/trials/hair/pilot.py` builds and photographs the ways (`build`, `photos`, `clean`); photos are local, in `.replay-out/hair/<way>/`. The choice is `decide-hair-way`.

| | Pack's (today) | `locks` | `strips` | `mix` |
|---|---|---|---|---|
| Hair triangles, man / woman | 1,509 / 1,866 (with brows) | 3,472 / 2,672 | 2,376 / 3,504 | 3,381 / 3,219 |
| Whole person | 14,767 / 14,769 | 14,767 / 14,769 | 14,769 / 14,767 | 14,767 / 14,768 |
| Under a hood | not built | 807 / 1,286 | 2,384 / 3,504 | 1,800 / 2,269 |
| Draw calls | 1 | 1 | 2 | 2 |
| Texture in memory | 682 KB | 682 KB | 1,365 KB | 1,365 KB |

- The person stays at the same total because the rest of them is reduced to make room: 800 to 2,000 triangles come out of clothes and body.
- All three ways share the painted hairline and brows, which are the biggest single gain and need no alpha.
- Alpha also costs a little colour in the rest of the atlas: the compressed cloth is blotchier up close in `strips` and `mix`.
- Edges are clean in all three at play distance, where the ways can't be told apart.
- Built twice, each is byte for byte the same.

**What still looks wrong:** strands read as carved or wiry close up, most in `locks`; the men's crown shows the ends of strips as square steps in `strips`; the woman's temple is bare between fringe and ear, and a dark band shows where the fringe starts; `mix` hangs its fringe over her eye; the tied hair is darker than the pack's at the back. Beards aren't made yet.
