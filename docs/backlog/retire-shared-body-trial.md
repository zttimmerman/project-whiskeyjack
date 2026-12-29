---
id: retire-shared-body-trial
title: "Remove the shared-body trial's scripts, scene and assets"
status: ready
kind: chore
targets: []
after: [shared-body-production]
phase: C
branch: null
pr: null
updated: 2026-12-29
---
## Goal

`scripts/shared_body/` replaces `scripts/tools/trials/shared_body/`, `assets/trials/shared_body/` and `SharedBodyTrial.tscn`.

## Scope

- remove the trial's files, keeping `docs/trials/shared-base-body.md` with a pointer to the pipeline version

- also remove `line_soldier_detail`, the candidate idle library and `PlayerCompare.tscn`, and set the art bible's 15,000 as settled (`decide-player-detail-and-stance`). Keep `player.glb` until the user says otherwise

## Acceptance

- CI is green and nothing references the removed files

## Serves

Repository size and clarity.
