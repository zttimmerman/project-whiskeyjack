---
id: hit-stop-after-a-long-frame
title: "A long frame at the blow eats the hit-stop"
status: in-progress
kind: fix
targets: []
after: [flaky-pre-push-watch]
phase: gameplay-2
branch: fix/hit-stop-long-frame
pr: null
updated: 2026-12-31
---
## Goal

The same bug the hit flash had. `GameManager.trigger_hit_stop()` starts a timer that is at once given the time of the frame before the blow. Measured on the real clock with 120 ms asked for: 123 ms after a normal frame, 71 after one of 40 ms, and 0 after one of 110 ms. On a slow machine, heavies would lose their weight now and then.

## Scope

- Start its clock as `HitFlash.gd` does, and take off what that adds, so a hit at a steady 60 frames feels as it does now

## Acceptance

- A real-clock test like `tests/test_flash_after_a_hitch.gd`, failing first
- The replays keep their baselines, or say what moved

## Serves

Design bible §3: hit-stop, 60 ms light and 120 ms heavy

## Outcome

- The frame before the blow and the blow's own now count as one 60th of a second each at most, whatever they took (`GameManager._hold`). A count of frames, as in `HitFlash.gd`, would have shortened the stop on a screen faster than 60 Hz
- On screen after a frame of 110 ms: a heavy at least 100 ms (it was 0 to 37), a light at least 34 (it was 0). At a steady 60 frames nothing changes: 4 frames for a light, 8 for a heavy, and no replay moved
- A long frame can still cost a hit one frame, about 17 ms, because the next one is rushed to catch up
- At a steady 30 frames a second a stop is one frame longer than it was: 69 ms for a light, which was 30 to 34
