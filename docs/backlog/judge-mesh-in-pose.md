---
id: judge-mesh-in-pose
title: "Show the mesh judge a shared-body character in their own pose"
status: proposed
kind: chore
targets: []
after: [keeper-robe]
phase: C
branch: null
pr: null
updated: 2026-12-29
---
## Goal

The mesh judge stops escalating clothes that only look wrong with the arms straight out. Every garment from `clothing-kit` is fitted to a pose, so each would escalate, as `keeper_idrenna` did.

## Scope

- Add front, back and both side views in the first frame of the character's idle to the mesh packet for `shared_body` assets. The left side has no view today, so the judge missed a patch.
- Tell the judge which views the game shows.

## Acceptance

- Idrenna's mesh packet holds the posed views, and a fresh judge no longer raises the rest pose as major

## Serves

`clothing-kit` and every generated garment.
