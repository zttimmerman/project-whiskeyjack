# Where the game gets its sounds (2026-12-31)

**Recommendation: take every sound effect and human noise from CC0 libraries, at no cost. Leave dialogue and narration as text until the user wants voices, then try a local model first. Don't use ElevenLabs for sound effects: its terms rule out a public repository.** Nothing was bought, generated or signed up for. No sound here has been listened to; the candidates were chosen by name and by measurement.

## One recommendation per kind

| Kind | Take it from | Cost | Licence | Why |
|---|---|---|---|---|
| Punches, body hits, blades, flesh, bone | CC0 libraries: OpenGameArt, Freesound's CC0 filter, Kenney | $0 | CC0 | Every one of the six sounds asked for has several candidates |
| Effort, pain and death voices | CC0, from one pack for the hero. [HaelDB's pack](https://opengameart.org/content/male-gruntyelling-sounds) says it holds four men, 10 to 12 takes each | $0 | CC0 (offered with OGA-BY 3.0; we choose CC0) | Effort and pain must sound like one man. If none fits, record our own |
| Footsteps by ground | CC0: [Different steps](https://opengameart.org/content/different-steps-on-wood-stone-leaves-gravel-and-mud) (wood, stone, leaves, gravel, mud) and [Kenney RPG Audio](https://kenney.nl/assets/rpg-audio) | $0 | CC0 | The first has only 1 to 3 takes per ground, so it needs others beside it |
| Creatures and the dead | CC0: [80 creature sounds](https://opengameart.org/content/80-cc0-creature-sfx), bone from [Deep Bone Crack](https://opengameart.org/content/deep-bone-crackbreak-sfx) | $0 | CC0 | The dead need bone and dry cloth, not a voice |
| Cloth and gear | Record our own; CC0 until then | $0 with a phone; a microphone is optional | Ours, released as CC0 | Easy to record, and it can match our clothes |
| Menus, items, doors | CC0: [Kenney Interface Sounds](https://kenney.nl/assets/interface-sounds), [80 RPG sounds](https://opengameart.org/content/80-cc0-rpg-sfx) | $0 | CC0 | Coins, books, locks, chains, wood and metal are all there |
| Ambience (wind, caves, rain) | CC0: Freesound, [BigSoundBank](https://bigsoundbank.com/licenses.html) | $0 | CC0 | Long recordings are what these sites are best at |
| Music | CC0 for now, such as [Dungeon Ambience](https://opengameart.org/content/dungeon-ambience). For our own themes later, a trial of ACE-Step 1.5 on this Mac | $0 | CC0; ACE-Step's model is MIT | Matching pieces are scarce in CC0, so this is the weakest fit |
| Spoken dialogue and narration | Text only for now. When voices are wanted, a trial of Qwen3-TTS VoiceDesign, with Kokoro as the simpler choice; ElevenLabs only if both sound poor | $0; ElevenLabs is $6 a month | Apache-2.0 models | CC0 can't cover written lines. Needs a rule change (below) |

**Total: $0.** Optional later: ElevenLabs Starter at $6 a month, for voices only.

"License free" isn't quite what generators give. Each output comes with its maker's terms, and in the US [the Copyright Office](https://www.copyright.gov/newsnet/2025/1060.html) says such outputs "can be protected by copyright only where a human author has determined sufficient expressive elements". So we might not be able to stop others copying them. CC0 is the simpler position.

## What we have today

- **The five sounds in `assets/audio/` have no recorded source or licence.** They came in with commit e95b83f (2026-02-24), and neither the commit nor `assets/sources.json` says from where. They're in a public repository. Replace them, unless the user knows their source.
- Two of them measure too hot: `sfx_impact.ogg` peaks at +3.4 dBFS and `sfx_footstep.ogg` at +0.2, so both can clip.
- **`sfx_impact.ogg` isn't Freesound 504615,** though the user downloaded that on the day the old files were added. Compared sample by sample at speeds from 0.7 to 1.4, they agree at 0.07 at best, where the same recording gives about 1. Nor do the old swing, hit and step match 420670 or 411122 (0.27 at best), so their source is still unknown.
- `.downloads/` in the main checkout and every worktree holds no audio, inside archives or out: only models and textures.

## The test each source must pass

This repository is public, so a licence must let us hand out **the raw files**, not only a finished game. Most "royalty-free" licences fail that.

### CC0 libraries

| Source | Deciding words (read 2026-12-31) | Raw files in a public repo |
|---|---|---|
| [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/legalcode.en) | The author "waives, abandons, and surrenders all of Affirmer's Copyright and Related Rights", "for any purpose whatsoever", and the waiver can't be revoked | **Yes** |
| [Kenney](https://kenney.nl/support) | "all game assets on the asset pages are public domain licensed (CC0)" | **Yes** |
| [OpenGameArt](https://opengameart.org/content/faq) | Set per item. Many good packs aren't CC0: the VoiceBosch effort and damage packs are CC-BY-SA 4.0, and Fleshy Fight Sounds is listed as OGA-BY | **CC0 items only** |
| [Freesound](https://freesound.org/help/faq/) | Set per sound. 'for the "zero" license you can do pretty much what you want with the sound' | **CC0 items only** |
| [BigSoundBank](https://bigsoundbank.com/licenses.html) | "Share, copy, distribute and communicate the material by all means and in all formats." It names CC0 1.0 | **Yes** |
| [Sonniss GDC bundles](https://sonniss.com/gdc-bundle-license/) | "Licensee may not distribute, publish, sub-license or otherwise supply the sound effects as sound effects to any other person" | **No** |
| [Pixabay](https://pixabay.com/service/license-summary/) | "You cannot sell or distribute Content (either in digital or physical form) on a Standalone basis." | **No** |

The Sonniss and Pixabay pages refused a direct download, so I read them through a page-reading tool; the other quotes were checked against the page text.

**The risk left with CC0 is a wrong label.** The licence is what the uploader says it is, and CC0 "disclaims responsibility for clearing rights of other persons". So prefer packs uploaded by the person who recorded them, and record the page, the date and the file's hash. The two Independent.nu packs were uploaded by someone else, and their pages give no proof of the original licence.

**Freesound needs a free account to download originals.** The candidates below are its public previews, which its FAQ describes as "encoded in relatively low bit rates to save bandwidth". Good enough to choose by, not to ship.

### Generators: sound effects

| | [ElevenLabs](https://elevenlabs.io/creative-terms) | [Stable Audio 3](https://huggingface.co/stabilityai/stable-audio-3-medium) | [MOSS-SoundEffect v2.0](https://huggingface.co/OpenMOSS-Team/MOSS-SoundEffect-v2.0) |
|---|---|---|---|
| Runs | Online | On this Mac (small models; it has an Apple Silicon version) or online | Locally; its page names Apple devices, speed not measured |
| Price | $6 a month for 30,000 credits, at 200 a sound: about 150 sounds | Free locally; [$0.08 a generation](https://platform.stability.ai/pricing) online | Free |
| Licence | Exhibit 4 of the terms | Stability Community License | Apache-2.0 |
| Commercial use | Paid plans only | Yes, under $1M a year in revenue; [you must register](https://stability.ai/community-license-agreement) | Yes |
| Who owns the output | "you retain all rights in and to your Output", within the limits below | "You own any outputs generated from the Models" | Its page doesn't say. The licence covers the model and doesn't mention outputs |
| Raw files in a public repo | **No** | No rule against it found | No rule against it found |
| If we stop paying | **Not stated** for sound effects | Nothing to pay; the licence ends above $1M | Nothing to pay |

**The words that rule ElevenLabs out** (ElevenCreative Terms, 18 December 2026, Exhibit 4, section 2): we "may not sell, resell, license, sublicense, distribute, or otherwise commercially exploit Output, or any part of it, on a standalone basis, or make Output available as isolated audio files or samples". A folder of `.ogg` files on GitHub is just that. The ban makes no exception for paid plans. A finished game is allowed. Using it would mean keeping those files out of the public repository, so CI and any fresh copy would be missing them.

**MOSS's page doesn't say what it was trained on.** Stable Audio 3 does: licensed AudioSparx recordings and Freesound's CC0, CC-BY and Sampling+ ones. A smaller Apache-2.0 model made from MOSS, [OptimAI Sound Edge](https://huggingface.co/optimainetwork/OptimAI-Sound-Edge) (118 MB), says "Commercial use is fine", but also that about 1 sound in 10 has a stray voice in it.

### Generators: voices

| | [ElevenLabs](https://elevenlabs.io/terms-of-use) | [Qwen3-TTS VoiceDesign](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign) | [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) | [Chatterbox](https://github.com/resemble-ai/chatterbox) |
|---|---|---|---|---|
| Runs | Online | Locally | Locally | Locally |
| Price | $6 a month, about 30 minutes of speech; $22 for about 121 | Free | Free | Free |
| Licence | Terms of Service, 9 October 2026 | Apache-2.0 | Apache-2.0 | MIT |
| Voices | Designed from a description, or cloned | Designed from a description | A fixed set | Copies a recording |
| Raw files in a public repo | **Not ruled out, and not named either.** The ban above is written for sound effects only. On a paid plan, output ["can be used commercially, and indefinitely, subject to our Service-Specific Terms"](https://elevenlabs.io/docs/help-center/legal/can-i-publish-the-content-i-generate-on-the-platform) | No rule against it found | No rule against it found | No rule against it found |
| If we stop paying | What was made while paying stays ours to use. What's made outside a paid plan "cannot be used commercially" | Nothing to pay | Nothing to pay | Nothing to pay |
| Worth knowing | The free plan is for "non-commercial purposes" only | Not tried on this Mac | Says it was "trained exclusively on permissive/non-copyrighted audio data" | Its makers call the code an archive with no support. Every file carries a hidden watermark |

**Rules on voices.** ElevenLabs [forbids](https://elevenlabs.io/use-policy) "Cloning, synthesizing, or impersonating the voice, identity, or likeness of any living individual without their explicit and informed consent". Hold ourselves to that with every tool: designed voices, or a person who has agreed in writing. A voice uploaded to ElevenLabs also gives it a licence that is "perpetual and irrevocable", so don't upload the user's.

### Generators: music

| | [ElevenLabs Music](https://elevenlabs.io/music-terms) | [Suno](https://suno.com/terms) | [ACE-Step 1.5](https://huggingface.co/ACE-Music/Ace-Step1.5) |
|---|---|---|---|
| Runs | Online | Online | Locally; says under 4 GB of graphics memory |
| Price | $6 a month, 17 minutes generated | [$10 a month](https://suno.com/pricing), or $96 a year; 20 downloads a month | Free |
| Our game | Allowed while it's an "Indie Game": under $500,000 from the game, and under $1,000,000 a year from all our games. Bigger games are excluded from every plan but the top one | Paid plans, for permitted downloads | "You can strictly use the generated music for commercial purposes." |
| Raw files in a public repo | **Probably not.** It bans a "Music Library", output "made available to third parties for those third parties to use, license, download, or incorporate into their content" | **Not stated** | No rule against it found; MIT covers the model |
| If we stop paying | "Output remains subject to the plan in effect when that Output was created" | Commercial rights "are perpetual" and survive cancelling | Nothing to pay |

## What stores ask

- **Steam** makes us [declare generated content](https://partner.steamgames.com/doc/gettingstarted/contentsurvey) that ships: "content such as artwork, sound, narrative, localization, etc."
- **itch.io** asks us to "[accurately tag your project](https://itch.io/docs/creators/quality-guidelines) if it contains materials produced by generative AI".
- CC0 recordings and our own need no declaration, provided they weren't generated themselves. The page of each sound we ship should be checked for that.
- The game's models already include generated ones (Tripo), so a declaration is due either way. Generated sound would add to it, not start it.

## Recording our own

Best for the hero's effort and pain, if no CC0 voice fits, and for cloth. The user owns the recording and can release it as CC0, which fits today's rule. CC0 can't be taken back, so anyone could use that voice for anything. A phone in a quiet, soft-furnished room is enough for a first try: 8 to 10 takes each of a short grunt, a heavy grunt, a hurt cry and a death.

## How a sound is kept

Proposed as `audio-provenance`:

- An entry in `assets/sources.json` for each pack: page, author, licence, date read, archive hash, and which shipped file came from which original. CI fails any file in `assets/audio/` without one.
- Mono `.ogg` for sounds in the world, trimmed so the sound starts at once, all by one committed script.
- One loudness target per kind, checked in CI. The candidates use the loudest 400 ms at −20 LUFS with peaks at or below about −1 dBFS. Whole-file loudness reads −70 on our 0.28 s footstep, so it's no use for short sounds.

## Candidates to listen to

30 clips, all marked CC0 on their own pages, read 2026-12-31. They're in the ignored `.downloads/sound-candidates/`; none is committed. **Low** is the share of energy under 250 Hz, a rough sign of weight. It can't say whether a sound is any good.

| No. | Sound | Source | Author | Length | Loudest 400 ms (LUFS) | Peak (dBFS) | Low |
|---|---|---|---|---|---|---|---|
| 01 | Punch landing | [37 hits/punches, hit 09](https://opengameart.org/content/37-hitspunches) | Independent.nu | 0.47 s | -20.1 | -7.6 | 70% |
| 02 | Punch landing | [37 hits/punches, hit 02](https://opengameart.org/content/37-hitspunches) | Independent.nu | 0.70 s | -20.0 | -4.1 | 87% |
| 03 | Punch landing | [Punch, 01](https://opengameart.org/content/punch) | qubodup | 0.44 s | -22.1 | -1.4 | 70% |
| 04 | Punch landing | [Layered Powerful Punch](https://freesound.org/people/Paul368/sounds/237982/) | Paul368 | 1.69 s | -20.1 | -6.5 | 73% |
| 05 | Punch swing | [Swishes, 9](https://opengameart.org/content/swishes-sound-pack) | artisticdude | 0.15 s | -20.3 | -1.4 | 40% |
| 06 | Punch swing | [Strong Melee Swing](https://freesound.org/people/SypherZent/sounds/420670/) | SypherZent | 0.36 s | -19.9 | -4.2 | 31% |
| 07 | Punch swing | [Short Whoosh, 13x, take at 2.3 s (of 13 found)](https://freesound.org/people/Kinoton/sounds/427979/) | Kinoton | 0.21 s | -21.6 | -1.5 | 10% |
| 08 | Punch swing | [Short Whoosh, 13x, take at 12.5 s (of 13 found)](https://freesound.org/people/Kinoton/sounds/427979/) | Kinoton | 0.28 s | -20.3 | -1.7 | 1% |
| 09 | Man, effort grunt | [Male Grunt/Yelling, 3grunt1](https://opengameart.org/content/male-gruntyelling-sounds) | HaelDB | 0.38 s | -19.9 | -9.7 | 0% |
| 10 | Man, effort grunt | [Male Grunt/Yelling, 3grunt4](https://opengameart.org/content/male-gruntyelling-sounds) | HaelDB | 0.24 s | -20.0 | -4.3 | 2% |
| 11 | Man, effort grunt | [Voice Male Attack, take at 3.5 s (of 5 found)](https://freesound.org/people/Nox_Sound/sounds/474651/) | Nox_Sound | 0.67 s | -20.1 | -5.6 | 6% |
| 12 | Man, effort grunt | [Voice Male Attack, take at 4.7 s (of 5 found)](https://freesound.org/people/Nox_Sound/sounds/474651/) | Nox_Sound | 0.51 s | -20.1 | -7.0 | 3% |
| 13 | Man, effort grunt | [Male Fight Grunts, take at 0.5 s (of 25 found)](https://freesound.org/people/ale-batec/sounds/511023/) | ale-batec | 0.25 s | -20.0 | -3.2 | 0% |
| 14 | Man, effort grunt | [Male Fight Grunts, take at 26.3 s (of 25 found)](https://freesound.org/people/ale-batec/sounds/511023/) | ale-batec | 0.51 s | -19.9 | -5.4 | 2% |
| 15 | Man, hurt cry | [Male Grunt/Yelling, 3yell4](https://opengameart.org/content/male-gruntyelling-sounds) | HaelDB | 0.50 s | -20.0 | -8.0 | 0% |
| 16 | Man, hurt cry | [Medium Male Pain Grunts, take at 12.7 s (of 8 found)](https://freesound.org/people/unfa/sounds/610998/) | unfa | 1.34 s | -20.0 | -8.7 | 0% |
| 17 | Man, hurt cry | [Medium Male Pain Grunts, take at 21.8 s (of 8 found)](https://freesound.org/people/unfa/sounds/610998/) | unfa | 1.06 s | -20.1 | -9.1 | 0% |
| 18 | Man, hurt cry | [Hurt 1 (Male)](https://freesound.org/people/Christopherderp/sounds/342229/) | Christopherderp | 0.66 s | -21.7 | -1.8 | 17% |
| 19 | Man, hurt cry | [Hurt 3 (Male)](https://freesound.org/people/Christopherderp/sounds/342231/) | Christopherderp | 0.93 s | -20.0 | -2.2 | 17% |
| 20 | Man, hurt cry | [Grunts of male death and pain, take at 0.5 s (of 19 found)](https://opengameart.org/comment/3008) | thebardofblasphemy | 1.40 s | -20.0 | -10.9 | 1% |
| 21 | Man, hurt cry | [Grunts of male death and pain, take at 47.4 s (of 19 found)](https://opengameart.org/comment/3008) | thebardofblasphemy | 1.55 s | -20.0 | -7.6 | 1% |
| 22 | Sword hitting flesh | [Slicing through flesh](https://freesound.org/people/NeoSpica/sounds/504615/) | NeoSpica | 0.66 s | -20.2 | -6.2 | 2% |
| 23 | Sword hitting flesh | [Sword hits the body](https://freesound.org/people/vdovitsky/sounds/411122/) | vdovitsky | 0.59 s | -21.5 | -1.9 | 25% |
| 24 | Sword hitting flesh | [Flesh Stabs and Slashes 2, take at 0.1 s (of 39 found)](https://freesound.org/people/sillygrizzlies/sounds/635049/) | sillygrizzlies | 0.19 s | -26.7 | -1.2 | 73% |
| 25 | Sword hitting flesh | [Flesh Stabs and Slashes 2, take at 58.4 s (of 39 found)](https://freesound.org/people/sillygrizzlies/sounds/635049/) | sillygrizzlies | 0.17 s | -26.0 | -1.8 | 44% |
| 26 | Bone breaking | [Deep Bone Crack/Break, 1](https://opengameart.org/content/deep-bone-crackbreak-sfx) | Zane Little Music | 0.68 s | -20.0 | -1.6 | 47% |
| 27 | Bone breaking | [Deep Bone Crack/Break, 9](https://opengameart.org/content/deep-bone-crackbreak-sfx) | Zane Little Music | 0.37 s | -23.7 | -1.6 | 15% |
| 28 | Bone breaking | [Bone Breaks (celery snaps), take at 0.4 s (of 10 found)](https://freesound.org/people/ericnorcross81/sounds/574752/) | ericnorcross81 | 0.49 s | -22.6 | -0.8 | 17% |
| 29 | Bone breaking | [Bone Breaks (celery snaps), take at 7.7 s (of 10 found)](https://freesound.org/people/ericnorcross81/sounds/574752/) | ericnorcross81 | 0.20 s | -24.9 | -0.8 | 20% |
| 30 | Bone breaking | [Bone Crunch Fast](https://freesound.org/people/BrassKnucklesFilms/sounds/192146/) | BrassKnucklesFilms | 0.62 s | -21.7 | -2.1 | 25% |

- **Loudness is only roughly matched.** Very short, sharp sounds hit the peak limit first, so 23 and 24 are 6 dB quieter than the rest.
- Where a file held many takes, a script picked them from the louder half. The rest are there to choose from: 39 stabs, 25 fight grunts, 19 death grunts.
- 09, 10 and 15 are from one pack, and by their file names the same man, so they're the nearest thing here to one hero's voice.
- Several originals clip slightly (05, 11, 12, 25, 27, 28). Listen for harshness.

## The user's verdicts (2026-12-31)

| Moment | Liked | Not liked |
|---|---|---|
| Punch landing | 02, without the "added on woosh air". 01 "not terrible, but more like wood + meat" | 03 metallic; 04 "way too busy" |
| Punch swing | 05 and 06 loved | 07 and 08 sound like a sword through air, so they suit the blade |
| Effort | 09, 10, 12, then 11. 18 and 19 are effort, not pain | 13; 14 "sounds like a monkey" |
| Hurt | 15 | 16 and 17 sound like a mortal blow: keep for death or a very heavy hit |
| Death | 20, 21 | |
| Flesh | 22 and 23 mixed | 22 alone is metal on metal; 24 and 25 are too short to judge, maybe as some of many |
| Bone | All | |

**Originals worth fetching once there's a Freesound account:** 06 ([420670](https://freesound.org/s/420670/)), 07 and 08 ([427979](https://freesound.org/s/427979/)), 12 ([474651](https://freesound.org/s/474651/)), 16 and 17 ([610998](https://freesound.org/s/610998/)), 22 ([504615](https://freesound.org/s/504615/)), 23 ([411122](https://freesound.org/s/411122/)). 12, 16 and 17 come from other packs than the hero's voice, so they suit other people.

**Downloaded by the user on 2026-12-31:** all but 07 and 08. 06, 22 and 23 are in the game (`freesound-originals`).

## Not checked

Terms for people living in Europe (ElevenLabs has a separate version), its shared voice library's terms (the page I tried is gone), and any quality, by ear, of any sound or model.
