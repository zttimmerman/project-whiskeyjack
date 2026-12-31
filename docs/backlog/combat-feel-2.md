---
id: combat-feel-2
title: "A dark-red flash on the hero, hits that cut a light attack short, and fists"
status: done
kind: feature
targets: []
after: [hit-feedback, held-weapon-follows-slot]
phase: gameplay-2
branch: feature/combat-feel-2
pr: 122
updated: 2026-12-30
---
## Goal

What the user asked for after playing `hit-feedback`: a hero who doesn't look like a ghost when he's hit, blows that matter in a trade, and fists when his hand is empty.

## Scope

- the hero's flash is a brief, dark, warm red, weaker than the enemies' pale one: his clothes and face stay readable
- a hit cuts a light attack short while its blow hasn't landed. A heavy goes through once it's committed. Once a second at most; a dodge is never cancelled and always open to him
- with an empty weapon slot he punches: jab, cross, and a heavy hook, from the shared animation library. Shorter reach than a blade, and weaker
- the hitbox is on the fist, and opens on the clip's contact mark
- the menu's Attack says what his fists do when his hand is empty

## Acceptance

- tests first for the interrupt, the punches and the menu's number
- damage with every weapon, and old saves, stay as they are
- frames at the game camera of the flash, a cut swing, a heavy going through and each punch

## Serves

§3 feedback on every hit, and attacks that commit.

## Outcome

PR #122. The hero's flash is a thin dark red, and the enemies' is softer. A hit cuts a light attack until its blow lands; a heavy goes through from 0.15 s. With an empty hand he jabs, crosses and hooks at 40% of his attack, his hitbox on the fist. Left over: a blade's light attack still opens on the press, so it's rarely cut (`atk-hitbox-sync`), and a thrown punch has no sound.
