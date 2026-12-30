---
id: barrow-levy-rework
title: "Rebuild the skeleton enemy to stand beside the new people"
status: ready
kind: feature
targets: []
after: [clothing-kit]
phase: C
branch: null
pr: null
updated: 2026-12-29
---
## Goal

The Barrow-levy looks like the oldest model in the game beside the hero and Idrenna: flat, pale and blocky. The user, 2026-12-29: "agreed, we should rework [the skeleton]. Not sure how we do that since these base models are for humans with skin."

## The idea to pilot

- **Bones on the shared skeleton.** Nothing in the shared body needs skin: the rig, the clips, the dress-up steps and the baked paint all work with bones instead. Each bone is a rigid piece bound 100% to one joint, which the rules already allow, so nothing stretches.
- **Bone shapes:** a sourced CC0 anatomical skeleton if one passes the licence check, cut down and fitted to the joints by script; otherwise the skull, ribcage and pelvis shaped live in Blender first and the long bones by script. Never vertex by vertex. Listed as CC0 but not opened or licence-checked yet: https://blendswap.com/blend/17281 (male skeleton, .blend), https://cgicoffee.com/blog/2017/10/free-human-skeleton-3d-model (textured, OBJ), https://opengameart.org/content/human-skull-0 (skull only).
- **The kit carries the outline.** The levies were buried standing "with their kit" (`docs/world/05-bestiary.md`), so dress them from the shared body's parts and `cloth.py`: rotted tunic, harness, a cap or helm, boots on some. Cloth hung on a skeleton must not hang as if a body filled it.
- **Paint** as `skin.py` does for faces: closed-in shadow, peat stain in the joints, cracks, moss. Darker and browner than today's bone.

## Scope

1. Photos of one dressed levy beside today's, the hero and Idrenna in Level 1, for the user, before any replacement
2. After the user's yes: Front-file and Back-file (Signal Red rags stay the Back-file's cue), then two or three variations of kit and damage
3. The dead stay easy to tell from the living at 15 m: Idrenna under her hood is the test

## Acceptance

- All five clips on both variants; hits, sockets and the archer's bow work as before
- A budget set in the art bible first, measured with 7 levies on screen
- The user approves the photos

## Serves

Every fight in the slice.
