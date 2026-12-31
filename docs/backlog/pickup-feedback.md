---
id: pickup-feedback
title: "Show what the player picked up, and when a pickup can be taken"
status: proposed
kind: feature
targets: []
after: [level1-spoke-spacing]
phase: gameplay-2
branch: null
pr: null
updated: 2026-12-30
---
## Goal

`scenes/items/ItemPickup` (level1-spoke-spacing) adds its item to the inventory silently: no "Found: Health Potion" line and no sound. (The interact prompt came with `talk-and-dialogue`.) The payoff should read as one.

## Scope

- A HUD line on `picked_up` (the item's name)
- A pickup sound through `AudioManager.play_ui` if a CC0 one fits; no paid assets
- A cue that reads from across a room: the scripted bottle (level1-leftover-props) is dark and small from about 15 m, on a crate of the same tone
- Whether a full inventory says so is a design question for the user. Since `talk-and-dialogue` it shows no prompt then

- `HUD.show_notice(text)` exists since `line-shield` (the quest reward uses it): the pickup only has to call it

## Acceptance

- Taking the side room's potion shows its name and plays a sound

## Serves

Design bible §4 (a payoff in sight after a fight).
