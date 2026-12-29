---
id: photo-page
title: "Make the side-by-side photo page the standard human check for looks"
status: done
kind: chore
targets: []
after: []
phase: C
branch: chore/photo-page
pr: 86
updated: 2026-12-29
---
## Goal

The user approves looks the same way every time. Asked for on 2026-12-29: the private artifact pages are the preferred human check, written down and repeatable.

## Scope

- `scripts/review/photo_page.py` builds the page from a spec, and refuses unfair or incomplete comparisons
- The asset-pipeline skill says when a check is needed and the steps

## Acceptance

- The same spec gives the same page; a blind page never names a method; tests run in CI

## Serves

Fewer and quicker checks by the user.

## Outcome

Shipped in PR #86 as `scripts/review/photo_page.py`. First used for the helmet test, then for Keeper Idrenna's approval.
