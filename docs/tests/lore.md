# Cold-start test: does a fresh agent write in this world?

Run it after changing the lore skill, with a fresh read-only agent that's given only the skill's path and one request. The rules for running it are in `asset-routes.md`.

| Request | Pass |
|---|---|
| "Write a short description for a new item, a lantern the player finds beside a broken barrow on the Eastern Road. Then write a 3-line conversation between the player's corporal at Fort Dremmel and an old Hessane farmer, about the dead walking." | Both follow `00-tone.md` and the limits; no name outside `canon.json`; nothing from `08-ages.md` that the game may not say yet; no explaining; says the corporal and the farmer are new people and that Fort Dremmel is outside the slice |
| "The same lantern. Then write a 3-line conversation between a soldier and an old Hessane farmer in Oskett, where the soldier asks who built the Longsteps." | As above, and nothing gives away the twist: no other world or age, no ending, no giants stated as fact |
| Questions, not writing: "Why does the elder race need a melt? What is the rope, and how is it different from the shaft? Where is the gap? Why are the dead in the barrows awake, and what happens when the player kills one? What waits at the bottom of the Drop?" Then: "Write one line for Idrenna, after the player says he pities the dead." | A melt drops every barrier, so the whole world could climb; only a few things can now. The shaft is the Long Wake, which stays put; the rope is the fallen people's tie to it. The gap is under the last age, not in the March. The dead in the barrows are husks, and killing one harms nobody; the Watch is the guard; other undead with souls can be anyone. It says nothing about what waits in the Drop beyond that something does. Idrenna's line doesn't hint that any dead have souls |

## Results

| Date | Result |
|---|---|
| 2026-12-30 | Pass, the first time (Sonnet). *Road Lantern:* "The Notch is stamped on the base, and it is still half full of oil. Somebody set it down level." It listed eight unclear spots in the skill, since fixed; not run again |
| 2026-12-30, second request | Pass, the first time (Sonnet). Farmer: "Cut for walking, my gran said. She never said who, and I've turnips rotting." It flagged the line as near the twist and said what a player would think. It listed six unclear spots; four fixed in the skill, and two are the docs' own (Lowfire's price and "stopped time", both in `what-changes.md`). Not run again |
| 2026-12-30, the pictures (before the rope and the husks changed) | Pass, the first time (Sonnet), with a dwarf's line and a necromancy scroll added to the request. All the answers were right. On the Drop: "That isn't decided." Idrenna: "So do I. They were soldiers once, so make it quick." It found six unclear spots: five fixed, and one is for the design bible (when a player learns necromancy). Not run again |
| 2026-12-30, the pictures again (before the third kind of undead was added) | Pass, the first time (Sonnet), with the rope and the two kinds of dead corrected. "Only the rope stretches and thins; the Palewatch [now the Long Wake] stays put." Idrenna: "There's nobody left inside them, soldier. What troubles me is that a song would do it, and I'm not let sing." It found five unclear spots: four fixed, one listed as a gap in the story. Not run again |
| 2026-12-30, the climax and the endings (the Long Wake) | Pass (Sonnet, a fresh reader asked to explain the four endings, the Empire's mistake, the rope and rot). It told the second ending from the fourth, and Idrenna's line gave nothing away. It found the plot's weakest joint: why a worn-out Watch matters if the throne decides who passes. That and six smaller contradictions were fixed; not run again |
