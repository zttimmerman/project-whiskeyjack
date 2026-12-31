---
id: sound-sources-spike
title: "Where the game gets its sounds: free libraries, or generated"
status: in-progress
kind: spike
targets: []
after: []
phase: gameplay-2
branch: docs/sound-sources
pr: null
updated: 2026-12-31
---
## Goal

The user, 2026-12-31: "add a spike to look into sound libraries (license risk) or using something like elevenlabs or other sound AI to generate our own license free sounds for everything: foot steps, dialogue, narration, sword effects, grunting, etc." The game has five sounds in all, and a punch plays the sword's.

## Scope

- A list of the sounds the game needs, by kind: impacts, blades, fists, effort and pain voices, footsteps by ground, creatures, menus, ambience, music, spoken dialogue, narration
- **CC0 libraries:** what each really covers, with its licence read at the source
- **Generators** (ElevenLabs and at least two others): sound effects apart from voices; price; who owns the output; whether the files may sit in a **public** repository; what happens to the licence if the subscription stops; store rules on declaring generated content; rules on voices
- Recording our own, for effort sounds and cloth
- How a sound is kept, checked for loudness and recorded in `assets/sources.json`, as meshes are

## Acceptance

- One recommendation per kind of sound, with its cost, licence and source links, in `docs/trials/`
- No account made, nothing bought and nothing generated: that's the user's decision
- If CC0 covers them: candidates for a punch, a grunt, a hurt cry and a flesh hit, for the user to listen to

## Serves

`hit-sounds`, `enemy-tell-sounds`, every later scene

## Outcome

`docs/trials/sound-sources.md`: CC0 covers every sound effect and human noise, at $0. ElevenLabs' sound effects can't sit in a public repository, by its own terms. Voices wait for `decide-sound-sources`, the 30 candidates for `decide-sound-picks`, and record-keeping for `audio-provenance`.
