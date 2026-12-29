---
id: decide-shared-body-triangles
title: "Decide: how do pack outfits fit the triangle budget?"
status: needs-user
kind: decision
targets: []
after: [decide-shared-body]
phase: C
branch: null
pr: null
updated: 2026-12-23
---
## Question

The Ranger with the free head is about 30,000 triangles before hidden faces are removed. The trial reached 14,762 by automatically reducing rigged parts, which CLAUDE.md forbids ("a rigged mesh is never decimated"). Which rule gives way if the shared body ships?

## Options

1. **Allow scripted reduction for sourced outfit parts,** with the stretch and photo checks as the gate, and set a character budget near 15,000.
2. **Raise the character budget to about 28,000** and never reduce. Frame time with several such characters hasn't been measured.
3. **Keep both rules** and use only outfits that already fit.

## Recommendation

Option 1. The visible cost in the trial was small, mostly boot and bracer detail.
