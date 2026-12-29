---
id: spike-garment-two-ways
title: "Spike: one long garment, by script and by live Blender"
status: done
kind: spike
targets: []
after: [keeper-idrenna-character, spike-helmet-two-ways, keeper-posture]
phase: C
branch: asset/keeper-robe
pr: 96
updated: 2026-12-29
---
## Goal

Find out whether AI tooling can grow the wardrobe beyond the two free outfits, before every NPC looks related. Approved by the user on 2026-12-29.

## Outcome

Both worked, for free, and the user chose from an unlabelled page on 2026-12-29: https://claude.ai/artifact/Wq2Bx8CXiERD8rJ2Fyc7yy

| | A: script (`spike/garment-a`, 2646dd8) | B: live (`spike/garment-b`) |
|---|---|---|
| Time | about 30 min | about 28 min |
| Rounds | 9 photo rounds | 9 live looks and 6 game-light builds |
| Tokens | 310,000 | 300,000 |
| Triangles, garment | 5,663 | 5,060 |
| Stretch against the artist's, idle / walk (limit 1.15) | 0.89 / 0.89 | 1.04 / 1.06 |

- **The user's pick:** A's design (they like the patches), with B's folds, which they judged technically better. They want new clothes started live, and a kit for making and improving versions of basic clothing.
- **What made B's folds:** Blender's cloth simulation on the hanging skirt only. A's are mostly painted. Simulating the shoulder layer crumpled it; laying it geometrically worked.
- **What the kit reuses from A:** measuring the posed body, body-to-thigh weights, pushing clear of every clip frame, cords, patches, and dropping covered parts. Move cloth only straight outwards: pushing along surface normals crumpled it.
- **Known limit:** the skirt follows bones, so a long hem looks stiff over a lifting heel.

The finished robe is `keeper-robe`, in the same PR as this. Next: `clothing-kit`.
