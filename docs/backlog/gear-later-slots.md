---
id: gear-later-slots
title: "The slots that wait: gloves, a cloak, jewellery and a shirt"
status: proposed
kind: feature
targets: []
after: [gear-to-ship, cloaks-on-men]
phase: later
branch: null
pr: null
updated: 2026-12-30
---
## Goal

The hero's remaining slots, once the first six are played. The user, 2026-12-30: "cloaks and gloves are fine to descope as long as they sit on an epic/milestone somewhere."

## Scope

- **Gloves and bracers as a slot.** Today the gambeson includes its bracers. The tunic's cuffs fill the forearm, so a glove slot needs a rule for pieces that want the same space (the trial had one), or shorter cuffs
- **A cloak,** after `cloaks-on-men`
- **Jewellery and a shirt: not decided.** The user asked whether necklaces, rings and earrings show on the model or are slots only, as in WoW, and about a shirt slot. Suggestion: one necklace and two rings as slots that don't show on the model, no earrings, and a shirt later as a layer for looks only

A new slot is one word in `data/gear/slots.json`, plus a piece (asset-pipeline skill -> Clothes the hero can take off).

## Acceptance

- The user has answered the jewellery and shirt question
- Tests first for each new slot; old saves load
- Every full outfit measured inside its limits

## Serves

Design bible, "Gear": equipping must be visible and matter. Loot and traders.
