---
id: adjust-keybinds
title: "Better default controls, and a screen to change them"
status: proposed
kind: feature
targets: []
after: []
phase: gameplay-2
branch: null
pr: null
updated: 2026-12-31
---
## Goal

The user, 2026-12-31, mid-playtest, after asking which key the heavy attack is: "we should add a backlog item to adjust controller/keybinds."

The heavy attack is only on K and the pad's X, so a mouse player has to let go of the mouse for it. Nothing in the game lists the controls or lets a player change them.

## Scope

1. **Defaults, first and small:** the heavy on right click, keeping K. Review the pad's layout as a whole: light A, heavy X, dodge B, interact Y, lock-on right stick, inventory Back
2. **A Controls page in the pause menu:** every action with its key and its pad button, in the shared theme
3. **Rebinding:** pick an action, press the new key or button. A clash is named and swapped, never silently shared; one button puts the defaults back. Saved in the player's settings, not in `save.json`

`inventory-pad-keys` covers the inventory's own pad buttons, and hints that follow the device last used. Do it before or with part 2.

## Acceptance

- Tests first: right click lands a heavy; a rebinding works at once, survives a restart, and resets; a clash can't leave an action with nothing bound; `test_input_bindings.gd` still passes
- On-screen key names follow the change (`scripts/ui/KeyNames.gd`)
- Menus still open and close with whatever is bound, and Escape always gets out of the Controls page

## Serves

Every action in the Input Map, the pause menu
