---
id: decide-gear-slots
title: "Which gear slots does the hero get, and how many triangles may he wear?"
status: needs-user
kind: decision
targets: []
after: [spike-swappable-gear]
phase: C
branch: null
pr: null
updated: 2026-12-30
---
## Question

1. Which slots does the hero have, besides the weapon?
2. His limit is 15,000 triangles. In the gambeson he's at 14,953, so a helmet or a cloak goes over it. Does the hero get a higher limit?

## Options

**Slots**
- **A:** helmet, chest, legs, boots, belt now; gloves and cloak later
- **B:** all seven at once
- **C:** today's three (helmet, chest, boots), with trousers and belt fixed

**Triangles**
- **A:** a higher limit for the hero only, for example 20,000. There's one of him, and villagers keep 15,000
- **B:** keep 15,000 and thin the gambeson and boots to make room, which costs detail

## Recommendation

A and A. Gloves can't be worn with the tunic, whose long cuffs fill the forearm, so they'd often be greyed out. The cloak doesn't sit right on men yet (`cloaks-on-men`). Both fit in later without redoing anything. Numbers: `docs/trials/swappable-gear.md`.
