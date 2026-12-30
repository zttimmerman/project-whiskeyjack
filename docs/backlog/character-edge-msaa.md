---
id: character-edge-msaa
title: "Try 4x MSAA for the jagged outlines of people and props"
status: proposed
kind: spike
targets: []
after: []
phase: C
branch: null
pr: null
updated: 2026-12-29
---
## Goal

Outlines are jagged at talking distance, because the project draws with no anti-aliasing. In the hair pilot, 4x MSAA switched on for a photo made faces, collars and hair ends visibly cleaner, and halved the near-black pixels in most hair. It did not stop thin locks from speckling, so it's no substitute for wide shapes.

## Scope

- Measure the frame time with and without it in the crypt and in Level 1, at the resolutions we target
- Compare the look on a photo page: it also softens the PS2 to PS3 edge, which is the user's taste to judge
- Change the project setting only if the user wants it

## Acceptance

- Frame times and photos, off, 2x and 4x, and the user's answer

## Serves

How people read at talking and play distance.
