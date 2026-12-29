# Scripted crypt set (2026-12-23)

**Question:** does the scripted route hold for a whole room, not just four props? (`scripted-crypt-set`, after `docs/trials/scripted-clutter.md`.)

**Answer: yes on the numbers; the user judges the look.** 32 pieces from 9 generators fill a room the player can walk and fight in, with no KayKit in it. Every piece passes the checks and rebuilds byte for byte, within three fix rounds. No paid calls. Level 1 and Level 2 are unchanged.

![before and after](scripted-crypt-set/4_before_after.jpg)
![the raised end](scripted-crypt-set/1b_room_dais.jpg)
![the doorway](scripted-crypt-set/1c_room_doorway.jpg)
![the niche wall](scripted-crypt-set/2_niche_wall.jpg)

Also: [every piece](scripted-crypt-set/3_all_pieces.jpg), [the north wall](scripted-crypt-set/1a_room_north.jpg), [the niches on the raised end](scripted-crypt-set/2b_niche_dais.jpg).

## Walking it

```
WHISKEYJACK_SAVE_SLOT=agent /Applications/Godot.app/Contents/MacOS/Godot --path <worktree> res://scenes/world/crypt/CryptRoom.tscn
```

Two Front-files: one on the raised end, which sees you at once, and one in the side chamber.

## Pieces

| Pieces | Triangles (budget 1,320; sword 1,100) | Fix rounds | What the rounds fixed |
|---|---|---|---|
| Walls a–e | 992–1,192 | 3 | Joints between bays, end caps facing inward, the same rubble holes in two walls |
| Niches a–c | 1,052–1,292 | 3 | Over budget; two niches in view with the same slab |
| Doorway, half walls a–b | 448–544 | 2 | Mirrored lintel |
| Floors a–d | 452–582 | 2 | Sunken flags; then too dark for the floor brightness target |
| Pillars a–b | 560 | 2 | Blocks that floated apart |
| Ledges a–b, stairs | 232–268, 918 | 3 | Stretched texture; end stones that poked past the stairs |
| Barrels a–c | 1,010–1,090 | 2 | Stretched staves; a smeared inner rim |
| Crates a–d | 796–816 | 1 | Softer wood; one seed's lid stuck out too far |
| Braziers a–b | 1,226 | 1 | An end cap facing inward |
| Flame, torch flame | 540, 324 | 1 | Collapsed UVs |
| Sword | 764 | 1 | An end cap facing inward |

- **The niche:** a sealed upright slab with a shrouded figure in low relief and the Keepers' three stacked lines. One has bone charms, one a Levy Blade set point down without a crossguard, one is broken open and empty. No cross, and nothing I could read as one from the gameplay camera.
- **Repeats:** walls and floors interlock at the 4 m joins on shared course heights, so any piece meets any other. `tests/unit/test_crypt_room.gd` fails if one wall face shows twice or two neighbouring floor tiles match. Pieces do appear more than once, seen from their other face.
- **The trial's meshes had a hidden fault:** every stone had one end cap facing inward, which Godot culls. The builder now fixes it, and a check covers it.

## Measured

- **Walk and fight:** `tests/scenarios/crypt_room_walk.json` goes from the side chamber through the doorway and up the stairs. In `crypt_room_fight.json` the levy comes down the stairs and dies in 4 light hits (target 3–4).
- **Floor brightness** (`lvl_floor_luminance_min`): 0.0500 against 0.05, so it only just passes. It was 0.039 before four pillar torches and a paler flagstone.
- **Player contrast** (`read_char_contrast_min`): 1.02 against 1.3, a miss. Level 1 misses too (1.17 on `levy_1v1_sensible`).
- **Frame time**, median at the spawn over four headings at 1920×1080, two runs each: 2.1–2.5 ms here, 2.1–4.3 ms in Level 1. The room is smaller, so this shows no problem, not a saving. `shots.tscn -- --time <scene>`.
- **Time:** about 40 minutes for the set, worktree to pull request. Tokens can't be read from inside the worker's session; the orchestrator can take them from the transcript.

## What still looks wrong

- **There is no ceiling.** The walls end against black, as in Level 1.
- **Wide joints catch the cool key light** and show as thin bluish slits near the torches.
- **The crates and barrels are cousins:** the same box and the same cask with different damage. The two pillars are hard to tell apart.
- **The candles are plain pegs,** and unlit.
- **Up close the flames are faceted,** and one fills the frame when the camera is beside it.
- **The side chamber is tight** at 4 m: with your back to its wall the camera is forced almost overhead.
- **The figure on the slab is faint.** The three lines read from across the room; the shroud needs a few metres.
- **The player is smoother and brighter than the room.**

## Next

The user judges the room (`judge-scripted-crypt-set`) before any level changes.
