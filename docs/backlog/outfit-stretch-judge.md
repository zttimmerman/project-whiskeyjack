---
id: outfit-stretch-judge
title: "Judge shared-body clothes by the artist-relative stretch, not the single worst edge"
status: in-progress
kind: chore
targets: []
after: [decide-outfit-edge-stretch]
phase: C
branch: chore/outfit-stretch-judge
pr: null
updated: 2026-12-29
---
## Goal

The motion judge stops escalating shared-body characters for stretch the artist's own outfit also has.

## Scope

- `scripts/judge.py`: for `source: shared_body`, `motion_edge_stretch` is reported but not asserted; `outfit_stretch_p99_ratio` is the gate. Every other character keeps both. Test first.
- Update the art bible's tolerance row, then re-judge `line_soldier`'s 7 clips.

## Acceptance

- A shared-body clip over `outfit_stretch_p99_ratio` still fails; other characters' packets don't change

## Serves

`decide-outfit-edge-stretch`; every later shared-body character.

## Outcome

- A `source: shared_body` clip is gated on `outfit_stretch_p99_ratio`; the worst single edge stays in the packet's metrics, with a note. A clip the clean stage never measured fails. Other characters are unchanged.
- `line_soldier`'s 7 clips were re-judged from a new motion review of the shipped mesh: all pass.
- Left for `motion-review-mesh-hash`: the packet can't tell when a review was made from an older mesh.
