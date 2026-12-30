---
id: cape-over-hanging-arms
title: "Keep a sleeve from breaking through a cape's edge in the walk"
status: ready
kind: fix
targets: []
after: [keeper-robe]
phase: C
branch: null
pr: null
updated: 2026-12-29
---
## Goal

Idrenna's right upper arm stays under her shoulder cape in the walk. It breaks through the trimmed edge by up to 2.8 cm at the back of the arm. Her idle is clean, and she only stands in the game today, so it shows only once she walks.

**Must be done before Idrenna first walks in the game.** The user approved the robe on that condition, 2026-12-29: "Yes approved, if we fix the walk issue later." Any item that makes her walk lists this one in `after`.

## Scope

- The cape is fitted over folded arms, and four bones a point can't also wrap it round hanging ones. `keeper-robe` used its three rounds: the cut 3 cm shorter at the sides halved it, 7 cm shorter lost the cape's shape, and pushing the weights harder broke it into plates.
- Try next, cheapest first: fit the cape in a pose between the two clips; a slit over each arm; hiding the sleeve triangles that only the walk brings through.
- Also look at the cut ends of her sleeves at the shoulders in the walk. They show in T-pose and her cape covers them in idle; nobody has checked the walk (judge mesh-5, accepted by the user for now, 2026-12-29).
- The motion review's `poke_through` compares with the nearest point in the rest pose, so it flags a forearm folded in front of a cape (9 cm in her idle, where nothing crosses). Count crossing triangles instead, and add that to the build's garment report.

## Acceptance

- No sleeve triangle crosses the cape by more than 1 cm in either clip, from a measure the build writes to the manifest
- No cut sleeve end shows in the walk
- The idle photos are unchanged at play distance

## Serves

Idrenna, and every cape or shawl from `clothing-kit`.
