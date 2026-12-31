---
id: flaky-pre-push-watch
title: "Watch for a flaky test (pre-push exited 100 once)"
status: proposed
kind: fix
targets: []
after: []
phase: gameplay-2
branch: null
pr: null
updated: 2026-12-31
---
## Goal

The pre-push hook ran `tests/run.sh` to exit 100 once; not reproduced.

**Caught on 2026-12-31,** in CI on a docs-only PR (#127, run 53038670160): `test_the_prompt_goes_when_the_key_would_do_nothing` in `tests/unit/test_interact.gd`, line 216. It waits three physics frames, but the prompt updates on a drawn frame, and three physics frames can fall in one. `test_the_prompt_names_the_key_and_the_person` already waits two `process_frame`s more for this reason. Whether this was also the first failure isn't known.

**A second one the same day,** in the pre-push run on a Mac: `test_flash_lasts_a_tenth_of_a_second` in `tests/unit/test_hit_feedback.gd`, line 100, measured 0.022 s where 0.063 to 0.137 is allowed. The cause isn't known.

## Scope

- wait for drawn frames after each `_frames(3)` in that test, and in any other that checks the prompt

- find why the flash test measured short
- if another recurs, capture the gdUnit4 report and find the test

## Acceptance

- the flaky test is fixed, or the item is dropped after a few weeks with no recurrence

## Serves

Test reliability.
