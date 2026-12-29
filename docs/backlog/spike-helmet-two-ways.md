---
id: spike-helmet-two-ways
title: "Spike: one ornate helmet, by script and by live Blender"
status: ready
kind: spike
targets: []
after: [decide-shared-body]
phase: C
branch: null
pr: null
updated: 2026-12-28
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
