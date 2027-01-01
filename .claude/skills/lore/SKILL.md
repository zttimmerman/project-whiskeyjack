---
name: lore
description: How to write anything the player reads or meets so it fits this project's world - quests, dialogue, item names and descriptions, signs, place names, new characters, creatures and magic. Use before writing or changing any of those, before naming anything, and when checking whether a line, name or idea fits the world.
---

# Writing for this world

**Execution:** plain files and one script, `python3 ci/data_lint.py`. No editor, MCP or paid call.

This skill holds the questions to answer. The answers are in `docs/world/`; don't copy them here.

## 1. Read first

| For | Read, in `docs/world/` |
|---|---|
| Everything | `00-tone.md` (voice, limits, what never appears), `06-glossary.md`, the names in `canon.json`, and `08-ages.md` with the warning below |
| An item | whichever rows below fit where it's found and who owned it |
| A place | `01-geography.md` |
| A person | `02-factions.md` |
| Magic, or anything odd | `03-magic.md` |
| Something old, or anything near a barrow | `04-history.md`, including its mysteries |
| A creature | `05-bestiary.md` |
| What's in scope now | `07-mvp-slice.md`. If the request is outside it, write it anyway and say so |

**`08-ages.md` is author's truth.** Read it so you don't write something it would break. Its section 9 says what the game may show or say, and when; until the twist, nothing else in it may reach the player. Anything marked **OPEN** or **PROPOSED** there, or listed under its "Gaps in the story", isn't yours to settle. Names marked *proposed* in the glossary can't go in the game yet.

### The pictures, in short

We explain this world with pictures, and each has been misread. The full list is `08-ages.md`, section 2; the drawings are `docs/world/diagrams/the-torn-reach.html`.

| Picture | It means | It doesn't mean |
|---|---|---|
| **The stair** | each age is a real world, set on the one before. Every age adds weight, and the stair can't bear another | a timeline, or smaller and smaller worlds. You can go there, not back in time |
| **The melt, the setting** | an age ends as its Reaches run together, then harden into a new world | lava, or magic being lost: it becomes nature |
| **Older steps** | our world with things missing. Nothing new can begin there: no seed, no child, no new Reach. Stranger the lower you go, a little at a time | a Reach, which is a place with its own law; or a place that's rotting or hostile |
| **One barrow, two ages (anchored)** | a lasting Reach works like a pin through two ages. What it holds is one thing standing in both: break its door here and it's broken there. Only what's held is shared, so the hill around it can be a mountain there | a mirror, a copy, or something lifted into the new age; or a barrow inside Stillreach. The barrows are in our world; only the soldiers of the Watch are inside Stillreach |
| **The shaft** | a Reach that lasts, running beside several ages | a tunnel through them |
| **The tell** | the shaft seen from inside: one law all the way through, and a layer from each people, beside that people's own age | the steps. A layer is one people's part of one Reach, not a world |
| **The torn Reach, and its threads (the rope)** | Stillreach tore in two when the elves' world fell. Up here: the human layer, then broken pieces of the elves' city hanging in the gap, with the throne on one. The threads are the Reach itself, stretched. The fallen climb them, and want to pull the halves together and land on top of our world | a whole shaft; a tie of blood only; or a way back into the gap |
| **The gap / the dropped step / the Drop** | the hole, where reality isn't / the world that fell from it, now lower than the first step / the outside it's falling through, with no floor | one place with three names, or an unfinished world |
| **The three kinds of undead** | husks: old bones with nobody inside, attacking whatever moves. The Watch: soldiers with their souls, holding a line deep down. Others with souls: anyone held at the moment of dying, who can speak and want things. Everything met so far is a husk. The Hessane song reaches only the Watch, and lets them rest. Fire on a ward-stone is what keeps husks down. The Hessane think the song does it | that every risen skeleton guards something, that the song quiets husks, that the Watch causes them or holds Stillreach together, that a soul makes one evil, or that burial sends a soul to Stillreach |
| **Holding on against a pull** | undeath tires, and Death doesn't | two equal powers, or stopped time |
| **Souls wearing thin** | waking and fighting use up the Watch; sleep slows it. Undeath freezes nothing: it stops things finishing, so in Stillreach a worn man is never let go | that bare bones are worn out. A husk has nothing to wear |

## 2. Answer these before writing

Keep the answers in your notes or the PR, not in the game text.

1. **Who's speaking, or who made this?** Their job, and what they want today.
2. **What do they believe, and what have they got wrong?** Nobody has the full picture. No speaker is the author.
3. **Is it now, or old?** Nearly everything is from now. If it's old, who says so, and do they have any reason to know? Then apply section 3, "Before the twist".
4. **Which Reach does it touch?** Usually none. `03-magic.md` lists the schools: each does one job, so don't give one another's work. The player sees the plain school name (Fire, Necromancy), never the Reach's. The walking dead are Necromancy's work, but talking about them isn't drawing on it. One school at most.
5. **What does it cost?** An ordinary spell has a cooldown and no bodily price. Only the deepest forms take something of the user: if it's one of those, show the cost first.
6. **What does the player learn?** One thing at most. Search `data/` for what the area already says, and don't let a passer-by give away what a named character is there to say.
7. **Does it need a new name?** Usually "the well" is better than a name.

