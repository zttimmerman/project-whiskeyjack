---
id: decide-hair-way
title: "Which way of making hair: the pack's shapes repainted, or our own?"
status: done
kind: decision
targets: []
after: []
phase: C
branch: feature/hair-kit
pr: 98
updated: 2026-12-29
---
## Goal

Choose how our people's hair is made: the pack's shapes repainted (`pack2`), our own shapes (`broad2`), or both.

## Outcome

**The pack's shapes in our paint, for everyone** (the user, 2026-12-29, from photos): "Agreed todays hair upgraded, we should keep these other hair styles in our back pocket tho for future hair style kits and customizations. we may hit a brick wall quick reiterating over the base hair over and over".

- Built in `hair-kit`. `broad2` and `locks` stay as working, tested code (`own_hair.py`); when to reach for them is `hair-styles-own`.
- **Dropped:** `strips` and `mix` (locks with a cut-out edge). They need alpha, which the art bible doesn't have; a second draw call and twice the texture memory for each person; and they still broke into dots at talking distance (14% to 18%). `broad` went too: `broad2` replaced it.
