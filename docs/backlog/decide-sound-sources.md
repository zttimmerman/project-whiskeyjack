---
id: decide-sound-sources
title: "Where sounds may come from: the CC0-only rule, a Freesound account, the five old sounds"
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

From `docs/trials/sound-sources.md`:

1. **Where did the five sounds in the game come from?** No source or licence is recorded, and they're in a public repository
2. **May we make a free Freesound account?** Its originals need a login; without one we can only get low-bitrate previews
3. **Will the game have spoken dialogue or narration?** CC0 can't cover written lines, so voices would need the CC0-only rule widened to allow generated speech, declared on Steam and itch.io

## Options

1. Name the source; or replace all five with CC0 sounds
2. Yes; or use only sites with no login (OpenGameArt, Kenney, BigSoundBank)
3. Text only for now; or allow speech from local models with an open licence (Apache-2.0 or MIT); or pay for ElevenLabs voices ($6 a month), whose terms don't say whether raw files may sit in a public repository

## Recommendation

1. Replace all five, unless the source is known. 2. Yes, made by the user. 3. Text only for now, then a free local trial before paying for anything.

## Outcome

Answered 2026-12-31.

1. The five old sounds came from free public libraries, but the user doesn't remember which, so there's still no proof of a licence: all five are replaced (`audio-provenance`)
2. The user will make a Freesound account if it's worth it. The originals worth fetching are listed in `docs/trials/sound-sources.md`
3. The user expects we'll need to make our own dialogue and some sounds in time: `spike-generated-voices`. CC0 only until then
