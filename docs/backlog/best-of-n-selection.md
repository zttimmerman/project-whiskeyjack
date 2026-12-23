---
id: best-of-n-selection
title: "Pick the best of several candidates by measurement"
status: proposed
kind: feature
targets: []
after: [spike-shared-base-body, spike-scripted-clutter]
phase: C
branch: null
pr: null
updated: 2026-12-23
---
## Goal

Generate several candidates, reject the bad ones by script, and show the user only finalists, instead of making one and repairing it.

## Scope

- Numeric gates per stage, a ranking, and a cap of three fix rounds before switching method.
- Keep the model judge for style, faces and identity; scripts take everything measurable.
- Any paid batch still needs the user's yes for the listed total.

## Acceptance

- The user reviews twice per character: the concept and the in-game finalists.

## Serves

The asset pipeline.
