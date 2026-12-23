---
id: spike-target-look
title: "Spike: a target look from the Souls series and The Witcher (dark epic fantasy)"
status: done
kind: spike
targets: []
after: []
phase: C
branch: docs/target-look
pr: 60
updated: 2026-12-23
---
## Goal

The user named their reference games on 2026-10-05: the Souls series (especially Elden Ring) and The Witcher, a "dark epic fantasy" look that fits Malazan. Find what that look is made of, set it against the art bible, and give the user concept variants and a style anchor to choose from. Look-dev C showed that the concept drives the look more than the model tier, so this spike starts at the concept.

## Outcome

- **Rules (PR #60):** the dark-epic-fantasy style, prompt block and silhouette rules were adopted on 2026-10-08.
- **Concepts (60 credits):** four variants, results in `docs/trials/target-look.md` section 4. The user chose **A, the Witcher-style gambeson** as the style anchor on 2026-12-23.
- **Step 5 (model and rig the winner) was not run.** `spike-shared-base-body` replaces it: the player gets built from a shared body, not generated whole.
