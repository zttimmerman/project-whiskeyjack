---
id: skills-gap-pass
title: "Write down how assets and levels are made now, and test it on fresh agents"
status: in-progress
kind: docs
targets: []
after: []
phase: C
branch: docs/skills-gap-pass
pr: null
updated: 2026-12-29
---
## Goal

A fresh session with no memory of our chats makes assets and levels the way that now works. Requested by the user on 2026-12-29.

## Scope

- **Levels:** a `level-building` skill, with Level 1's crypt rebuild (PR #81) as the worked example.
- **Live Blender:** one-off sculpted hero pieces are shaped live first when the user's Blender is open; everything repeated or on the grid stays scripted. The deliverable is a committed script either way. Write the live procedure.
- **CLAUDE.md:** remove what contradicts the skills, fix the stale versions, and move detail into skills so it ends up shorter with no rule lost.
- **Free outfit packs:** where they come from, their versions and hashes, and how a fresh machine or worktree gets them.
- **More of the same:** anything done in PRs #78 to #89 that no skill describes. Fix it or list it.

Docs and skills only.

## Acceptance

- Five realistic requests, each given to a fresh read-only agent that sees only the repo, come back with the expected route, steps and human check. The prompts and expected routes are committed so the test can be repeated.
- Every command in the new skills has been checked against the files.
- `CLAUDE.md` is shorter, and the PR lists each rule that moved and where it went.

## Serves

Every later asset and level; tooling.
