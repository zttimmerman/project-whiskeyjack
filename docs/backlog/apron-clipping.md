---
id: apron-clipping
title: "Aprons don't cut into themselves or the tunic on slim people"
status: ready
kind: fix
targets: []
after: [skirts-on-slim-people]
phase: C
branch: null
pr: null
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

## Serves

Every apron, and any open garment after it.
