---
id: decide-crypt-lighting
title: "Choose the light for the roofed crypt levels"
status: done
kind: decision
targets: [lvl_floor_luminance_min, read_char_contrast_min]
after: [level1-crypt-rebuild]
phase: C
branch: null
pr: null
updated: 2026-12-29
---
## Goal

Settle the light in Level 1, and whether the level lighting standard changes with it.

## Question

The scripted stone is darker than KayKit's. Under the art bible's standard light (cool key at 30°, energy 0.55, ambient 0.8) the rebuilt Level 1 misses both readability targets. `level1-crypt-rebuild` ships a different key: warm, 78° above the horizon, energy 1.45, with ambient at 0.5. Torches keep the standard's values. It lights the floor and leaves the walls dark, so the player reads dark on light and the skeletons light on dark.

| Level 1 | Darkest floor (≥ 0.05) | Lowest player contrast (≥ 1.3) | Lowest enemy contrast (≥ 1.3) |
|---|---|---|---|
| Before the rebuild | 0.050 | 1.03 | 1.45 |
| Rebuilt, standard light | 0.037 | 1.19 | 1.83 |
| Rebuilt, new light | 0.135 | 1.32 | 1.56 |

The cost: the floor is brighter and sandier than in the crypt room the user liked, which keeps the standard light.

## Options

- **Keep the new light** and write it into the art bible as the key for roofed interiors.
- **Standard light:** closest to the crypt room, and misses both targets.
- **In between** (key about 1.0, ambient 0.7): floor 0.10, player contrast 1.12 to 1.45 along the path before the exit. Moodier, and it misses 1.3 in most places.

## Recommendation

Keep the new light, then measure again when the shared-body player lands, since his colours change the contrast.

## Outcome

The user played it on 2026-12-29: keep it warm, "lighting looks great". Roofed crypt interiors use the warm key at energy 0.95 with ambient 0.5 (art bible, Rendering). Darkest floor 0.093. Player contrast is 1.52 or more along the route and 1.03 at the exit door, where his teal still separates him from the brown wood.
