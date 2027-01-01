---
id: audio-provenance
title: "Record and check every sound's source and loudness, and replace the five unrecorded ones"
status: done
kind: chore
targets: []
after: [sound-sources-spike, decide-sound-sources]
phase: gameplay-2
branch: feature/hit-sounds
pr: 132
updated: 2026-12-31
---
## Goal

`sound-sources-spike` found that the five files in `assets/audio/` have no recorded source or licence, and that two of them can clip.

## Outcome

PR #132. All 48 sounds are built by `scripts/audio/build_sounds.py` with their source in `assets/sources.json`, and CI checks licence, bytes and loudness (`ci/check_sounds.py`). The five unrecorded files are gone. How to add one: the `sound` skill.
