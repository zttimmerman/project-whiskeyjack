---
id: hair-kit
title: "Hair: the pack's shapes in our own paint, with extra styles in the back pocket"
status: done
kind: spike
targets: []
after: [people-variety]
phase: C
branch: feature/hair-kit
pr: 98
updated: 2026-12-30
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
- The chosen way makes four styles for each sex without new code (for men the fourth is a mirrored parting)
- Triangles stay in the character budget
- A fresh agent makes a fifth style from the skill alone

## Serves

Every NPC, human enemy, and the player.

## The way here

Six ways were photographed on one man and one woman. Thin locks (`locks`), strips with a cut-out edge (`strips`) and both together (`mix`) broke into dots in the game; wide locks (`broad`) looked like flat paint; big modelled shapes (`broad2`) and the pack's own shapes in our paint (`pack2`) held up. The user chose the last (`decide-hair-way`).

| Man / woman | pack | `pack2` | `locks` | `strips` | `mix` | `broad` | `broad2` |
|---|---|---|---|---|---|---|---|
| Speckle at the talk camera | 8.5% / 14.2% | 8.2% / 15.9% | 18.7% / 25.9% | 14.3% / 16.1% | 17.8% / 16.8% | 11.5% / 9.0% | 9.2% / 17.7% |
| Hair triangles | 1,509 / 1,866 | 1,118 / 1,749 | 3,472 / 2,672 | 2,376 / 3,504 | 3,381 / 3,219 | 2,983 / 2,962 | 1,009 / 2,711 |
| Draw calls, texture | 1, 682 KB | 1, 682 KB | 1, 682 KB | 2, 1,365 KB | 2, 1,365 KB | 1, 682 KB | 1, 682 KB |

Speckle is the average brightness step between neighbouring pixels inside the hair, as a share of the hair's own brightness (`speckle.py`). It finds dots; it doesn't rank looks.

## Outcome

- **Every pack style and the beard in one paint** (`hair.py`), for all five hair colours, on by itself: four for women, three for men and a mirrored parting, with a painted hairline and brows. How to use them: the asset-pipeline skill -> Hair.
- **Strands follow growth,** not the texture: out from the crown, down at the back and sides, along the wave, into the knot. They're smeared noise in space, so they bend with the hair, vary in width and strength, and have no seams. They're a tenth of the light.
- **The hero** has it, with the same haircut. The user approved him from photos (2026-12-30), and Idrenna's new hair and softer brows with him (`decide-idrenna-hair`).
- **The back pocket:** `own_hair.py` (`broad2`, `locks`), tested. `strips`, `mix` and `broad` are gone; `decide-hair-way` says why.
- **Rounds:** two photo rounds. The first pass read as hair, so the strands were never weakened further; the second fixed pale dots along the hairline, brows too dark for the hair and a beard smudge beside the nose.
- **Speckle at the talk camera:** the hero's cut 9.7%, his mirror 8.6%, cropped 6.6% and 7.0%, long 13.8% and 15.2%, bearded 8.7%, pinned up 16.8%, buns 15.8%. Pinned hair is still over the woman's aim of 14%, from the gaps between her fringe's locks (the pack's own had 14.2%).
- **Triangles:** 755 to 2,114 for hair, 284 to 936 under a hood; one draw call, one 1024 texture, no alpha.
- **Still wrong:** outlines are the pack's, so the crown of the wave has blunt points and women's nape an uneven edge; a man's long hair shows a small shred at the back of `ranger_hood` (`hair-under-ranger-hood`).
- **Not done from the first scope:** a style as a list of settings (curl, braid, thinning) exists only for the extra styles.
