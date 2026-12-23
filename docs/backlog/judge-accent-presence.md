---
id: judge-accent-presence
title: "Let the judge find small accent colours"
status: proposed
kind: fix
targets: []
after: []
phase: C
branch: null
pr: null
updated: 2026-12-23
---
## Goal

`palette_presence` in `scripts/judge.py` only counts colours covering at least 3% of the figure, so an accent such as a gold buckle always fails.

## Scope

- Let a brief mark a palette colour as an accent, and check accents with a smaller share floor.
- Characterization test on the four `player_look_*` packets first.

## Acceptance

- A present accent passes, a missing one still fails, and the saved verdict replays don't change otherwise.

## Serves

The asset judge.
