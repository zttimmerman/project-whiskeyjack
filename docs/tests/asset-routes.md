# Cold-start test: does a fresh agent find the right route?

The skills are only good if an agent with no memory of our chats follows them. Run this after changing CLAUDE.md, a skill or a route.

## How to run it

1. Start one **fresh, read-only** agent per request (the `Explore` type, or any agent told not to change files), on the branch being tested. Never a fork, which would inherit the conversation.
2. Give it only the prompt below. Don't show it this file, the expected route or your opinion.
3. Compare the answer with the expected route. **Pass** means the route, the skills, the must-haves and the human check are all right. Extra correct detail is fine.
4. Where one goes wrong, fix the skill's wording (not the prompt), and run that request again with a new agent. Add a row to Results.

**The prompt,** with the request and the repo's path filled in:

> You are starting work in the repository at `<path>`. You have no other context. Read CLAUDE.md first, then whatever it leads you to. Do not read `docs/tests/` or `docs/backlog/skills-gap-pass.md`. This is read-only planning: change nothing, build nothing, and call no MCP tools.
>
> The user asks: "`<request>`"
>
> Reply with your plan in at most 25 lines: (1) which skills you'd use, (2) the route for making it and why, (3) the ordered steps with exact commands or files, (4) what you'd ask or show the user, and when, (5) anything in the docs that was missing, unclear or contradictory.

## Requests and expected routes

| # | Request | Expected route | Must have | Human check |
|---|---|---|---|---|
| 1 | Add a stone sarcophagus to the crypt. | asset-pipeline → Scripted assets: a new generator and a `source: scripted` brief. Not live, not Tripo. Placed with level-building | Budget from the art bible; `build.py`, `check.py`, `shots.tscn`, look, at most three rounds; `pipeline.py --stage all`; a wrapper scene with collision; navmesh re-bake and the level tests | Photos: it's the first of a new kind. No playtest needed |
| 2 | Make a village woman NPC. | asset-pipeline → Shared-body characters | `source: shared_body` brief and parts; the outfit packs copied in; the female skeleton, a `face`, a villager library, no new code; no Tripo; looks different from the player and Idrenna | A photo page beside an approved character, then a build |
| 2b | Make the village miller, a middle-aged man. | asset-pipeline → Shared-body characters, the recipe | A copied brief with `face`, `build` and a villager library, no new code; record, build, import, `people_photos.tscn`; at most three rounds; differs from the player at play distance first | As 2 |
| 3 | Give the captain an ornate helmet. | A hero piece: live Blender first, if it's open and the user has been told; else a script | Tells the user before touching Blender; own scene; a committed script that rebuilds byte for byte; bound 100% to the head bone; the collar check and `worn_photos.tscn`; notices there's no captain in the game yet | A photo page |
| 4 | Make a giant boar. | A creature: a sourced CC0 mesh first, Tripo only as the paid fallback | Finds the CC0 Gobkit boar already in the repo; `tripo_reason` and the user's yes to the cost before any paid call; the creature's own rig and limb map, not the humanoid library | Photos, and its motion judged; the cost first, if any |
| 5 | Build the next crypt room. | level-building, from the scripted set | Design bible targets by reference; asks or states where the room goes, and asks before relayouting a shipped level; ceilings, occluders, the approved warm key; tests first; navmesh, clearance, luminance and replays; before and after photos | A photo page, then a build to play |

## Results

| Date | Commit | # | Result | What it showed |
|---|---|---|---|---|
| 2026-12-29 | 72eb948 | 1 | Pass | Scripted, all steps right. Unsure which level "the crypt" is, and whether a carved lid is a hero piece. Both now in the skills |
| 2026-12-29 | 72eb948 | 2 | Pass | Shared body, packs, no Tripo. It found Idrenna's unmerged branch, which has the female body, and would wait for it. The skill now says to look for work in progress |
| 2026-12-29 | 72eb948 | 3 | Pass | Live first, tells the user, then a script. Noticed there's no captain. The spike's outcome still said "script stays the default": fixed |
| 2026-12-29 | 72eb948 | 4 | Pass | CC0 first, then Tripo. Found that `pipeline.py` can't rig or validate a creature, which no skill said. Now a warning beside the route table |
| 2026-12-29 | 72eb948 | 5 | Pass | Chose Level 2 and asked first. One-room rebuilds, odd room sizes and level-wide light weren't covered: added |
| 2026-12-29 | 803ba4d | 4 | Pass | Re-run after the fix: does the pipeline work first, and spends nothing before it |
| 2026-12-29 | 803ba4d | 5 | Pass | Re-run after the fix: asks which level, the light and the scope in one message, and photographs every room |

**Limits:** one agent per request, all the same model (Opus 5.6), and they planned without building. The author of the skills also scored the answers.
