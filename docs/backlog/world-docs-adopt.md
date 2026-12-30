---
id: world-docs-adopt
title: "Move the approved world draft into the world docs"
status: proposed
kind: docs
targets: []
after: [decide-world-draft]
phase: C
branch: null
pr: null
updated: 2026-12-30
---
## Goal

Once the user approves the draft (`decide-world-draft`), it becomes canon and the draft folder goes away.

## Scope

- Apply `docs/world/draft/what-changes.md` to `docs/world/00`–`07`, the two items and `NPC.tscn`'s default name, with the user's edits
- Move `the-ages.md` to `docs/world/08-ages.md`, without its daggers. Move the draft's diagrams beside it, and never edit the user's frozen copy, `docs/world/diagrams/ages-and-reaches.html`
- In `docs/world/canon.json`, turn each `pending` status into the real one and update the sources. The check then fails on every leftover "Elder"
- Make the Longsteps' height agree: the docs say both chest-high and taller than a person
- Remove the draft notes from the lore skill, but keep "Before the twist" and point it at the new file
- Start checking "Death" as a name, and find a rule for the ordinary word
- Add the tone rule to `00-tone.md` as written there

## Acceptance

- `python3 ci/data_lint.py` passes with nothing `pending`
- The glossary still has 25 entries

## Serves

Every quest and dialogue, `barrow-levy-rework`.
