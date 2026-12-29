---
id: scripted-crypt-set
title: "Build one full scripted crypt set to replace KayKit in a room"
status: done
kind: asset
targets: []
after: [decide-scripted-clutter]
phase: C
branch: asset/scripted-crypt-set
pr: 79
updated: 2026-12-28
---
## Goal

Build a crypt room with no KayKit in view from seeded generators, to show the approach holds for a whole set.

## Outcome

32 pieces from 9 generators and a walkable room (PR #79, `docs/trials/scripted-crypt-set.md`); every piece passes the checks and rebuilds byte for byte. About 40 minutes and 204K subagent tokens, no credits. The user approved the look. Known gaps go to `level1-crypt-rebuild`: no ceiling, weak player contrast, look-alike barrels, crates and pillars, unlit candles, and the camera forced overhead in the 4 m side chamber.
