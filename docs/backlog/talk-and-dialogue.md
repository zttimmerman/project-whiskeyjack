---
id: talk-and-dialogue
title: "Easy to start a conversation, and a dialogue box that looks good and works by keys"
status: in-progress
kind: feature
targets: []
after: []
phase: gameplay-2
branch: feature/talk-and-dialogue
pr: null
updated: 2026-12-30
---
## Goal

The user, 2026-12-30: "dialogue being easier to activate and looking good to key through". Today it's neither:

- `Player.interact()` casts one thin ray, 2 m, from the character's facing at a fixed height. The design bible (Camera, "Modes") says interaction uses the **camera's** forward ray, and it requires an on-screen interact prompt (Quests, "The hub"; UI and feedback). There is none
- Dialogue choices never take keyboard focus, so they can only be clicked

## Scope

- **Picking the target:** the nearest suitable thing in reach that's roughly where the camera or the character faces, with walls in between ruling it out. It works for people, pickups that need a key, and everything else that has `interact()`
- **A prompt** that names the key and the action ("F  Talk to Idrenna"), only when the key would do something
- **The dialogue box:** keys and mouse both do everything. Interact advances; up and down (arrows, W and S) and number keys pick a choice; the current choice is clearly marked. The press that ends a line never picks a choice by accident, and the one that ends the talk never starts it again
- **A shared UI theme** (one resource) in the art bible's chunky bordered style and palette, used by the dialogue box and the prompt. The inventory, pause menu, quest log and HUD move onto it in their own items

## Acceptance

- Tests first for target choice (nearest, facing, wall between, out of reach), the prompt's text and visibility, and every key in the dialogue box
- A replay scenario walks up to Idrenna with ordinary movement, not lined up exactly, and talks through her dialogue by keys alone
- Text fits its box at 1280x720 and 1920x1080, with the longest line and the most choices in the data
- The user sees two looks on a photo page, then plays it once

## Serves

Every quest and NPC; `inventory-menu`.
