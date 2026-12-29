---
id: decide-player-detail-and-stance
title: "Decide: the new player's triangle count and standing pose"
status: needs-user
kind: decision
targets: []
after: []
phase: C
branch: null
pr: null
updated: 2026-12-28
---
## Question

Is the new player (`line_soldier`) approved, at which triangle count, and with which standing pose?

## Options

- **Triangles:** 14,758 (shipped in the PR) or 27,464 (`line_soldier_detail`), both with the same 1024 px albedo. At the gameplay camera the photos look the same; up close only small edges differ. Frame time doesn't separate them: with 49 on screen the median was 22.4 ms and 22.0 ms (21.9 ms for the previous player), because the cost is on the CPU. GPU time couldn't be measured on this Mac.
- **Standing:** (a) upright, and a crouched guard while locked on (shipped); (b) always the old crouch; (c) upright with the left arm forward; (d) upright with the left arm across.

Play them: `scenes/world/trials/PlayerCompare.tscn`, M swaps the model and N the stance.

## Recommendation

15,000 triangles and stance (a). After the choice, remove `line_soldier_detail`, the candidate idle library and the comparison scene, and set the art bible's number.
