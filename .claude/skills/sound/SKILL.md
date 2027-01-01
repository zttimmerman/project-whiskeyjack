---
name: sound
description: How to find, choose, cut and ship a sound in this project - sources and licences, measuring candidates, the build script, loudness by kind, take sets, where the game picks a sound, and the user's listening page. Use before adding, replacing or retuning anything in assets/audio/ or data/audio/, or wiring a sound to an event.
---

# Sounds

**Execution:** scripted and headless. Never play a sound on the user's machine. An agent can measure a sound, not hear it: say so in every report, and let the user's ear decide.

| What | Where |
|---|---|
| The recipe: packs, cuts, layers | `scripts/audio/sounds.json` |
| Writes the files, the sets and their `assets/sources.json` entries | `scripts/audio/build_sounds.py` |
| Loudness per kind, and the CI check | `ci/check_sounds.py` |
| Which blow makes which sound | `scripts/combat/HitSounds.gd` |
| The hero's grunts and cries | `scripts/combat/HeroVoice.gd` |
| Sources weighed, and why not generated ones | `docs/trials/sound-sources.md` |

`assets/audio/` and `data/audio/` are generated: change the recipe and rebuild.

## 1. Find

- **CC0 only, read on the item's own page,** because the repository is public and hands out the raw files. OpenGameArt, Freesound and BigSoundBank mix licences within one search. Where a page offers several, take CC0 and note it.
- Prefer packs uploaded by whoever recorded them. Reuse packs already in the recipe first: most hold many unused takes.
- OpenGameArt needs no login. kenney.nl hides its downloads behind a script, so use Kenney's own uploads on OpenGameArt. Freesound's originals need the user's account; its previews are low-bitrate MP3s, good for a listening page and never for shipping. Ask the user for the downloads by number, and give each its own pack, `freesound_<id>`. It also answers 429 to parallel requests.
- Download to `.downloads/<pack>/`, one archive per folder. It's untrusted: list it before unpacking, and run nothing from it.

## 2. Choose

Measure with ffmpeg and numpy (Blender's Python has it):

- **Weight:** share of energy under 250 Hz. A fist lands at 80% or more; under 50% reads as a slap or wood.
- **Air before the hit:** time from the first sound to the first moment within 12 dB of the loudest. Over about 20 ms is heard as a whoosh. `"strike": true` cuts it off. It can stop too early when a recording has a loud slide before its hit: read the level every 5 ms, and give `from` by hand.
- **Metal:** a spectral centroid over about 5 kHz. Blade swings the user heard as a blade sit near 500 to 1,000 Hz; "sword" packs at 6 to 10 kHz ring. A ring shows as thin level lines in a spectrogram; `"lowpass"` below them keeps the body of the sound.
- **Clipping:** samples at full scale. Some packs are clipped through and through.
- **One voice:** only takes from one person, going by the pack's file names. Spectra tell different voices apart only roughly, and only among similar cries.

File names lie ("flesh" was metal on metal), and so can numbers. Put two or three choices per moment on a listening page.

## 3. Build

```
/Applications/Blender.app/Contents/Resources/5.0/python/bin/python3.11 scripts/audio/build_sounds.py [set ...]
python3 ci/check_sounds.py
/Applications/Godot.app/Contents/MacOS/Godot --headless --path <worktree> --import
```

- **Loudness is set by kind** (`KINDS`), on the loudest 400 ms; whole-file loudness means nothing for a 0.3 s sound. Change the balance there, never with a volume in a scene. Short cracks reach the peak limit first and may be quieter.
- **Three takes or more** for anything heard often. Each set is an `AudioStreamRandomizer`, which never repeats the last take and shifts the pitch a little. Keep voices at or under 1.04, or they sound like another man.
- **A sound that must meet an animation** gets `peak_at`, and the code starts it that long before the clip's `contact` mark (`SWING_SOUND_LEAD` in `Player.gd`).
- Layers make what no library has: a fist on bone is a punch with a quieter crack under it.
- Commit the audio once, when it's what you'd ship. `--check` proves a rebuild gives the same bytes, on the same ffmpeg.

## 4. Wire

- Test first: which event plays which set, and when nothing plays.
- In the world: `AudioManager.play_sfx_at()`. On a character who can interrupt himself: one player node, so he has one mouth (`HeroVoice`).
- Skeletons have no human voice.

## 5. The user listens

A local HTML page grouped by moment: what ships, the old sound beside it at the same loudness, and the runners-up, numbered. Keep it out of git. Record the verdicts in the backlog item.
