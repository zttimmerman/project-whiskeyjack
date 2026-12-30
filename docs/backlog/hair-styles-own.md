---
id: hair-styles-own
title: "Hair of our own shape, when the pack's styles run out"
status: proposed
kind: asset
targets: []
after: [hair-kit]
phase: C
branch: null
pr: null
updated: 2026-12-29
---
## Goal

Give a person hair the pack doesn't have, without reworking the pack's shapes again and again. The user, 2026-12-29: "we should keep these other hair styles in our back pocket tho for future hair style kits and customizations. we may hit a brick wall quick reiterating over the base hair over and over".

## When to start it

Any one of these, and not before:

- A named character needs a style the pack lacks (a braid, a topknot, thinning hair)
- Two people the player meets in one place would share a hair shape and colour
- A pack shape has had two fix rounds without passing

## Scope

- Use `scripts/shared_body/own_hair.py`: `broad2` for buns, tied and long hair and anything seen from behind; `locks` for short men's hair in close-ups. A style is an entry in `STYLES`
- Fix the fault that's in the way: `broad2`'s front edge on short hair and its lumpy crown, or `locks` breaking into dots at talking distance
- Give it the paint of `hair.py` (its strands, hairline and brows), so it sits beside the pack's hair
- `cast.py` reads hair from the pack's part names, so it takes someone in own hair for bald. Teach it the `style`

## Acceptance

- Judged at the talk camera and from behind before any close-up; at most three fix rounds
- One texture, no alpha, inside the character's triangle budget
- The style is on the sheet of `scripts/tools/trials/hair/styles.py`

## Serves

Named characters and crowded villages.
