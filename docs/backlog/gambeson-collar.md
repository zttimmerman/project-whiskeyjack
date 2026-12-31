---
id: gambeson-collar
title: "The gambeson's collar pokes out under the hood"
status: needs-user
kind: decision
targets: []
after: []
phase: C
branch: null
pr: null
updated: 2026-12-30
---
## Question

The gambeson is a separate piece now, and its standing collar comes out through the sides of the hood behind his neck, more than on today's one-mesh hero. Three fix rounds (`gear-to-ship`) mended the front and didn't mend this, so the work stopped, as our rule says. May it have another try with a different method, and does the gear wait for it?

The misses are in `data/gear/pending.json`. CI keeps them from getting worse.

## Options

- **A:** one more try, another way: his neck gets a second, slimmer version that shows only inside a standing collar. That's what the one-mesh hero does. The three rounds all moved the collar instead, and there's no room for it between the neck and the hood
- **B:** drop the standing collar and keep the hood, so his bare neck shows inside it
- **C:** ship it as it is

## Recommendation

A, before the gear merges: he starts the game in the gambeson, and the camera is behind him.
