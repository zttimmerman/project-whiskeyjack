---
id: decide-ui-look
title: "Pick the UI's look: plain panels, iron and leather, or parchment"
status: done
kind: decision
targets: []
after: []
phase: gameplay-2
branch: null
pr: 107
updated: 2026-12-30
---
## Goal

Pick the look the dialogue box, the prompt and every later menu share: plain panels, iron and leather, or parchment.

## Outcome

**Iron and leather** (the user, 2026-12-30), from photos of all three in the crypt. Parchment is only for things that are paper in the world: the quest log, letters, maps and notes. On ordinary screens it was the brightest thing in a dark room.

`UiTheme.current()` is iron and leather, `UiTheme.paper()` is parchment, and the plain look is gone. The HUD and the old menus change with `inventory-menu`.
