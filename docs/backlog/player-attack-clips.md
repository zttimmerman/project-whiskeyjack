---
id: player-attack-clips
title: "Light combo as three distinct hits; a visible heavy windup"
status: in-progress
kind: feature
targets: []
after: []
phase: gameplay-2
branch: feature/blade-contact
pr: null
updated: 2026-12-30
---
## Goal

The light combo reads as three hits and the heavy is telegraphed (§3, proposed until playtested).

## Scope

- `Sword_Regular_A`, `B`, `C`, one per hit; roughly 0.35–0.45 s per hit; a 0.6 s window to chain
- heavy: a 0.5–0.7 s windup before contact, always staggers
- trim the heavy clip (`Sword_Regular_C`, 2.0 s) to its windup, strike and a short follow-through; the swing lock (`player-attack-commitment`) follows the clip, so this sets how long a heavy roots the player (user, 2026-10-08, `heavy-swing-lock-length`)

## Acceptance

- clips through the animation library and motion review
- contact markers re-measured (`player-attack-contact-frames`)

## Serves

§3 light combo and heavy attack.

## Outcome

Three clips for the light combo (`attack_cut_1` to `_3`) and one for the heavy (`attack_cleave`, 1.07 s, was 2.0). The third blow and the heavy are both C's second swing, at different speeds, because its first can't be blended out of. The motion review ran; the judge didn't.
