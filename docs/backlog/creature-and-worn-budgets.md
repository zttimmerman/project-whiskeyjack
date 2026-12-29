---
id: creature-and-worn-budgets
title: "Set art bible budgets for creatures and worn pieces"
status: proposed
kind: decision
targets: []
after: []
phase: C
branch: null
pr: null
updated: 2026-12-29
---
## Goal

The art bible has no triangle, texture or size line for a creature or for a worn piece like a helmet, so neither can get a brief. The cold-start test (`docs/tests/asset-routes.md`) hit this twice.

## Scope

- Propose a line for each, measured against what exists: the trial helmets, the Gobkit boar and the player.
- The user approves the numbers.

## Acceptance

- Both lines are in `docs/art-bible.md`, and `sourced-creature-brief` and `helmets-to-ship` use them

## Serves

`sourced-creature-brief`, `helmets-to-ship`, the Sett-boar.
