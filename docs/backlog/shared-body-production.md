---
id: shared-body-production
title: "Build the shared body and a first artist-made outfit as pipeline assets"
status: in-review
kind: asset
targets: []
after: [decide-shared-body, decide-shared-body-triangles]
phase: C
branch: asset/shared-body-player
pr: 82
updated: 2026-12-28
---
## Goal

Character 1 from `docs/trials/shared-base-body.md` becomes the player, built from parts that NPCs and human enemies can reuse. Chosen by the user on 2026-12-28.

## Scope

- **Pipeline:** move the locked skeleton, body refit, hidden-face removal, outfit reduction and atlas baking from the trial scripts into the clean stage, driven by a brief. Rebuilds are repeatable.
- **Fix the trial's defects:** the sleeve through the vest at the right armhole, the collar's stretch and teal sliver, and teal reading green under the fill light.
- **Look:** closer to concept A (`docs/trials/target-look.md`), using the free packs and scripted rigid pieces.
- **Standing pose:** the user finds him "really hunched over". The cause is the clip, not the rig: the player's `idle` is UAL1's `Sword_Idle`, a wide crouch. Try more upright idles from the committed packs (the Back-file already uses `Idle_Loop`), keep the sword held believably, and keep every handover under `motion_handover_snap_mps`. Show the candidates beside today's. A guard stance in combat and an upright one out of it is fine if it needs no new system.
- **Triangle comparison:** the same character at about 15,000 and at about 28,000 triangles, **both albedo-only at the current texture size**, photographed in the crypt room beside the new props. The user wants to know whether more detail makes him outclass the walls. Measure frame time with several on screen. Ship the 15,000 version; the user picks.
- **Player contrast:** retune the fill light if needed (`player-contrast-b2`), without skin clipping.
- The player scene keeps its collision, sockets, signals, clip names and gameplay timings. Level scenes aren't touched.

## Acceptance

- Passes the pipeline stages, the judge and the motion review
- p99 stretch within 15% of the artist's weights in all 6 clips; no skin through clothing at the gameplay camera
- Every replay passes, and gameplay timing is unchanged
- Photos: a line-up beside today's player, the face, the gameplay camera in the crypt room, idle candidates and the triangle comparison. **The PR stays unmerged until the user has seen them.**

## Serves

`player-model-rework`, `player-contrast-b2`, later NPCs and human enemies.

## Outcome

In PR #82, waiting on the user (`decide-player-detail-and-stance`, `decide-outfit-edge-stretch`). Shipped `line_soldier` (14,758 triangles) through a new `source: shared_body` pipeline route. Clothing stretch is at most 1.03 times the artist's; every replay value equals main's. Left open: concept A's knee-length gambeson (`player-gambeson-skirt`), the trial's files (`retire-shared-body-trial`), and player contrast in the crypt room, 1.18 against 1.3 (`player-contrast-b2`).
