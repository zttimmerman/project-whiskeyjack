---
id: younger-faces
title: "Crisp young skin, the hero's new face, and noses that part the lookalikes"
status: done
kind: feature
targets: []
after: [people-variety]
phase: C
branch: feature/younger-faces
pr: 99
updated: 2026-12-29
---
## Goal

Young people look young without going back to playdoh. The user, 2026-12-29: the weathered look "suits characters 30 to 40+, but may be a tad too aggressive for the younger characters. How will the agents make the models look less playdoh-ey without making them too old?"

## Scope

1. **Split what makes skin real from what makes it old.** Real at any age: broken colour, blood in the cheeks, nose, ears and lips, freckles, pores, soft shadow where skin meets hair, hem, nostril and lid, a crisp lip and lid edge, grime. Old: nose-to-mouth lines, bags, cheek and temple hollows, blotches, sallow or grey skin, thin lips. The first stays at full strength; the second follows `age`, near zero at 20.
2. **Firmer planes if paint isn't enough:** a slightly crisper brow, nose, cheekbone and jaw in shape or normals. Not tried yet.
3. **`age` in years reads right.** The ploughman is 20, the shepherd about 20, the herb seller in her twenties, the alewife about 40.
4. **The hero** (`line_soldier`) gets the grounded face, on the younger side: mid twenties, light stubble, the same man. `line_soldier_detail` follows.
5. **Idrenna** stays as approved; build an unshipped comparison photo only. (Changed 2026-12-29: the user preferred the grounded one, so it ships.)
6. **The carter's nose** is shorter (the user: "too long, probably need to shorten"), and the men's nose limits go back towards the survey's.
7. **Alewife and herb seller:** the user wants more than a wider or narrower face: "different noses or other differentiators". Give them clearly different noses, and mouths, lids or brows. The sameness check should ask for a difference in features, not only in outline.
8. **The miller:** a small nose change at most; the user isn't worried about him and the smith.

## Acceptance

- A fresh agent guesses each age from one photo to within about 7 years, and still matches 8 of 8
- Nobody young looks like playdoh beside their own clothes
- `keeper_idrenna` rebuilds byte for byte (until the user chose the grounded one)
- The user sees the hero and the eight on a photo page before the merge

## Serves

The player, every NPC and human enemy.

## Outcome

Built 2026-12-29. The user saw the page the same day: the eight "look fantastic", with three changes, listed last.

- **Blind test:** 8 of 8 matched, nobody taken for the same person, every face believable, no clay. Ages guessed and meant: ploughman 25 and 20, shepherd 20 and 20, herb seller 23 and 22, hero 30 and 25, alewife 43 and 40, smith 47 and 50, carter 68 and 68, miller 60 and 47, weaver 70 and 50.

- **Two strengths instead of one dial** (`skin.py`): each painted line has one for twenty and one for the aged. At any age: creases at the lid, nostril and lip, a clear lip, blood in the cheeks, nose and ears, freckles on fair skin, pores, grime. With the years (hardly at 25, most of it at 40, all at 50): hollows, bags, folds, blotches, grey, less blood. A young man's shaven shadow is a third of an old one's.
- **Firmer planes** (`faces.firmer`): paint alone still left cheeks and noses soft from the side, so a face's normals lean further apart than its mesh's. No vertex moves. In full it draws the fold from nose to mouth, so the young get half.
- **The hero:** `face: {age: 0.08}` and no `grounded: false`. His skeleton is the same. Below the head, all but about 46 of 14,761 triangles are identical; those were cut a little differently when the budget was shared out again. Paint on the clothes differs by 0.4% at the median, from repacking the atlas. All 7 clips measure as before. The judge passed him, and called his stubble faint.
- **The carter's nose** stands out 0.249 of his face's height (was 0.314). Men may go to 0.252 (was 0.320), still past the survey's 0.232 because the craggy head alone has 0.239, and the weaver the user approved wears that head too.
- **Features check** (`cast.py`): nose, mouth, eyes and brow must differ by 0.35 by themselves. The alewife and the herb seller scored 0.29; now 0.8. She has a broad, short nose, a wide mouth and heavy brows; the herb seller a thin, straight nose and a small mouth.
- **The miller:** a slightly shorter nose.
- **Still soft:** cheeks and foreheads of the young seen from the side, because so few triangles carry them; hair and brows are `hair-kit`'s.
- **After the user's look:**
  - **The hero's forehead** had "almost what look like sunspots". Cause: the fine noise (lumps of 2 to 3 mm on so smooth a place), greyed by the dirt. A young forehead now has 40% of the mottling and grime, and varies between warm and cool instead of light and dark.
  - **Stated ages follow the look:** the miller is about sixty and the weaver about seventy. Their faces and settings didn't change.
  - **Idrenna is grounded.** The user: "i kinda like the more sinister/older idrenna". Under a hood the eye sockets are painted lighter (`skin.HOODED`), so her eyes show at talking distance in Level 1 beside a Barrow-levy. Below the head her skeleton, shape and weights are identical (every changed triangle is above 1.6 m); her hands get the same skin paint, and the clothes' colours moved by 0.004 at the median from repacking the texture. Her clips measure the same as before. The judge escalated her (mesh-5) on two things its T-pose views can't show, both unchanged from the approved mesh: photos show the second patch on her right side, and the mantle over the sleeve ends in her idle.
- **Approved by the user from photos, 2026-12-29:** the hero's forehead and Idrenna's final face ("Looks great!"), and her sleeve ends as they are until `cape-over-hanging-arms`.
