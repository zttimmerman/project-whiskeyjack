---
id: quest-log-parchment
title: "The quest log on parchment, by keys"
status: proposed
kind: feature
targets: []
after: [inventory-menu]
phase: gameplay-2
branch: null
pr: null
updated: 2026-12-30
---
## Goal

The quest log is the last screen in the old plain blue, with nothing usable by keys. The user's rule (`decide-ui-look`): parchment for things that are paper in the world, and the quest log is one.

## Scope

- `UiTheme.paper()`, with the row styles `inventory-menu` added to both themes
- The inventory's way of working: opens on the first quest, up and down or a click choose, the keys are on screen
- Remove Overcast Blue's quest log note from the art bible

## Acceptance

- Tests first, by real keys: opens with a quest chosen, works with none, closes with L and Esc
- Photos at 1280x720 and 1920x1080, with the longest quest text, looked at before the user sees them

## Serves

Quests (design bible §6), UI and feedback (§7).
