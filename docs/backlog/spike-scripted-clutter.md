---
id: spike-scripted-clutter
title: "Spike: script props and level pieces in Blender instead of generating them"
status: done
kind: spike
targets: []
after: []
phase: C
branch: spike/scripted-clutter
pr: 75
updated: 2026-12-23
---
## Goal

Measure whether Opus 5.6 can write good dark-fantasy clutter as committed Blender scripts, with fewer tokens and less human checking than generating it. Approved by the user on 2026-12-23. This is a deliberate, trial-only exception to CLAUDE.md's rule against hand-coding complex meshes.

## Outcome

PR #75. A crate and a wall in two variants each, a brazier and a sword, in at most three fix rounds, all inside existing budgets. The worker took about 20 minutes and no credits. The user preferred the look by a wide margin. Weak points went to `scripted-crypt-set`: repeated walls, inked stone edges, the cross-like niche figure, a plain sword and a static flame.
