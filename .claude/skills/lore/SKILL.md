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
| Everything | `00-tone.md` (voice, limits, what never appears), `06-glossary.md`, the names in `canon.json`, and `draft/the-ages.md` with the warning below |
| An item | whichever rows below fit where it's found and who owned it |
| A place | `01-geography.md` |
| A person | `02-factions.md` |
| Magic, or anything odd | `03-magic.md` |
| Something old, or anything near a barrow | `04-history.md`, including its mysteries |
| A creature | `05-bestiary.md` |
| What's in scope now | `07-mvp-slice.md`. If the request is outside it, write it anyway and say so |

**`docs/world/draft/` isn't approved** (check `docs/backlog/decide-world-draft.md`). Read `the-ages.md` so you don't write something it would break. Don't put a fact, name or belief that's only in the draft into the game. When the numbered docs and the draft disagree, the numbered docs win until the user says otherwise.

## 2. Answer these before writing

Keep the answers in your notes or the PR, not in the game text.

1. **Who's speaking, or who made this?** Their job, and what they want today.
2. **What do they believe, and what have they got wrong?** Nobody has the full picture. No speaker is the author.
3. **Which age is it from?** Nearly everything is from now. If it's older, who thinks they know that, and why? Until the draft is approved, write "old" and never "another age".
4. **Which Reach does it touch?** Usually none. The walking dead are Stillreach's work, but talking about them isn't drawing on it. One Reach at most.
5. **What does it cost?** Only if somebody draws on a Reach: it takes something of that Reach's nature. Show the cost before the benefit.
6. **What does the player learn?** One thing at most. Search `data/` for what the area already says, and don't let a passer-by give away what a named character is there to say.
7. **Does it need a new name?** Usually "the well" is better than a name.

## 3. Write it

- **From the bottom of the chain:** boots, rations, weather, whose watch it is. Big events arrive as rumour.
- **Show what was left behind,** not the event: an empty boot, a repaired strap.
- **Limits:** 2 sentences per spoken line. Quest objectives start with a verb and have 12 words or fewer. An item description is 1 or 2 short sentences, and any number the player needs comes last. Its name is plain, 1 to 3 words: what a soldier would call it.
- **Guesses about the deep past:** at most one per area, and it's wrong. Check what the area already says.
- **Tone is grim and plain.** The end of an age is serious: peoples are exterminated and gods die. Gallows humour belongs only in a character's mouth, from someone frightened or tired. Narration, item text, docs and place descriptions never joke.
  - Bad, the author being droll: "The world ended on a Tuesday, which was inconvenient."
  - Good, the author: "Almost everyone died. No one is left to say their names."
  - Good, a tired gravedigger: "Dig it wide. We'll be back tomorrow."
- **An age is crossed into, never climbed or walked down to.** The staircase is a picture of time. The Longsteps are real stone stairs and nothing to do with it.
- **Nobody explains.** If a line would fit in a history book, give it to someone who's tired, or cut it.
- **Then cut a third.** Read it aloud in the speaker's voice.

An item, before and after:

> A sturdy wooden shield carried by an ancient order of warriors.
> Company 4, then 9, then 11. Nobody's scraped the 11 off yet.

## 4. Names

`docs/world/canon.json` is the only list. `ci/lore_names.py` explains its fields and enforces them.

1. Use a name that's already there.
2. If you need a new one: search the web for it (the name alone, no project details), and drop it if a known setting uses it. Add it as `proposed`, with its source file, and ask the user. **The check refuses proposed names in game text,** so write around it until then.
3. When the user approves it, it goes into its source file and becomes `canon`. The glossary is full at its cap: folding one entry into another makes room. Don't raise the cap.
4. To replace a name, mark the old one `retired` with `use`, and fix whatever the check then finds.

## 5. Check it

Run `python3 ci/data_lint.py`, or `python3 ci/lore_names.py "the text"` for names in something you haven't saved. The lint catches retired, banned, unapproved and unknown names, and over-long lines. **It can't tell whether:**

- a real name is used truthfully, or a speaker knows too much
- a cost is missing, or the tone is off
- the idea is borrowed, under a name of our own
- a new name made of ordinary words opens a sentence or sits in a title
- text put together by a script, or a new name on a sign in a scene, is right

So check those yourself, against the questions above. New characters, places, creatures and Reaches go to the user before they ship, as do changes to the numbered docs.
