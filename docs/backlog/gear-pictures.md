---
id: gear-pictures
title: "Pictures of the clothes in the inventory"
status: in-review
kind: asset
targets: []
after: [inventory-at-scale, gear-to-ship]
phase: gameplay-2
branch: feature/gear-to-ship
pr: 115
updated: 2026-12-30
---
## Goal

The clothes `gear-to-ship` adds have models but no `Item.icon`, so the inventory shows each as its slot's plain symbol. A tunic and a gambeson look the same in the chest slot.

## Scope

- One line per item in `scripts/tools/make_item_icons.gd`, and `icon` in each `.tres`
- Skinned pieces are photographed in their rest pose

## Acceptance

- Every worn item that has a model has a picture, told apart at 1280x720

## Serves

`inventory-at-scale`, `gear-to-ship`

## Outcome

Done with `gear-to-ship` (PR #115): all six pieces have pictures. The Elder's Shield has no model yet, so it keeps the chest symbol.
