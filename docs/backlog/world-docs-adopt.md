---
id: world-docs-adopt
title: "Move the approved world draft into the world docs"
status: done
kind: docs
targets: []
after: [decide-world-draft]
phase: C
branch: null
pr: 110
updated: 2026-12-30
---
## Goal

Move the approved world into `docs/world/`.

## Outcome

Done in PR #110, with the approval. `08-ages.md` is the author's truth, and `00`–`07`, the glossary (cap raised from 25 to 30), `canon.json`, the lore skill and the shield's name follow it. "Elder" and "Stillreach" are retired, and the lint refuses both in game text and in the world docs.

Left as they are, because only code sees them: the `VillageElder` node, `village_elder.dialogue` and `_on_elder_reward`.
