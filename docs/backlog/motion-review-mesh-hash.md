---
id: motion-review-mesh-hash
title: "Refuse to judge a motion review made from an older mesh"
status: in-review
kind: chore
targets: []
after: []
phase: C
branch: fix/motion-review-mesh-hash
pr: 90
updated: 2026-12-29
---
## Goal

A motion verdict is always about the mesh and clips that ship.

## Scope

- The motion review writes the SHA-256 of the model and the library into each `<clip>_metrics.json`.
- `scripts/judge.py packet --stage motion` refuses a review whose hashes don't match the files on disk, or that has none. Test first.

## Acceptance

- Rebuilding a mesh makes its old motion review unusable until the review is re-run

## Serves

Every character. Found in `outfit-stretch-judge`: `line_soldier`'s first 7 motion verdicts were recorded a minute before his last rebuild, from photos that still showed bare scalp in the dodge roll. Nothing flagged it.

## Outcome

PR #90. The motion review records the hashes of the model, the library and its clip files, and stops on an import older than the GLB. `judge.py packet` refuses motion reviews, and clean and validate reports, that aren't about the files on disk; `record` refuses a verdict whose files changed since its packet; `log` marks stale verdicts. Verdicts already logged are untouched. Making CI fail on a stale verdict is `stale-verdict-gate`.
