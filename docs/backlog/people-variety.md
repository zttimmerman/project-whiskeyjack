---
id: people-variety
title: "Make every person tell apart: heights, more kinds of face, and a sameness check"
status: in-progress
kind: feature
targets: []
after: [shared-body-people]
phase: C
branch: feature/people-variety
pr: null
updated: 2026-12-29
---
## Goal

No two villagers read as the same person with different hair. The user, 2026-12-29: the smith and miller are "the same guy in different hair color fonts", and "all men are the same height, as are all women". They add that repeated characters are normal in open-world RPGs, so aim for a cast that holds up at play and talk distance, not perfection.

## Why it happens

- **Agents pick the same answers.** The smith is `length -0.8, jaw 0.8, cheeks 0.7, nose_width 0.9, age 0.5, build 0.9`; the miller is `-0.8, 0.6, 0.8, 0.9, 0.5, 1`, with the same hair and beard. The recipe's own example held nearly those numbers. The two women match the same way. Nothing compares a new person with the cast.
- **One head per sex,** moved by at most about 8 mm, so its proportions always show through.
- **Height isn't in the brief.** Both men were photographed at 1.0, though the miller's agent chose 0.97; the women at 0.93 and 0.95.

## Scope

1. **`height` in the brief,** in metres, applied wherever the person is shown, with a natural spread on both bodies. Feet, clips and the talking range still work.
2. **A sameness check:** compares a new brief with the whole cast (face, build, height, hair, beard, colours) and fails with the name of the nearest person and what to change. Thresholds are set from the pairs the user judged alike.
3. **Kinds of head:** several clearly different base heads for each sex, picked by name and then adjusted by the settings we have. Compare two free sources on three men first, and keep the better: larger combined shapes of our own, or the shape data of MakeHuman (CC0 for the data, to be confirmed from its own licence file; none of its GPL code). Include what makes faces individual: eye spacing, forehead, ears, chin, a broken nose, slight asymmetry.
4. **The recipe:** no copyable example numbers, "look at the cast first", and which features read at which distance. Plan hair and beards across a village, because the packs have few.
5. **The women's painted eyeshadow** goes, except where a brief asks for it.

## Acceptance

- `line_soldier` and `keeper_idrenna` rebuild byte for byte
- The smith and miller, and the two women, fail the check as they were, and pass after new briefs
- Eight test people (four of each sex) in one photo, without colour differences to help: an agent that hasn't seen the briefs can match each one's front view to their turned view, and names no two as the same person
- The user sees them on a photo page

## Serves

Every NPC and human enemy.
