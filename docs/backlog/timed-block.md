---
id: timed-block
title: "A block raised just in time staggers the attacker"
status: proposed
kind: feature
targets: []
after: [blocking]
phase: gameplay-2
branch: null
pr: null
updated: 2026-12-31
---
## Goal

`blocking` left this for a later step: raising the guard just before a blow lands stops it whole and opens the attacker up, so that timing pays more than holding the button. An ordinary block hardly pays against two levies (`blocking`, Outcome).

## Scope

- A short window after the guard is up; its length is play-tested. Holding the button early doesn't count
- The attacker staggers, and the block has its own cue, apart from an ordinary one
- The simulated fights get a bot that times its blocks

## Acceptance

- Tests first: inside the window, just outside it, arrows, and a guard that was already up

## Serves

Design bible §3, blocking
