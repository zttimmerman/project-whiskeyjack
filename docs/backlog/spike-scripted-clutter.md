---
id: spike-scripted-clutter
title: "Spike: script props and level pieces in Blender instead of generating them"
status: in-review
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

## Scope

1. Four assets from parameterised, seeded, headless Blender generators: a crate, a brazier, a one-handed sword and a crypt wall piece. One shared helper module and one shared palette atlas.
2. Existing budgets, palette and albedo-only rules apply. Worn, heavy, dark-fantasy shapes; not toy-like.
3. Scripts check everything measurable (triangles, scale, pivot, holes, loose geometry, UVs, texture size, determinism on a re-run). Fixed-view renders are for looks only.
4. Two seeded variants of the crate and the wall piece, to show whether one script yields a family.
5. Compare in one picture with the KayKit crate and wall and the P1 Levy Blade.

Trial assets live only on the spike branch under `assets/trials/scripted_clutter/`. No paid calls. At most three fix rounds per asset.

## Acceptance

- Every asset passes the numeric checks, and a re-run reproduces it.
- A table per asset: fix rounds, triangles, elapsed time, and tokens where they can be measured.
- Photos for the user: a contact sheet, the comparison, and the four assets in Level 1's lighting.
- A recommendation on the CLAUDE.md rule, with wording. The user judges the look; the PR stays unmerged until then.

## Serves

`phase-c-cc0-kits`, `kit-replacement`, `player-sword`.

## Outcome so far

Scripts work for hard surfaces: four assets and two variants, 1 to 3 fix rounds each, all numeric checks passing and byte-identical rebuilds. Clearly closer to the target look than KayKit. Renders still had to be looked at: the checks first passed an upside-down relief. Waiting on `decide-scripted-clutter`. Write-up: `docs/trials/scripted-clutter.md`.
