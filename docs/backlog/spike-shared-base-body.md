---
id: spike-shared-base-body
title: "Spike: one shared base body, with outfits fitted to it"
status: in-progress
kind: spike
targets: []
after: []
phase: C
branch: spike/shared-base-body
pr: null
updated: 2026-12-23
---
## Goal

Every human character shares one body, one skeleton and one animation set, so the cast looks like one modeller made it. Find out, for free, whether the Quaternius CC0 bodies and outfits can carry that, and at what level of graphical detail. Approved by the user on 2026-12-23. Research: `docs/trials/shared-base-body.md`.

## Scope

1. **Import** the free Standard packs (Universal Base Characters, Modular Character Outfits - Fantasy; both zips ship a CC0 `License_Standard.txt`, hashes in the write-up). Lock one male rest skeleton and assert every part's joints match it within 0.1 cm. The outfit zip's `Legacy/` exports may match the free Superhero body, whose thigh joints sit 4.6 cm from the current outfits'; check them first.
2. **Character 1:** the free head and a hairstyle plus the Ranger outfit, coloured toward concept A.
3. **Character 2:** the base body with a scripted shirt and trousers (body faces offset along normals, body weights kept) and one CC0 shoulder plate bound 100% to one bone. Covered body faces are hidden.
4. **Detail comparison (art direction):** the same character, pose and lighting at three levels: *retro* (reduced detail, 256-512 px albedo), *current rules* (1024 px albedo only, smooth shading), *rich* (the pack's normal and ORM maps). Current rules and textures stay unchanged on main; this only informs the user's choice.
5. **Play it:** a trial copy of Level 1 where one key cycles the player between today's model and both characters, using the real retargeted player clips.

Trial assets live only on the spike branch under `assets/trials/shared_body/`. No paid calls. 15,000 visible triangles is a **trial** limit; the art bible's budget is unchanged until the user decides.

## Acceptance

- All 6 player clips play through the existing BoneMap.
- 99th-percentile edge stretch within 15% of the Ranger's own artist-made weights; rigid parts at 1.0x.
- No skin visible through clothing at the gameplay camera, across all 6 clips.
- At most 15,000 visible triangles per character.
- Photos for the user: a line-up beside today's player, the gameplay camera, a face close-up, attack and run frames, and the detail comparison.
- The user plays it and prefers it to today's player. The PR stays unmerged until then.
- At most three fix rounds per character; then stop and report.

If only the look fails, try MPFB/MakeHuman next. If fitting becomes the time sink, generate whole outfits on the same skeleton instead.

## Serves

`player-model-rework`, the art direction, every later NPC and human enemy.

## Outcome so far

Both characters play all six clips on one skeleton, at 14,762 and 14,761 triangles. The stretch limit is missed (character 1 in one clip, character 2 in all six) and the skin check isn't strictly zero. All fix rounds are used. Waiting for the user to play it: `decide-shared-body`, `decide-shared-body-triangles`; follow-up `shared-body-production`.
