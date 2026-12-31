---
id: decide-heavy-attack
title: "Is the blade's heavy attack right?"
status: done
kind: decision
targets: []
after: []
phase: gameplay-2
branch: null
pr: null
updated: 2026-12-31
---
## Goal

Whether the heavy's look and strength are right, once the user had played it (PR #124).

## Outcome

Answered 2026-12-31. Its strength: "It's like one hit kill"; make it a charge-up attack. Its look: "a new animation yes". Both are `heavy-charge`.

The same playtest: the blade now meets what it hits, and combat is "overall much better"; the dark red flash works; fists feel and look good but sound wrong (`hit-sounds`); double-click and the Line Shield work. The user hadn't noticed an interrupt, and asked why a hit didn't stop a heavy: that's by design, and `heavy-charge` makes it easier to see.
