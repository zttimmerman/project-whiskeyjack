# 03 — Magic: the Reaches

Magic is **reaching**: opening yourself to a **Reach**, a place a people makes by doing one thing together for centuries. Most lie beside the world; a few are far older. The word comes from mages, who ask how far one another's power extends: *what's his reach?* Most people can't reach at all, and a squad mage can touch one.

**A Reach is as strong as the number of people behind it, and how long they've been at it.** Ordinary spells have ordinary game limits and cost nothing of yourself. Only the deepest forms do. How it all fits together is author's truth, in `08-ages.md`.

## The schools

**The player always sees the plain school name.** The Reach's name is the lore word, for mages and old books.

| School | Reach | What it does | Never |
|---|---|---|---|
| **Fire** | Lowfire | burning; staggers the dead and stops them rising | |
| **Frost** | the Sleet | slowing, freezing, fog, ice walls | |
| **Death** | Death | drain life, curse, weaken, wither, fear; one top spell kills the nearly dead | minions, or plain heavy damage |
| **Necromancy** | Stillreach | raise old bones for a short time, survive a killing blow, fight on wounded | stopping time; commanding the Watch (`08-ages.md`) |
| **Earth** | the Understair | stone armour, walls, quakes | gravity |
| **Healing** | unnamed; as old as Fire | closes wounds, cures sickness | |
| **Nature** | none: old magic that has become part of the world | beasts, weather, roots; shamans ask it | |
| **Storm** | unnamed | lightning, gusts, wind-carried leaps | true flight, which belongs to dragons and gods |

**No school is ever switched off or weakened by where the player goes.** Why, and which grow stronger in very old places, is in `08-ages.md`, section 7.

**Death and Necromancy are opposites.** Death takes; Necromancy won't let go. Death's magic puts the raised down for good.

**Gameplay split:** the **player** starts with no magic. *Kindle* (Fire) is his first, limited by a **cooldown**, with no resource. He may learn other schools much later. **Mages, enemies and the environment** carry the rest.

> **Implementation note:** the MVP cost is a **cooldown only**. It uses the countdown-float pattern the combat code already has (`Player._tick_attack`, `scenes/player/Player.gd:330-340`; `BaseEnemy._attack_cooldown_timer`, `scenes/enemies/BaseEnemy.gd:85`): a `_kindle_timer` for the active window and a `_kindle_cooldown` for the lockout, both ticked in `_tick_attack`. There's no new resource and no HUD change; the weapon's ember glow is the only feedback. **Placeholder, untuned:** 5 s active and 15 s cooldown are guesses, not balanced values. **Stamina is the intended post-slice upgrade.** No stamina exists in code today (`scripts/stats/CharacterStats.gd:9-16`; dodge and attacks are free, `Player.gd:94-107`), and once a pool shared with dodge is built, Kindle's cost moves onto it.

---

## Fire: Lowfire *(player-usable)*

The Reach of banked heat. At its deepest it spends your own warmth.
**Kindle:** set the weapon smoldering for a few seconds, then wait out the cooldown. While it lasts, hits always stagger **Barrow-levies**, and levies killed can't re-form. It strips the **Peat-drowned**'s crust, and it can light a **ward-stone** in melee range.
**Design intent:** one burn per fight, spent on the right moment. After the slice, a stamina cost will make every use trade the roll for the burn.
**Look:** ember motes and heat shimmer, done with Torch Amber particles, never emissive textures.

A blade edge glowing Torch Amber, trailing slow sparks upward through grey rain. Heat haze bends the air around the wielder's hands, and their breath steams. Blackened Iron shows through the glow like coal.

## Necromancy: Stillreach *(enemy and environment)*

The Reach of refused death. It lies close under the terraces and leaks into the graves, where it gets the bones up. The fire on the Hessane ward-stones kept them down. Now the stones are cold, and barrows are breached. Their souls went long ago, and nobody is inside.
**Still-pools:** pale ground patches around breached barrows, where nothing dead lies still. A levy killed inside one re-forms after a delay unless it's Kindled or warded. The Choir-warden can skip the delay.

A patch of ground where cut reeds stand upright, and birds that fell there are on their feet. The mud is bleached Old Bone, with loose bones arranged in rank order. Nothing inside it casts a shadow.

## Frost: the Sleet *(squad mages, Charter, environment)*

The Reach of cold. It slows and it hides, and it's the March's most common one.
**Hooks:** Charter-lamp **fog** shortens detection and the player's lock-on range. An ally mage's **Sleetwall** (scripted) stops arrows, countering Back-file archers. An enemy mage casts the same wall to protect its archers.

A straight wall of sideways sleet, edges glowing faint Overcast Blue. Frost feathers creep over nearby Blackened Iron and Wet Slate. Arrows caught in it hang frozen, then drop.

## Earth: the Understair *(environment only for now; unexplained)*

The Reach of the Longsteps' stone. No human knows who made it.
**Hook (post-MVP):** triggered terraces that shift, rise or seal, as puzzle spaces.

Blocks of mirror-flat Peat Black stone sliding apart along hairline Tarnished Gold seams. No dust falls and no rain beads on them. The scale is wrong for human hands.
