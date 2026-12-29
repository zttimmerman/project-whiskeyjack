---
id: asset-route-gate
title: "Refuse to print a paid Tripo command unless the brief records why the free routes don't fit"
status: done
kind: chore
targets: []
after: []
phase: C
branch: chore/asset-route-gate
pr: 84
updated: 2026-12-29
---
## Goal

The asset route is enforced by code, not only by the skill: scripts for props and level pieces, the shared body for humans, sourced CC0 meshes next, and Tripo only as a recorded fallback.

## Scope

- `scripts/pipeline.py` refuses to print a paid `tripo` command (concept, refine, variants, multiview, model, rig) unless the brief has `tripo_reason`: one non-empty line saying why the free routes can't make the asset. Exit 1, naming the skill's route table and the free routes.
- Shipped assets keep working without the key. Their briefs aren't edited, because a brief's hash is a stage input.
- Both skills say when to give up on a free route, and that the reason doesn't replace the user's credit confirmation.

## Acceptance

- `tests/tools/test_tripo_gate.py` (in CI) covers: refused without a reason at every paid step, allowed with one, scripted and sourced briefs unaffected, assets with a mesh on disk unaffected.
- No committed brief or manifest changes.

## Serves

The user's rule that asset creation is deterministic, with Tripo as the fallback (`docs/decisions.md`, 2026-12-28). No design-bible target.

## Outcome

Merged in PR #84 on 2026-12-29. `pipeline.py` prints no paid `tripo` command until the brief has a `tripo_reason`. It checks that a reason exists, not that it's a good one.
