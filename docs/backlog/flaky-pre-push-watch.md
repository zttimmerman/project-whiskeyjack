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

## Scope

- wait for drawn frames after each `_frames(3)` in that test, and in any other that checks the prompt

- if it recurs, capture the gdUnit4 report and find the test

## Acceptance

- the flaky test is fixed, or the item is dropped after a few weeks with no recurrence

## Serves

Test reliability.
