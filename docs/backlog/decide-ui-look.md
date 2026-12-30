---
id: decide-ui-look
title: "Pick the UI's look: plain panels, iron and leather, or parchment"
status: needs-user
kind: decision
targets: []
after: []
phase: gameplay-2
branch: null
pr: null
updated: 2026-12-30
---
## Question

Which look should the dialogue box, the prompt and every later menu have? All three share one layout and differ only in the theme (`scenes/ui/themes/`). B and C use small textures and a serif font, which goes beyond the rule "chunky bordered panels, Godot's default font".

## Options

- **A, plain** (shipped until you choose): dark navy, the HUD's blue border, Godot's font
- **B, iron and leather:** a worn iron edge with corner plates and a stitched strip, a dark quiet middle, bone text, gold names
- **C, parchment:** an aged sheet with browned edges and dark ink

To play one: start the game with `WHISKEYJACK_UI_THEME=b` (or `c`) in the environment.

## Recommendation

See PR #107 for the photos. After the choice: keep one theme as `SHIPPED` in `scripts/ui/UiTheme.gd`, and delete the other two and the override. If A wins, also delete `assets/fonts/alegreya/`, `assets/textures/ui/`, `scripts/tools/make_ui_textures.py` and its CI step. If B or C wins, the art bible's and CLAUDE.md's font and panel rules change with it.
