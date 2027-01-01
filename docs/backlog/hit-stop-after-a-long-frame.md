---
id: hit-stop-after-a-long-frame
title: "A long frame at the blow eats the hit-stop"
status: proposed
kind: fix
targets: []
after: [flaky-pre-push-watch]
phase: gameplay-2
branch: null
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
