---
id: decide-shared-body
title: "Decide: do humans move to the shared Quaternius body, and at which detail level?"
status: needs-user
kind: decision
targets: []
after: [spike-shared-base-body]
phase: C
branch: null
pr: null
updated: 2026-12-23
---
## Question

After playing the trial (`docs/trials/shared-base-body.md` → Play it): do you prefer character 1 or 2 to today's player, and which detail level should characters aim for?

## Options

1. **Shared body with artist-made outfits** (character 1's route), scripted rigid pieces only.
2. **Shared body with scripted clothes** (character 2's route).
3. **Neither:** try MPFB/MakeHuman, or generate whole outfits on the same skeleton.

Detail: retro (256 px), current rules (1024 px, colour texture only), or rich (2048 px with normal and ORM maps; changes the albedo-only rule and needs lighting work).

## Recommendation

Option 1 at the current rules. Character 1 is much closer to clothing than character 2, and rich adds little at the gameplay camera.
