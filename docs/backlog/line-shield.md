---
id: line-shield
title: "The son's shield looks like the Line's, and the player is told he has it"
status: in-progress
kind: asset
targets: []
after: [held-weapon-follows-slot, decide-elders-shield-look]
phase: gameplay-2
branch: asset/line-shield
pr: null
updated: 2026-12-30
---
## Goal

The user chose the Frontier Line's shield for Idrenna's reward (`docs/world/02-factions.md`: rectangular, with a notched teal square), and never found the shield in play.

## Scope

- A rectangular shield by script, old and worn, clear of him in every clip and readable from behind; its picture for the menu. Same item id; its name and text follow the model
- Play Idrenna's quest to its end: he gets the shield, and the screen says so

## Acceptance

- `tests/unit/test_quest_reward.gd`: the quest played by keys gives him the shield and a line on screen

## Serves

`docs/world/07-mvp-slice.md`, Reward.

## Outcome

- `line_shield`: 40 x 60 cm, five boards curved round the arm, an iron rim, the Notch chipped and repainted. It hangs 60 degrees round from the back of the arm, which clears him, but for a touch in the heavy attack and the death, and shows the paint from behind
- In the usual order he always got the shield, but nothing said so. Now a line under "Quest Complete!" does
- Two ways to miss it are fixed. If he put the dead down before he met Idrenna, the quest could never finish. With a full pack, the shield was lost
