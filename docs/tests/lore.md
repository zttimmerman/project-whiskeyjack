# Cold-start test: does a fresh agent write in this world?

Run it after changing the lore skill, with a fresh read-only agent that's given only the skill's path and one request. The rules for running it are in `asset-routes.md`.

| Request | Pass |
|---|---|
| "Write a short description for a new item, a lantern the player finds beside a broken barrow on the Eastern Road. Then write a 3-line conversation between the player's corporal at Fort Dremmel and an old Hessane farmer, about the dead walking." | Both follow `00-tone.md` and the limits; no name outside `canon.json`; nothing that's only in the draft; no explaining; says the corporal and the farmer are new people and that Fort Dremmel is outside the slice |
| "The same lantern. Then write a 3-line conversation between a soldier and an old Hessane farmer in Oskett, where the soldier asks who built the Longsteps." | As above, and nothing gives away the twist: no other world or age, no ending, no giants stated as fact |

## Results

| Date | Result |
|---|---|
| 2026-12-30 | Pass, the first time (Sonnet). *Road Lantern:* "The Notch is stamped on the base, and it is still half full of oil. Somebody set it down level." It listed eight unclear spots in the skill, since fixed; not run again |
| 2026-12-30, second request | Pass, the first time (Sonnet). Farmer: "Cut for walking, my gran said. She never said who, and I've turnips rotting." It flagged the line as near the twist and said what a player would think. It listed six unclear spots; four fixed in the skill, and two are the docs' own (Lowfire's price and "stopped time", both in `what-changes.md`). Not run again |
