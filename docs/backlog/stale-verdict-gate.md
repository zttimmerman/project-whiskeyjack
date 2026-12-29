---
id: stale-verdict-gate
title: "Fail CI when a shipped mesh's latest verdict is about an older build"
status: proposed
kind: chore
targets: []
after: [motion-review-mesh-hash]
phase: C
branch: null
pr: null
updated: 2026-12-29
---
## Goal

A mesh or clip that changed after its last verdict can't reach `main` without a new one.

## Scope

- `judge.py log` marks such verdicts STALE since `motion-review-mesh-hash`, but nothing fails. Add a check (`judge.py check`, run by CI's data lint) on each asset's latest mesh and motion verdicts.
- Decide what happens to verdicts that are already stale, or that name no hashes (every motion verdict before 2026-12-29): a baseline that only shrinks, like the warnings one, rather than re-judging everything.
- Decide whether a change to one clip should make every clip's motion verdict stale. The review measures the handovers between clips, so today's hashes cover the whole library.

## Acceptance

- Rebuilding a mesh without judging it again fails CI, and the message names the packet to rebuild

## Serves

Every character and prop. In the `line_soldier` case the verdicts came first and the rebuild a minute later, so refusing old evidence isn't enough by itself.
