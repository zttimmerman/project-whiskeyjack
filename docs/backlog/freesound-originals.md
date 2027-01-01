---
id: freesound-originals
title: "Use the Freesound originals the user downloaded: a blade on flesh, and a fist's swing"
status: in-progress
kind: feature
targets: []
after: [hit-sounds, audio-provenance]
phase: gameplay-2
branch: feature/freesound-originals
pr: null
updated: 2026-12-31
---
## Goal

The user asked for 22 and 23 mixed for a blade on flesh, and loves 06 for a punch's swing. Both needed originals from Freesound, which the user has now downloaded.

## Scope

- At least three flesh takes from 22 and 23, without the metal the user heard in 22
- 06 joins the fist's swings
- The hero stays one man: 12, 16 and 17 don't ship

## Acceptance

- Each sound's own page says CC0 on the day
- The user listens

## Serves

Design bible §3, feedback on every hit

## Outcome

Built 2026-12-31. All four pages read say CC0. Four flesh takes mix both recordings, with 22 cut off above 2 to 3 kHz, since its ring sits at 4.7 to 6.4 kHz. Chosen by measurement and not heard by an agent: `decide-new-sounds` asks.
