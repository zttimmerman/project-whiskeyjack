---
id: apron-clipping
title: "Aprons don't cut into themselves or the tunic on slim people"
status: in-review
kind: fix
targets: []
after: [skirts-on-slim-people]
phase: C
branch: fix/apron-clipping
pr: 105
updated: 2026-12-30
---
## Goal

The user, on the slim-fit photos (2026-12-30): "minor clipping around the waist of the slim man, and the edges of the apron of the slim woman".

## Scope

Seen in the photos at full size:

- **Slim man:** a dark notch at the top of a fold, about 10 cm below the tie and right of centre. The tunic's own belt also shows as a pale strip that crosses the apron's tie at an angle
- **Slim woman:** both side edges fold through the cloth beside them, so the stitched border goes in and out of sight. From the side, a ragged bit of tunic hem shows next to the apron's top corner
- **The check misses all of it:** `cloth.skirt_report` measures only the trousers and boots, not the tunic, and nothing measures the cloth against itself

## Acceptance

- The build measures the tunic coming through and the cloth crossing itself, and refuses both over a set limit. A test shows it refusing today's two slim aprons
- No clipping at the waist or the side edges on a slim man and a slim woman, from the front, turned, side and in the walk, in crops at full size
- The fit the user approved stays: no more than 0.5 cm further off the hips than in `skirts-on-slim-people`
- The shipped characters' files don't change by a byte

## Outcome

What was seen had three causes, all fixed in the kit:

- **The notch and the borders that fold in and out:** the cloth simulation leaves folds lapped over themselves, and drawing the skirt in to the hips lapped more. `clothes.opened` lays them back in order. The side nobody had photographed was the worst
- **The ragged hem beside the apron:** not the tunic, but the trousers showing through it, where `skirts-on-slim-people` pressed it flat
- **The pale strip at the waist:** the tunic's own belt, not level with the apron's ties, with the bib's sides sinking into it. It comes off under a bib

The build measures all of it in every frame of idle and walk, and refuses it (`clothes.THROUGH_MOST`):

| | Slim man, before / after | Slim woman, before / after |
|---|---|---|
| Cloth through itself, standing | 26.4 / 0.0 cm | 18.0 / 0.0 cm |
| Tunic through the apron, most | 1.1 / 0.0 cm | 0.0 / 0.0 cm |
| Off the hips | 3.7 / 3.6 cm | 5.0 / 4.6 cm |

Ten apron fits and five robes on both bodies, `build` -1 to 1, are clean and no further off the hips than before. The shipped characters are unchanged, byte for byte. The user's check: `apron-clipping-look`.

## Serves

Every apron, and any open garment after it.
