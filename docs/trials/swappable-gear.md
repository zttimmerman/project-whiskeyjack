# Swappable gear (2026-12-30)

**Question:** can the hero change clothes in the game without gaps or clipping, at a fair cost? (`spike-swappable-gear`)

**Answer: yes, with two misses to fix before it ships.** Two chest pieces and two pairs of boots swap at run time in all four combinations, with one belt over both. Drawn as one surface he costs what today's mesh does. The misses: the tunic stretches too much in the dodge, and from above you see further into the gambeson's open collar than today. Nothing that ships has changed.

![all four combinations, today's hero first](swappable-gear/stand.jpg)
![waist, waist in the heavy attack, neck and knees](swappable-gear/close.jpg)

Rows: today's hero, gambeson and greaves, gambeson and low boots, tunic and greaves, tunic and low boots.

## Method

**No piece is fitted to another piece. Each is fitted to the body and to four lines all of them share.** So the work grows with the number of pieces, not of combinations.

- **The body is one nude figure cut into ten regions:** head, hair, neck, torso, upper arms, forearms, hands, fingers, legs, feet. A piece lists the regions it hides. Putting it on switches those off; nothing is cut in the game.
- **The four lines:** the *neck* (a collar stands 7 mm off it and moves with it), the *belt line* (a chest piece lies just under the belt's face and moves with it), the *waistband* (his waist is inside the trousers' top), the *elbow* (the bare arm takes the sleeve's shape there).
- **Faces nobody can see** are dropped from a piece where the piece itself or a body 3 cm thinner covers them. Never because of another garment, since that one can come off.
- **Rules** (`pieces.py`): one piece per slot; a belt needs a chest piece; two pieces may not fill the same space. The tunic's cuffs and the bracers both fill the forearm: worn together, cuff shows through bracer on up to 3.0% of him, so the rule refuses it.
- **Drawing:** the worn pieces are joined into one surface each time he changes clothes, and a small shader picks each piece's texture.

Rejected: cutting the skin at run time (slow, ragged edges), one mesh per combination (they multiply), and fitting pieces to each other (every new piece reopens the old ones).

## Cost

Mac, 24 heroes running to get a difference that can be measured; three rounds agree.

| | Today's one mesh | Separate pieces | Joined |
|---|---|---|---|
| Draw calls for him | 2 | 9 | 2 |
| Render CPU, one hero | 0.33 ms | 2.08 ms | 0.33 ms |
| Frame, crowd of 24 | 9.3–10.1 ms | 55.6–58.1 ms | 9.8–10.6 ms |
| One change of clothes | – | 0.9 ms (worst 7.4) | 3.1 ms (worst 9.7) |
| Textures | 0.7 MB | 1.8 MB | 1.8 MB |
| Mesh buffers | 0.7 MB | 0.6–0.8 MB | that, plus the joined copy |

**Separate pieces are out:** the renderer pays for every skinned surface in every frame. The joined shader has room for 8 textures, which is the body and 7 slots.

**Triangles:** 14,952 and 14,953 with the gambeson, 13,505 and 13,506 with the tunic. The art bible's limit is 15,000, so the gambeson leaves no room for a helmet or a cloak.

## Clipping

Rays from six sides, in 7 clips. Percent of him, worst frame. "Through" is an inner layer showing in front of the one over it; "inside" is a look into empty clothes.

| Outfit | Skin through | Cloth through (idle / run / dodge) | Inside (idle / run / dodge) | Stretch against the artist's (limit 1.15) |
|---|---|---|---|---|
| Today | 0.46 | 0.6 / 2.0 / 2.2 | 0.3 / 0.6 / 3.9 | passes |
| Gambeson, greaves | 0.25 | 1.1 / 2.3 / 3.2 | 1.0 / 1.5 / 3.8 | 1.09 |
| Gambeson, low boots | 0.26 | 1.0 / 2.1 / 2.6 | 1.3 / 2.2 / 3.9 | 1.09 |
| Tunic, greaves | 0.11 | 0.3 / 0.4 / 1.0 | 0.2 / 0.2 / 2.4 | **1.22 in the dodge** |
| Tunic, low boots | 0.05 | 0.3 / 0.3 / 1.0 | 0.6 / 0.8 / 2.3 | **1.22 in the dodge** |

- The tunic is cleaner than today's hero except for its stretch. **The gambeson is worse than today's hero** in most clips: mostly the vest against its own collar, and the vest against the belt when he dies (2.2%).
- Trousers through either hem stay under 0.2%, and through either pair of boots under 0.3%.

## What still looks wrong

- **The gambeson's collar is open at the top:** from above you see the inside of the vest.
- **The front hem:** a raised thigh pushes over it in the run and the heavy attack, as it does today.
- **The greaves' rivets** are brighter than on today's hero.
- **The trousers bunch at the knee** over low boots. That's the pack's shape; tall greaves hide it.
- **Undressed:** with a bare chest a grey band of his shorts shows over the trousers, and the elbow has a reddish seam. With bare feet the trousers' hem is ragged.
- **The gambeson keeps a painted chest strap,** so it shows a strap as well as the belt.

## What a new piece costs

- **A garment the packs already have:** one entry in `pieces.py`, plus dyes. Machine time is about 2 minutes to build everything, under a minute to check and 10 for the photos. Expect one or two fix rounds; the first pieces took three, which went into the shared lines.
- **A rigid piece** (helmet, bracers): its usual scripted build, plus an entry. It needs a lower collar and hair to hide, which regions already allow.
- **A new soft garment** (long gambeson, cloak): the garment itself is the cost, as before. Then one entry.
- **Checks grow with pieces that touch,** not all combinations: a new chest piece is checked with each belt, trousers and gloves.

## The belt for villagers

The belt here is the loose tunic's own, split off as a piece. For villagers to wear it: add `belt` to `catalog.PARTS`, drop it from `peasant_tunic` and `f_loose_tunic`, seat the tunic on the belt line in `build.py`, and list `belt` in every tunic brief. Apron briefs leave it out, so `clothes.belt_off` goes. Pouches and herbs then hang from the belt. It changes the bytes of every villager in a tunic, so they need a rebuild and a look. The women's belt line is untested.

## Rerun

`python3 scripts/tools/trials/gear/gear.py build | check | photos | clean` (needs the packs; two builds are byte-identical).
