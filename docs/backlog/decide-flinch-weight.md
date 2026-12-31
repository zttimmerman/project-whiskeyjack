---
id: decide-flinch-weight
title: "How much a hit interrupts the hero"
status: done
kind: decision
targets: []
after: [hit-feedback]
phase: gameplay-2
branch: null
pr: null
updated: 2026-12-30
---
## Goal

Choose what a hit costs the hero besides health: only a held step, or his swing too.

## Outcome

**It cuts his swing short** (user, 2026-12-30: "Leaning towards interrupt"). The details are the orchestrator's: a light attack is cut while its blow hasn't landed, a heavy goes through once it's
committed, once a second at most, and a dodge is never cancelled. Built by `combat-feel-2`; the rule is in design bible §3.
