---
id: helmets-to-ship
title: "Turn both trial helmets into game assets"
status: proposed
kind: asset
targets: []
after: [spike-helmet-two-ways, spike-swappable-gear]
phase: C
branch: null
pr: null
updated: 2026-12-29
---
## Goal

The two helmets from `spike-helmet-two-ways` become wearable, each where the user said it fits: B as an adventurer's helm for the player, A for a guard or officer.

## Scope

- Bring `spike/helmet-a` and `spike/helmet-b`'s `build_helmet.py` into the pipeline as scripted, rigid pieces bound to the Head bone.
- **A:** lower the crest and make the brow badge symmetrical. **B:** add leather neck padding like A's, and different wear on the left and right.
- **Collar:** both cut into the player's high collar when he moves. Give him a lower collar while a helmet is worn, and hide hair the helmet covers.
- Equipping one in the inventory shows it on the player.

## Acceptance

- No helmet triangle cuts into the collar in any player clip at the gameplay camera
- The user sees both on a photo page (`scripts/review/worn_photos.tscn` takes the photos)

## Serves

Armour variety on the shared body.
