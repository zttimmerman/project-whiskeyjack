---
id: watch-that-holds-a-line
title: "An enemy that stands in ranks and fights only if you cross its line"
status: proposed
kind: feature
targets: []
after: [decide-world-names, barrow-levy-rework]
phase: later
branch: null
pr: null
updated: 2026-12-30
---
## Goal

The Watch (`docs/world/08-ages.md`, "The two kinds of dead") are soldiers who still have their souls. They hold a line and don't hunt. The first time the hero crosses it and cuts them down should feel like any other fight, and turn out to have been wrong.

## Scope

- **A levy that holds:** it stands in rank, watches him, and attacks only past a line. It goes back to its place when he steps away, and never chases. Today every `BaseEnemy` chases whoever it sees
- **In Act I, one group seen from a distance,** standing in ranks, that lets him pass if he keeps away. Nobody explains it
- **Something a careful player can notice later:** they fight in order, and make room for their fallen. Not a glow or a label
- **A way past without fighting,** so that killing them was a choice
- **Counting them:** how many the player has put down, saved, for the endings to use

## Acceptance

- The user approves the two kinds of dead first
- Tests for the line, the return to rank and the count, and a replay that walks past a rank unharmed

## Serves

The late discovery in `docs/world/08-ages.md`, section 5.
