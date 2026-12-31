---
id: world-ages-and-reaches
title: "Draft the deeper world: ages, Reaches, the Kept and gods, with a lore skill and checks"
status: done
kind: docs
targets: []
after: []
phase: C
branch: docs/world-ages
pr: 110
updated: 2026-12-30
---
## Goal

Write down the world the user and the orchestrator agreed in chat, so every later quest, line of dialogue and place follows it. The user: "Probably will tweak this over time, but I love it!" and "We should make sure we have deterministic harnessing to ensure these concepts are baked in like a lore bible skill."

**The user approved it, with changes, and PR #110 adopts it. `docs/world/08-ages.md` is the truth now.** The rest of this item is the first brief, kept as a record; much of it has been replaced.

## Agreed (the user liked these; exact names can still change)

**Ages**
- **The Tread** is the current age, the top step, where normal life is. Older ages lie beneath it. The staircase is the order things were made in; nobody walks down it
- **Living peoples make Reaches:** one people doing one thing together for centuries. Many Reaches lie beside the Tread at once, each behind a barrier. Some beings can break barriers
- **How an age ends:** the strongest people's god wakes and pulls the other Reaches in, the barriers fail, the Reaches melt together, draw the substance out of the old world, and set as new ground. That's the new Tread; what's left of the old age is the step below
- **Why:** a Reach is one people's picture of the world. One picture shared by everybody is what "real" means
- **No age returns.** The way steps are made repeats, the ingredients never do. It isn't a wheel, the world isn't shrinking, and every age is the same size
- An age lasts a few thousand years, never the same twice (suggested, not contradicted)

**What happens to a Reach at the end of an age**
- Most melt in: their magic becomes nature in the next age and can't be drawn on again. Some magic is lost forever
- A few refuse to melt and stay, frozen and powerful, on the older step. Stillreach is one
- A few are shared by every people and carry on. Fire (Lowfire) is one; healing, at a price, and burying the dead are candidates. Three or so at most

**Visiting an older age**
- You cross over in the same spot, where layers wear thin or through something every age shares. It's what remains of that age, not the past, so its history can't be changed
- **The overlap is imperfect (the user):** near a mountain on the Tread you may find a hill, or a larger mountain, in a very different climate, with a sense of deja vu
- **Some regions are lost forever, and some are new and match nothing in any other age (the user).** Suggested: new land has no older age beneath it, so no barrows and no old magic; a lost region has nothing above it, so you must walk back to cross home
- No living mortals. Echoes, some of the Kept, and the starving god who ended that age
- Reasons to go: a dead age's magic, learning how the last age ended, and the bottom, where some believe whoever began it all can make them divine. What's at the bottom isn't decided: ask, don't invent

**Telling them apart in play**
- An older age feels like "I know this place": a whole world with weather, distance and decay
- A Reach feels like "this isn't a place": one people's obsession made solid, one ruling colour, one strange law, no map

**People and power**
- Drawing on a Reach costs something of that Reach's nature. Depths: Touch, Hold, Walk; you earn your place inside by force, bargain or sacrifice
- **The Kept** are held by a Reach: unageing, and killable by another Kept, by being cut off from their Reach, or through its weakness. You may draw on several Reaches but only one can keep you, and their claims fight. Fighters who never cast can be Kept too, with the power carried in the body
- Mortals facing a Kept flee, kneel, or come in numbers with tools that cut them off
- **Gods:** a Reach is Empty, Woken (a people's belief) or Claimed (a mortal took the seat). Lowfire's seat is empty; Stillreach was claimed by the levies' last commander, who never stood them down; the Sleet's god is forgotten; the Empire's is waking, and the capital has been silent for two years
- **Peoples peak and fall:** the waking god gives power, they lean on it, and they stagnate or collapse
- The hero has one origin: a mortal soldier with no powers at first. Full Kept status comes near the end. Endings: take, refuse or break the seat
- Nobody in the world has the full picture. Each people believes its own piece (a stair, a road, a ladder down)

## Never

- Names, places or signature plots from Malazan, Warhammer 40k, The Wheel of Time, Dark Souls or any published setting. In particular: no wheel of ages, no "first flame", no people undead through a fire ritual, no sleeping god who dreams the world
- Chosen ones or lore dumps (`docs/world/00-tone.md`). Gods stay rare, and mostly rumour

## Scope

1. **The draft**, in `docs/world/draft/`: how the world works, magic and power, gods and the Kept, and a history of ages. Mark every sentence that's your own invention, so the user can see what they haven't agreed to
2. **What changes:** a table of each line in `docs/world/00`–`07`, the quests and the dialogue that the draft contradicts, with the proposed new wording. List which existing facts it explains (the barrows, the Hessane rites, the Longsteps, the levies)
3. **The diagrams:** `docs/world/draft/diagrams.py <out.html>` draws the page the user approved. Add the imperfect overlap and the lost and new regions. Look at your pictures
4. **What the game says out loud:** the few things a player learns in the first area, and who gets each belief wrong
5. **The lore skill,** `.claude/skills/lore/`: read before writing any quest, dialogue, item text, place, creature or character. It holds the questions to answer (which age, which Reach, who believes this, what does it cost), not a second copy of the lore
6. **Checks in `ci/data_lint.py`,** test-first: one canon file as the only source of names and their status, then fail on retired or banned terms in player-facing text, and on capitalised world names that aren't in canon. Extend the glossary's limit of 25 entries, don't break it. Say plainly what a check can't judge

## Acceptance

- The user approves the draft before anything replaces the current docs
- A fresh agent, given only the skill, writes a short item description and a 3-line conversation that follow the rules
- The new checks fail on a planted mistake of each kind, and pass on today's data

## Serves

`docs/world/`, every quest and dialogue, `barrow-levy-rework`.

## Outcome

PR #110. `docs/world/08-ages.md`, `canon.json`, the drawings and the `lore` skill. What's still open is in `decide-world-names`.
