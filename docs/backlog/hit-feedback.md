---
id: hit-feedback
title: "Hit flash, enemy health bar, player flinch; no hit effects on dodged hits"
status: done
kind: feature
targets: []
after: []
phase: gameplay-2
branch: feature/hit-feedback
pr: 118
updated: 2026-12-30
---
## Goal

Every hit reads (§3 feedback, proposed).

## Outcome

Merged as PR #118: the flash, the enemies' health bar, the hero's flinch, and no effects on a dodged hit. The user played it: the bar and the idea of a flash stay, the flash on the hero looks "a bit too ghosty", and a hit should
interrupt his swing. Both are in `combat-feel-2`.
