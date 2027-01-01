---
id: spike-generated-voices
title: "Try generated speech for dialogue, and for sounds no library has"
status: proposed
kind: spike
targets: []
after: [decide-sound-sources]
phase: later
branch: null
pr: null
updated: 2026-12-31
---
## Goal

The user, 2026-12-31: "for dialogue and certain sounds we'll have to get comfortable with creating our own". Find out which way is good enough, and what it costs.

## Scope

- The same ten lines from one NPC, by a free local model (Qwen3-TTS VoiceDesign, then Kokoro), and by ElevenLabs on a paid plan if the user agrees to the cost
- The licence of each against a public repository. ElevenLabs' sound effects can't be published as isolated files, so those stay out
- What the CC0-only rule would have to say about generated speech, and what Steam and itch.io ask us to declare

## Acceptance

- A listening page with the lines side by side, and the user's pick
- No account, purchase or rule change without the user's yes

## Serves

`docs/trials/sound-sources.md` → Generators: voices
