---
id: decide-empty-hand
title: "What the hero can do with an empty hand"
status: needs-user
kind: decision
targets: []
after: [held-weapon-follows-slot]
phase: gameplay-2
branch: null
pr: null
updated: 2026-12-30
---
## Question

He can take his weapon off now, or drop it. What happens when he attacks with nothing in his hand? And should his first blade show a number of its own?

## Options

- **A. Nothing happens** (built). The menu says "You can't attack unarmed." when he looks at the weapon he holds
- **B. Fists.** Weak punches. It needs punch clips, a shorter reach and damage of its own
- **C. The weapon slot can't be emptied,** only swapped. Dropping the last weapon is refused

The number: the Levy Blade adds nothing, because his own attack of 10 always included it. So the menu still says Attack 10 with an empty hand, which hits for nothing. The alternative is to give the blade +5 and the Iron Sword +10 over a base of 5. The totals stay the same, but every old save's attack has to be converted.

## Recommendation

A, and leave the numbers until weapons get their real stats (design bible, section 6). Then move them together.
