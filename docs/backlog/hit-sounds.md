---
id: hit-sounds
title: "Sounds for being hurt, for effort, and for a fist"
status: in-review
kind: feature
targets: []
after: [sound-sources-spike]
phase: gameplay-2
branch: feature/hit-sounds
pr: null
updated: 2026-12-31
---
## Goal

The user, 2026-12-31: add "sound effects (getting hurt)" for the hero and for whoever is hit. Punches "should sound more meaty, PC should make noise since he's expelling effort; currently silent from PC and just a sword sound."

## Scope

- A fist's swing and its hit, apart from a blade's
- The hero: effort on a blow (not on every one), pain when hit, and death
- The dead: bone and dry cloth, not a human cry; people cry out
- Several takes of each, so none repeats back to back

## Acceptance

- Tests first: which sound each blow and each victim plays, and none on a dodged hit
- The user listens

## Serves

Design bible §3, feedback on every hit

## Outcome

Built 2026-12-31 from CC0 packs, in `HitSounds.gd`, `HeroVoice.gd` and `scripts/audio/sounds.json`. Chosen by measurement and not heard by an agent; the user's listening is still to come.

- A fist has its own swing. It lands as a punch, with a crack under it on a skeleton; a blade on bone is a crack with a chop
- One man for the hero: a grunt at every heavy and one light in three, a cry at most every 1.2 s, and a death cry. 20 and 21 measured as another voice, so his death comes from his own pack
- Skeletons only crack and clatter
- Flesh sounds have only the hero to use them for now
