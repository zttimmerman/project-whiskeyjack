---
id: audio-provenance
title: "Record and check every sound's source and loudness, and replace the five unrecorded ones"
status: proposed
kind: chore
targets: []
after: [sound-sources-spike, decide-sound-sources]
phase: gameplay-2
branch: null
pr: null
updated: 2026-12-31
---
## Goal

`sound-sources-spike` found that the five files in `assets/audio/` have no recorded source or licence, and that two of them can clip.

## Scope

- Audio entries in `assets/sources.json`: page, author, licence, date read, archive hash, and which shipped file came from which original
- One committed script that cuts, trims, matches loudness and writes the `.ogg`
- A CI check: every file in `assets/audio/` has an entry, an allowed licence, and loudness and peak inside its kind's limits
- CC0 replacements for the five, unless the user names their source
- A short skill section on finding, choosing and shipping a sound

## Acceptance

- The check's tests come first, and it fails on today's five files
- The user listens to the replacements

## Serves

`hit-sounds`, `enemy-tell-sounds`, `pickup-feedback`
