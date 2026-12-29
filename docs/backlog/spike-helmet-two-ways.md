---
id: spike-helmet-two-ways
title: "Spike: one ornate helmet, by script and by live Blender"
status: in-review
kind: spike
targets: []
after: [decide-shared-body]
phase: C
branch: spike/helmet-two-ways
pr: 88
updated: 2026-12-29
---
## Goal

Find out whether driving Blender live through the MCP makes better sculpted shapes than writing a script and reviewing renders. Approved by the user on 2026-12-28.

## Scope

- One ornate dark-fantasy helmet that fits the shared body's head, from one written brief and one reference (concept A's style).
- **Route 1, script:** a headless generator, with the agent reviewing fixed-view renders between builds.
- **Route 2, live:** Blender MCP, looking and adjusting after each step. The result is then written down as a script that rebuilds it.
- A fresh agent per route, with the same brief, budget and time limit, and neither sees the other's work.
- No paid calls: no generated or cloud-rendered assets, and no asset libraries.

## Acceptance

- Both within the brief's triangle and texture budget, photographed on the character with identical lighting and views
- Time, tokens and rounds recorded for each, and whether route 2 can be rebuilt from its script
- The user picks from unlabelled photos; the result updates CLAUDE.md's asset routes

## Serves

The asset routes for armour, statues and creature parts.

## Outcome

2026-12-29, one helmet per route, a blind photo page (https://claude.ai/artifact/Gh7kNnuJgugJ4ERKdLFNP8). **The user picked the live one "really narrow, but slightly", and called it style preference more than quality.** Close enough to count as a tie, from one try each.

| | Script (A, `spike/helmet-a` f618b42) | Live (B, `spike/helmet-b` 393866e) |
|---|---|---|
| Minutes | 11.5 | 18 |
| Agent tokens | 203,000 | 214,000 |
| Look-and-fix rounds | 7 | about 12 |
| Triangles | 1,393 | 1,402 |
| Rebuilds from its script | byte for byte | byte for byte, and matches the live shape |

- The live agent shaped by sending code to Blender, so both routes were scripting. What differed was how it looked at its work.
- **Superseded the same day by the user:** one-off hero pieces are now shaped live first, and repeated ones stay scripted (the live-blender skill). This spike had concluded "script stays the default".
- The user on A: too tall a crest, and the brow jewel isn't symmetrical (it's the Line's notched insignia, drawn on purpose, but it read as a mistake); they liked the leather neck padding. "A palace guard may wear" A; B is "more of an adventurers helm".
- Both cut into the player's high collar in the run, attacks and dodge. Next: `helmets-to-ship`.
