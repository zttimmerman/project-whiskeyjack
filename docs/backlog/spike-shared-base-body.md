---
id: spike-shared-base-body
title: "Spike: one shared base body, with outfits fitted to it"
status: done
kind: spike
targets: []
after: []
phase: C
branch: spike/shared-base-body
pr: 78
updated: 2026-12-28
---
## Goal

Find out, for free, whether the Quaternius CC0 bodies and outfits can carry every human character on one skeleton and one animation set.

## Outcome

Yes, with artist-made outfits (PR #78, `docs/trials/shared-base-body.md`). Character 1 (Ranger outfit, 14,762 triangles) was chosen; scripted soft clothes (character 2) were rejected. Two limits were missed: stretch in character 1's death clip (+17.3% against 15%), and the skin check wasn't strictly zero (18 pixels at worst). `shared-body-production` fixes them.
