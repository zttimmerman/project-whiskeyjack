---
id: dual-wielding
title: "A second weapon in the off hand, unlocked by progression"
status: proposed
kind: feature
targets: []
after: [combat-feel-2]
phase: gameplay-2
branch: null
pr: null
updated: 2026-12-31
---
## Goal

He can fight with a blade in each hand once he has earned it (user, 2026-12-30: "should be able to dual wield, unless we want to lock that behind progression").

## Scope

- unlocked by progression. What unlocks it is the user's choice, so it needs a question first
- a rule for the off hand: which weapons fit there, and what the second one adds to his damage. Today the slot takes only what `data/gear/slots.json` lists, and a weapon always goes in the weapon slot
- **right click swings the left blade** (`blocking`: each mouse button is a hand). Two blades can't block, which is what they cost; he dodges instead. Both buttons together, a flurry, is a later step
- his left-hand blade gets its own hitbox, opened on its own contact mark. The left fist's works the same way (`Player.gd`)
- clips: **neither CC0 pack we have holds a dual-wield clip.** The nearest are one-handed: `Sword_Regular_A/B/C`, `Sword_Dash` and `Sword_Heavy_Combo` (UAL2). Options are a mirrored `Sword_Regular_B` for the left hand (built by the animation library script, to be tried), the paid Pro packs, or another CC0 source. Anything paid is the user's decision

## Acceptance

- before it's unlocked, a second weapon can't go in the off hand
- each blade hits on its own contact frame, and the menu's Attack says what both do together
- old saves and the shield keep working

## Serves

§6 progression, §3 combat.
