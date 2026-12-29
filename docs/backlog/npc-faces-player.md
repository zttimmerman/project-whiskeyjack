---
id: npc-faces-player
title: "NPCs turn to the player when he comes close"
status: proposed
kind: feature
targets: []
after: [keeper-idrenna-character]
phase: C
branch: null
pr: null
updated: 2026-12-29
---
## Goal

Keeper Idrenna faces whoever she's talking to. The capsule had no front; she does, and she's fixed towards where the player starts, so walking round her gets her back.

## Scope

- `scenes/npcs/NPC.gd`: while the player is in the talking range, turn the `Model` node towards him at a limited rate. The body and its collision don't turn. Test first.
- The turn finishes before the dialogue pauses the game, or keeps going while it's paused.

## Acceptance

- Talked to from any side, she faces the player within half a second; dialogue, quest and collision tests pass

## Serves

Every NPC. Found in `keeper-idrenna-character`.
