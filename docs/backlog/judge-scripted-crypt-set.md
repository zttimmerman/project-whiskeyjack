---
id: judge-scripted-crypt-set
title: "Judge the scripted crypt room and decide whether it goes into the levels"
status: needs-user
kind: decision
targets: []
after: [scripted-crypt-set]
phase: C
branch: null
pr: null
updated: 2026-12-23
---
## Question

Does the scripted crypt set (`docs/trials/scripted-crypt-set.md`) look right, and should it replace the KayKit pieces in Level 1 and Level 2?

## Options

- **Approve:** the rollout becomes a package per level. Geometry, collision and navmeshes change, so replay baselines will move.
- **Approve with changes:** list them; the pieces are rebuilt from their briefs.
- **Keep it a trial:** the levels stay as they are.

## Recommendation

Approve, Level 1 first. Walk the room before deciding: movement, the fires and the camera in the side chamber don't show in photos.
