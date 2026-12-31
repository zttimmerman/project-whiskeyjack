---
id: gambeson-collar
title: "The gambeson's collar pokes out under the hood"
status: in-review
kind: asset
targets: []
after: []
phase: C
branch: feature/gear-to-ship
pr: 115
updated: 2026-12-30
---
## Goal

No collar shows through the gambeson's hood, from any side in any clip.

## Scope

His neck and the gambeson's collar in `scripts/gear/build_gear.py`. The standing collar stays.

## Acceptance

- Clean in close photos and the game's camera in every clip, the front no worse
- Clipping at or under today's hero, or slightly over and said so

## Serves

`gear-to-ship`: he starts the game in the gambeson.

## Question

The gambeson is a separate piece now, and its standing collar comes out through the sides of the hood behind his neck, more than on today's one-mesh hero. Three fix rounds (`gear-to-ship`) mended the front and didn't mend this, so the work stopped, as our rule says. May it have another try with a different method, and does the gear wait for it?

The misses are in `data/gear/pending.json`. CI keeps them from getting worse.

## Options

- **A:** one more try, another way: his neck gets a second, slimmer version that shows only inside a standing collar. That's what the one-mesh hero does. The three rounds all moved the collar instead, and there's no room for it between the neck and the hood
- **B:** drop the standing collar and keep the hood, so his bare neck shows inside it
- **C:** ship it as it is

## Recommendation

A, before the gear merges: he starts the game in the gambeson, and the camera is behind him.

## Outcome

- Option A, on the orchestrator's go-ahead, one build and no adjustment (PR #115). `hero_body` has a second neck, `collar_neck`, fitted inside the pack's collar and hood as the one-mesh hero's is. The gambeson shows it in place of his own, and its collar is the artist's again
- No collar shows through the hood in 112 close photos of it (every clip, from behind and both sides) or from the game's camera. The front matches the one-mesh hero's
- 25 numbers over the limits became 11, all small and none of them the collar coming through (`data/gear/pending.json`)
- Left: a dark pinhole at his nape in the middle of the dodge, seen from 1 m above (`bare-skin-seams`)
