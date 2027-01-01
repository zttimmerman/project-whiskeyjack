---
id: decide-new-sounds
title: "Do the new sounds fit, is the mix too quiet, and should the crypt have music"
status: needs-user
kind: decision
targets: []
after: []
phase: gameplay-2
branch: null
pr: null
updated: 2026-12-31
---
## Question

From `hit-sounds` and `audio-provenance`. No agent has heard any of this.

1. Which of the new sounds don't fit? They're on a local listening page, grouped by moment, with the old one beside each. 76 to 79, the 22 and 23 mix, replace 26 to 29; 75 is a new swing; 80 to 83 are another man's cries, for a death or a mortal blow if you prefer them to 46 and 47
2. Is the game too quiet now? Hits, swings and steps are about 10 to 12 dB lower, since the old files were loud enough to clip
3. Should the crypt have music? The old track was music; now it's a loop of cave air
4. Which of the blocking candidates, at the bottom of the page?

## Options

1. Numbers from the page
2. Leave it, or raise everything together in `ci/check_sounds.py` → `KINDS`
3. Cave air only; or a quiet CC0 piece, over it or in its place

## Recommendation

Play a fight first, then the page. Cave air only, until there's music chosen for the whole game.
