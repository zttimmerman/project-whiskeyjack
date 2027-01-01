---
id: flaky-pre-push-watch
title: "Make the tests that failed now and then deterministic"
status: in-progress
kind: fix
targets: []
after: []
phase: gameplay-2
branch: fix/flaky-tests
pr: null
updated: 2026-12-31
---
## Goal

The pre-push hook ran `tests/run.sh` to exit 100 once, and then three tests failed now and then on 2026-12-31:

- `test_the_prompt_goes_when_the_key_would_do_nothing`, `test_interact.gd:216`, in CI on a docs-only PR (#127) and in pre-push runs
- `test_flash_lasts_a_tenth_of_a_second`, `test_hit_feedback.gd:100`: 0.022 s where 0.063 to 0.137 is allowed
- `test_the_blow_is_where_his_fist_is`, `test_fists.gd:115`: the jab 0.22 m off his hand, limit 0.20

## Scope

- Reproduce each, find its cause, and fix the timing, without wider limits or retries

## Acceptance

- Each fails on demand before, and passes many runs on a busy machine after

## Serves

Test reliability, and design bible §3 (the hit flash).

## Outcome

One cause behind all three: on a slow frame Godot runs several physics frames before it draws one. `--frame-delay 20` or `40` makes every frame slow, and brought out the first and third, and three more that hadn't failed yet (two flinch tests and one in `test_blocking.gd`).

- **The prompt and the fist were test timing.** The prompt is set on a drawn frame. A fist's blow goes where his fist was last drawn, and the test looked after it had been drawn again
- **The flash was a bug in the game.** Its clock counted the time of the frame before the blow, so a frame of 110 ms left nothing of the flash on screen. `tests/test_flash_after_a_hitch.gd` holds it, on the real clock
- **`tests/run.sh` now runs at a fixed frame rate,** one drawn frame for every physics frame, as the replays do. The whole run takes about 45 s, from 5 minutes 24

After: 30 runs of the four suites, five at a time with up to 40 ms added to each frame, and no failure.
