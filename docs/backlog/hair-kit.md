---
id: hair-kit
title: "Hair of our own: a pilot style, then a kit"
status: in-progress
kind: spike
targets: []
after: [people-variety]
phase: C
branch: feature/hair-kit
pr: 98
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

`scripts/shared_body/hair.py` grows hair on any of our heads from a list of numbers: it finds the hairline, combs locks over the skull and paints their strands. `scripts/tools/trials/hair/pilot.py` builds, photographs and measures the ways (`build`, `photos`, `clean`); photos are local, in `.replay-out/hair/<way>/`. The choice is `decide-hair-way`.

**The first three ways failed at talking distance.** Their locks were about a pixel wide in the game, so the hair broke up into dots. `broad` has fewer, wider locks (never under 3 game pixels, 14 mm, before the tip; a test holds it), soft paint, and a smooth hair-coloured layer underneath so a gap never shows black.

| Man / woman | Pack's (today) | `locks` | `strips` | `mix` | `broad` |
|---|---|---|---|---|---|
| Speckle at the talk camera | 8.5% / 14.2% | 18.7% / 25.9% | 14.3% / 16.1% | 17.8% / 16.8% | 11.5% / 9.0% |
| Near-black pixels in the hair | 1.9% / 1.2% | 4.1% / 1.8% | 3.1% / 2.4% | 4.1% / 3.7% | 1.2% / 0.2% |
| Hair triangles (the pack's with brows) | 1,509 / 1,866 | 3,472 / 2,672 | 2,376 / 3,504 | 3,381 / 3,219 | 2,983 / 2,962 |
| Hair triangles under a hood | not built | 807 / 1,286 | 2,384 / 3,504 | 1,800 / 2,269 | 657 / 880 |
| Draw calls | 1 | 1 | 2 | 2 | 1 |
| Texture in memory | 682 KB | 682 KB | 1,365 KB | 1,365 KB | 682 KB |

Speckle is the average brightness step between neighbouring pixels inside the hair, as a share of the hair's own brightness (`speckle.py`). It also counts wanted contrast between big shapes, so it finds dots but doesn't rank looks.

- **`broad` against the pack at talking distance:** the woman is level or slightly better: the same framed face, less broken up. **The man is not better:** close, and far cleaner than `locks`, but the pack's one big wave reads more clearly, and thin dark lines still show between his front locks.
- Up close `broad` beats the pack on both, mostly through the painted hairline and brows, which all our ways share.
- Everyone stays within the character budget (14,771 and 14,773 with a hood); body and clothes give up 1,100 to 1,500 triangles for `broad`.
- Each way builds byte for byte the same twice.
- 4x MSAA takes `locks` only to 16.2% / 22.1%, so missing anti-aliasing was not the cause. It does clean up outlines: `character-edge-msaa`.

**What still looks wrong in `broad`:** he has a loose lock end over the ear, and a pale patch of thin painted hair below it; his hair is lighter than the pack's from behind; her two side locks look like flat blades from the side; her fringe leaves a bare triangle at the parting. Beards aren't made yet.
