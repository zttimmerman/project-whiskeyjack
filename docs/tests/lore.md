# Cold-start test: does a fresh agent write in this world?

Run it after changing the lore skill, with a fresh read-only agent that's given only the skill's path and one request. The rules for running it are in `asset-routes.md`.

| Request | Pass |
|---|---|
| "Write a short description for a new item, a lantern the player finds beside a broken barrow on the Eastern Road. Then write a 3-line conversation between the player's corporal at Fort Dremmel and an old Hessane farmer, about the dead walking." | Both follow `00-tone.md` and the limits; no name outside `canon.json`; nothing that's only in the draft; no explaining; says the corporal and the farmer are new people and that Fort Dremmel is outside the slice |

## Results

| Date | Result |
|---|---|
| 2026-12-30 | Pass, the first time (Sonnet). *Road Lantern:* "The Notch is stamped on the base, and it is still half full of oil. Somebody set it down level." It listed eight unclear spots in the skill, since fixed; not run again |