## 3. Write it

- **From the bottom of the chain:** boots, rations, weather, whose watch it is. Big events arrive as rumour.
- **Show what was left behind,** not the event: an empty boot, a repaired strap.
- **Limits:** 2 sentences per spoken line. Quest objectives start with a verb and have 12 words or fewer. An item description is 1 or 2 short sentences, and any number the player needs comes last. Its name is plain, 1 to 3 words: what a soldier would call it.
- **Guesses about the deep past:** at most one per area, and it's wrong. The Longsteps are the exception: people argue over them, so a right guess may sit among wrong ones. Check what the area already says, in `data/` and in `08-ages.md`, section 9: Oskett's guess is that the dead want their land back.
- **Tone is grim and plain.** The end of an age is serious: peoples are exterminated and gods die. Gallows humour belongs only in a character's mouth, from someone frightened or tired. Narration, item text, docs and place descriptions never joke.
  - Bad, the author being droll: "The world ended on a Tuesday, which was inconvenient."
  - Good, the author: "Almost everyone died. No one is left to say their names."
  - Good, a tired gravedigger: "Dig it wide. We'll be back tomorrow."
- **Nobody explains.** If a line would fit in a history book, give it to someone who's tired, or cut it.
- **Then cut a third.** Read it aloud in the speaker's voice.

An item, before and after:

> A sturdy wooden shield carried by an ancient order of warriors.
> Company 4, then 9, then 11. Nobody's scraped the 11 off yet.

### Before the twist

The game hides something about the world until near the end of Act I. **Everything that ships today is before it.** `08-ages.md`, section 9, says what it is and who knows.

- **May be shown, never explained:** things too large, too old or too orderly, and rites nobody can translate.
- **May be said, and misread:** "before", "the old people", "the builders". Everyone takes these to mean the past.
- **May be shown and said freely:** elves, dwarves and other non-humans, and the Empire driving them out. Few live in the March.
- **Never, in any words:** that there is or was another world like this one; that this one could end; that a barrow or a well stands in two ages; what the Empire is really doing, who advises it, or why it banned the song; what the elves are ashamed of; that dwarves were giants. (That giants cut the Longsteps is a common theory, and may be said as one.)
- **Never hint that some of the dead still have their souls,** or that any of them guard anything. Clearing the husks on the road harms nobody, and a Keeper may say so. The ones that stand in ranks and don't attack may be seen, and nobody explains them.
- **Two secrets are never explained, before the twist or after:** what waits far down, and what may be above. Never name, show or describe either, or link them. What falling stars were before they fell is never decided either.
- No commoner's saying, soldier's joke or mad old man may hint at any of it.
- In a PR or a report, mark anything that comes near the line, and say what an ordinary player would think it means.

`canon.json` marks the words that would give it away with `reveal`, and the lint refuses them. A file the player can only reach after the twist is listed in `after_reveal`.

## 4. Names

`docs/world/canon.json` is the only list. `ci/lore_names.py` explains its fields and enforces them.

1. Use a name that's already there.
2. If you need a new one: search the web for it (the name alone, no project details), and drop it if a known setting uses it. Add it as `proposed`, with its source file, and ask the user. **The check refuses proposed names in game text,** so write around it until then.
3. When the user approves it, it goes into its source file and becomes `canon`. The glossary is full at its cap of 30: folding one entry into another makes room. Raising the cap is the user's call.
4. **An ordinary word can fail too,** when a sentence or title starts with it and `docs/` never uses it in lower case ("Tinker"). That isn't a name: add it to `ordinary` in `canon.json`, or reword. The command line reads text as a sentence, so try an item's name there in lower case; in its `.tres` file, capitals are fine. Only world names need an entry, not every item.
5. To replace a name, mark the old one `retired` with `use`, and fix whatever the check then finds, in the game text and the world docs. `git grep -il <old name>` finds the skill, the drawings and the backlog.

## 5. Check it

Run `python3 ci/data_lint.py`, or `python3 ci/lore_names.py "the text"` for names in something you haven't saved. The lint catches retired, banned, unapproved and unknown names, listed spoilers, and over-long lines. **It can't tell whether:**

- a real name is used truthfully, or a speaker knows too much
- a line gives away the twist in other words
- a cost is missing, or the tone is off
- the idea is borrowed, under a name of our own
- a new name made of ordinary words opens a sentence or sits in a title
- text put together by a script, or a new name on a sign in a scene, is right

So check those yourself, against the questions above. New characters (a nameless walk-on with lines counts), places, creatures and Reaches go to the user before they ship, as do changes to the numbered docs.
