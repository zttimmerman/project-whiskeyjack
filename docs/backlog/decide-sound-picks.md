---
id: decide-sound-picks
title: "Which of the 30 candidate sounds fit the game"
status: done
kind: decision
targets: []
after: []
phase: gameplay-2
branch: null
pr: null
updated: 2026-12-31
---
## Goal

Which numbers fit a punch landing, a punch swing, an effort grunt, a hurt cry, a sword on flesh and a bone breaking? The list, with sources, is in `docs/trials/sound-sources.md`. No agent has listened to them.

## Options

Give the numbers you like for each, or "none of these". Most packs hold more takes than the page shows.

## Recommendation

None on quality, since they were only measured. For the hero, listen first to 09, 10 and 15: by their file names they're one man, so his grunts and cries would match.

## Outcome

Answered 2026-12-31, number by number: the table is in `docs/trials/sound-sources.md` → The user's verdicts. In short: 02 without its air for a punch, 05 and 06 for its swing, 07 and 08 as a blade's swing, 09, 10 and 12 for effort, 15 for being hit, 20 and 21 for death, 22 and 23 mixed for flesh, any of the bone ones. `hit-sounds` builds on it.
