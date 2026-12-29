---
id: retire-shared-body-trial
title: "Remove the shared-body trial's scripts, scene and assets"
status: proposed
kind: chore
targets: []
after: [shared-body-production]
phase: C
branch: null
pr: null
updated: 2026-12-28
---
## Goal

`scripts/shared_body/` replaces `scripts/tools/trials/shared_body/`, `assets/trials/shared_body/` and `SharedBodyTrial.tscn`.

## Scope

- remove the trial's files, keeping `docs/trials/shared-base-body.md` with a pointer to the pipeline version

## Acceptance

- CI is green and nothing references the removed files

## Serves

Repository size and clarity.
