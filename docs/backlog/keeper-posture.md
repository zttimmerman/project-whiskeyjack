---
id: keeper-posture
title: "Give Keeper Idrenna an old woman's posture"
status: in-progress
kind: asset
targets: []
after: [keeper-idrenna-character]
phase: C
branch: asset/keeper-posture
pr: null
updated: 2026-12-29
---
## Goal

Idrenna stands like an old barrow-keeper, not an athlete. The user, approving her on 2026-12-29: she should look "less athletic/straight spined". It comes before `spike-garment-two-ways`, because both garments are fitted to this stance.

## Scope

- A rounded upper back, head carried forward, a narrower stance and softer knees, in both of her clips (`idle` and `walk`). Subtle enough to read as age, not injury.
- First compare the idles already in the two Quaternius packs. Then, if none fits, a deterministic pose offset applied when the library is built, set per character in `scripts/tools/build_animation_library.gd`. No hand keyframes, and no other character's clips change.
- Feet stay planted, and folded arms don't sink into her body.

## Acceptance

- Judged motion review passes for both clips, and the clothes still pass `outfit_stretch_p99_ratio`
- `line_soldier` and both levies keep their clips byte for byte
- Before and after photos from `scripts/review/npc_photos.tscn`, at the same cameras

## Serves

`spike-garment-two-ways`, and any later old or tired character.

## Outcome

Built 2026-12-29, free, in 2 look rounds. Every standing idle in both packs has the same wide, straight-backed stance; `Zombie_Idle` and `Idle_Rail` bend from the hips, which reads as injury or leaning. So her two clips keep their motion and carry a posture (`POSTURES` in `build_animation_library.gd`, applied by `clip_posture.gd`; asset-pipeline skill → Postures).

| Idle, on her skeleton | Before | After |
|---|---|---|
| Ankles apart, sideways / front to back | 0.40 m / 0.42 m | 0.20 m / 0.10 m |
| Head joint ahead of the chest joint | 0.05 to 0.08 m | 0.17 m at the first frame |
| Left sole's tilt, and its drift over the clip | up to 9.5 degrees, 2 cm | flat, none |
| Clothes stretch, times the artist's (limit 1.15): idle / walk | 1.04 / 1.01 | 1.04 / 1.01 |

The walk has the same stoop, feet 2 cm nearer the middle each side, and 80% of the stride, so it now matches 0.8 m/s instead of 1.0.

**For the garment makers** (skeleton space, metres, before the scene's 95% size; she faces +Z; fit to the clips, not the bind pose):
- **Idle pose:** hips 0.90 high, upper chest joint (0, 1.26, -0.02), neck (0, 1.44, 0.07), head (-0.01, 1.48, 0.13). The back's rearmost cloth is z -0.16 at 1.2 to 1.3 high; the seat is z -0.23 at 0.9.
- **Folded arms:** forearms and hands fill x -0.21 to 0.15, y 1.15 to 1.34, z 0.02 to 0.26. The tunic's front there is z 0.12 to 0.13, so they already rest on it: a shawl's front goes over the arms or stops above 1.34, never between. Elbows and sleeves reach x -0.25 and 0.22.
- **Hood:** x -0.18 to 0.16, z -0.06 to 0.33, its lower edge at about 1.36. It lifts off the back of the neck by up to 6 cm (1.52 high in the bind pose, was 3 cm), hidden from outside today. A shawl should close it, and mustn't push the hood up.
- **Robe:** knees are the widest point, x -0.27 to 0.26 at about 0.5 high, and reach z 0.19. Boots end at z 0.21 and -0.16. Walking, the feet reach z 0.38 and -0.45 and the thighs z 0.30, so the hem needs that much room.
- The clips' `old_idle` and `old_walk` numbers can still change; rebuild her mesh and re-run the motion review after.

Still visible: her trouser legs bow outwards at the knee, and from straight ahead only the lowered head shows the stoop.
