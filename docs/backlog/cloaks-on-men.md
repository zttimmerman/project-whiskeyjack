---
id: cloaks-on-men
title: "Let the men wear the cloak: a calmer villager idle, or a cloak that hangs past raised elbows"
status: ready
kind: asset
targets: []
after: []
phase: C
branch: null
pr: null
updated: 2026-12-30
---
## Goal

The cloak looks as good on the men as on the herb seller. The user, 2026-12-30: "ideally cloaks should be worn for men as well".

Today it rounds out over the left elbow, because the men's idle holds the elbows out and back. Two rounds on the cloak alone (PR #106) made it better and didn't fix it, so look at the pose first.

## Scope

- **A villager idle with the arms hanging,** from the clips we already have, for men who aren't fighters. The hero and guards keep theirs. Measure each candidate clip's elbow distance from the ribs before building anything
- Only if no clip fits: change how the cloak hangs over an elbow
- Try it on the slim, average and heavy test men. The current idle's cloak stays the comparison

## Acceptance

- Photos from the front, back and both sides beside the herb seller, with no bulge over either elbow
- The build's cloak checks pass on every male body, and the men's other clothes still pass theirs in the new idle
- The asset-pipeline skill says which idle a villager gets, and no longer says cloaks are for women only

## Serves

`clothing-kit`, every cloaked man, and calmer villagers in general.
