---
id: talk-and-dialogue
title: "Easy to start a conversation, and a dialogue box that looks good and works by keys"
status: done
kind: feature
targets: []
after: []
phase: gameplay-2
branch: feature/talk-and-dialogue
pr: 107
updated: 2026-12-30
---
## Goal

Easy to start a conversation, and a dialogue box that looks good and works by keys. The user, 2026-12-30: "dialogue being easier to activate and looking good to key through".

## Outcome

PR #107, played and approved by the user on 2026-12-30.

- **Starting a talk:** `InteractFinder` takes the nearest thing within 2.2 m that the camera or the body roughly faces, with no wall between. It reaches Idrenna in 82% of on-screen moments nearby, against 34% with the old ray
- **A prompt** names the key and the action, and the whole conversation works by keys or mouse
- **Iron and leather** is the look of every menu, parchment only for paper (`decide-ui-look`)
- The whole UI now scales with the window; the user found the text and the health bar a good size
- **Left:** prompts name keyboard keys on a gamepad, the box covers a speaker from the waist down, and the HUD and old menus take the new look in `inventory-menu`
