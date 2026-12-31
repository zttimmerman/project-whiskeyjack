---
id: the-long-wake
title: "Rename the Reach to the Long Wake, and write in the user's answers on the climax and endings"
status: done
kind: docs
targets: []
after: [world-ages-and-reaches]
phase: C
branch: docs/the-long-wake
pr: 123
updated: 2026-12-30
---
## Goal

The user renamed the Palewatch and answered the open world questions on 2026-12-30. They couldn't tell the second ending from the fourth.

## Scope

- The new name everywhere, with the old one refused by the lint. The frozen page isn't touched
- The user's answers in `docs/world/08-ages.md`; the orchestrator's five ideas marked PROPOSED (`decide-world-names`)
- The endings told by what happens to our world, and a drawing of the climax

## Acceptance

- The lint and its tests pass, and `08-ages.md` is no longer than before
- No game text says any of it

## Serves

`docs/world/08-ages.md`, and every quest and line written from it.

## Outcome

PR #123. The rename, the user's answers, the reworded endings and a drawing of the climax; the open ideas are in `decide-world-names`.
