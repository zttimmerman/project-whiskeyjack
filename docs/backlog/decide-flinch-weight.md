---
id: decide-flinch-weight
title: "How much a hit interrupts the hero"
status: needs-user
kind: decision
targets: []
after: [hit-feedback]
phase: gameplay-2
branch: null
pr: null
updated: 2026-12-30
---
## Question

When an enemy hits him, how much does it cost besides health? The design bible says a flinch of 0.2 s, at most once a second, that never cancels a dodge. It doesn't say what happens to his swing.

## Options

- **A. As built.** For 0.2 s his feet stop. A swing under way finishes, an attack pressed in that moment comes as the flinch ends, and he can always dodge
- **B. It also cuts his swing short.** Trading blows gets worse, and dodging matters more, closer to The Witcher
- **C. Only the look.** His body jolts and he keeps full control

## Recommendation

A. Play it, and go to B if trading blows with a levy feels too safe.
