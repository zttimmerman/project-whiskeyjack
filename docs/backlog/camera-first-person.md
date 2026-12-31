---
id: camera-first-person
title: "First-person camera mode"
status: proposed
kind: feature
targets: []
after: []
phase: later
branch: null
pr: null
updated: 2026-10-02
---
## Goal

The camera is built as swappable modes so first person can follow (§11.4).

## Scope

- a first-person mode on `CameraRig`
- **A rough test view first,** behind a debug key: the user, 2026-12-31, "Such a cam would help a lot with knowing when combat feels "punchy" or "flighty"; does it play like Skyrim combat, or Morrowind". His own model's arms will do, faults and all. It decides whether the full mode is worth its arms and close-up textures

## Acceptance

- `cam_*` checks for third person unchanged

## Serves

§2 camera; §11 decision 4.
