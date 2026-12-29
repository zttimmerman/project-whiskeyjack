---
id: enemy-player-lookup-order
title: "Let enemies find the player whatever the scene order"
status: proposed
kind: fix
targets: []
after: []
phase: gameplay-2
branch: null
pr: null
updated: 2026-12-23
---
## Goal

An enemy placed before the Player in a scene fights like any other.

## Scope

`BaseEnemy._ready()` looks the player up once. If the enemy comes first in the scene, the player isn't in the tree yet, `_player` stays null and the enemy stands idle for good, with no warning. Found building the crypt room, where the first layout had two enemies that never moved. Look the player up again when it's missing.

## Acceptance

- A test with the enemy first in the tree fails before the fix and passes after it.
- Replay metrics don't move.

## Serves

Level building; no design-bible target.
