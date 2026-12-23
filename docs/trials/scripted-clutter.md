# Trial: scripted clutter (2026-12-23)

**Superseded:** the full set is `docs/trials/scripted-crypt-set.md`. The tools moved to `scripts/scripted_props/`, and the trial's meshes and scenes were removed with that move, so the paths and commands below only work at commit `812a0d1`.

**Question:** can committed, seeded Blender scripts give us good dark-fantasy clutter with few loops and little human checking? (`spike-scripted-clutter`.) Free, no generation calls. A trial-only exception to CLAUDE.md's rule against hand-coding complex meshes.

**Answer: yes for hard surfaces, by a wide margin over the KayKit pieces.** Four assets and two variants took at most three fix rounds. Every one passes the numeric checks and rebuilds byte for byte. Looking at renders was still needed in every round: the scripts passed an upside-down tomb relief. The user judges the look.

![contact sheet](scripted-clutter/1_contact_sheet.jpg)
![comparison](scripted-clutter/2_comparison.jpg)
![trial scene](scripted-clutter/3_trial_scene.jpg)

Also: [detail views](scripted-clutter/4_detail_views.jpg), and [the sword and the Levy Blade in the player's hand](scripted-clutter/5_sword_in_hand.jpg).

## Results

| Asset | Fix rounds | Triangles / budget | Build | What the rounds fixed |
|---|---|---|---|---|
| Crate (seeds 11, 29) | 1 | 796 / 1,320 | under 0.1 s | Smeared strap rivets, variants too alike, a lid that floated on one seed |
| Brazier | 2 | 1,226 / 1,320 | under 0.1 s | Rings in the coals, thin legs, orange rust; then iron that read as wood |
| Sword | 3 | 764 / 1,100 | under 0.1 s | Rust-pink steel; a rippled edge instead of nicks; nicks evenly spaced on one edge |
| Crypt wall (seeds 8, 23) | 3 | 1,224 and 1,300 / 1,320 | under 0.1 s | Blurred rubble, over budget and past the tile edge; relief upside down, curly cracks; joints lined up |

- **The shared atlas** is 256 px, takes 0.5 s to paint, and its edits are counted in the rounds above. Blender builds everything in about 2 s, and a render sheet takes about 2.5 s because it loads the GLBs without an import.
- **Elapsed time** wasn't separable per asset: all four were written and fixed in shared passes. The first build came 7 minutes after the worktree was made, and the last asset change 3 minutes after that (file times).
- **Tokens** can't be read from inside the worker's session. The orchestrator can take them from the transcript; they too cover all four assets together.
- **Cost of the next asset:** the helper, atlas, checks and build script are about 960 lines, plus the photo tool,, written once. A generator is 52 to 128 lines.

## What the checks cover

`scripts/trials/scripted_clutter/check.py` needs only Python, so CI runs it on the committed GLBs: triangles, size, pivot, holes and non-manifold edges, loose vertices, zero-area triangles, inside-out parts, floating parts, UVs inside one atlas region, collapsed UVs, texel density, texture size, albedo only, palette distance, tip end, tile edges, and pictures that must be upright. `--rebuild` compares a fresh build byte for byte, and `--godot` runs the pipeline's `godot_validate.gd`. 19 tests, one defect per check.

- **They caught** a floating lid, a wall over budget, a rubble stone 7 cm past the tile edge and a wall base 3 mm off the floor, none of which I had seen in a render.
- **They missed** the upside-down relief. That check was added after a render showed it, so the next kind of mistake will also need eyes.
- **Changed after the first build:** the flat black region no longer counts toward texel density, and the flame placeholder is left out of the palette check. The first wall seed was 7; it is 8 because 7 and 23 both gave the breached wall and none showed the niche.

## What still looks wrong

- **The niche reads as Christian.** The figure's sword looks like a Latin cross at gameplay distance, and the last round's redraw didn't fix it. The world bible should say what belongs there.
- **Repeats show.** One wall seed used twice in view repeats its niche and crack. A room needs four or five seeds, and plain walls between niches.
- **Stone edges are heavily outlined.** Up close the dark rims look inked, more illustrated than Souls.
- **The crate variants are cousins, not strangers:** different lids, braces and broken boards on the same box.
- **The wood is blotchy** on the crate's posts, where one 16 px strip wraps all four sides.
- **The sword is plain.** It's a better arming sword than the Levy Blade is, but the blade's jagged outline has more character. The hand is open around either grip, which is the rig, not the prop.
- **The flame** is three faceted tongues and doesn't move. It's a placeholder.
- **Next to these, the KayKit floor and the player look out of place.** Using them means replacing the floor and the rest of the kit in view.

## Playing it

```
WHISKEYJACK_SAVE_SLOT=agent /Applications/Godot.app/Contents/MacOS/Godot --path <worktree> res://scenes/world/trials/scripted_clutter/ClutterTrial.tscn
```

Level 1's environment, key light and torch settings. North and west are scripted, south and east are KayKit, and the player holds the trial sword. Both blades lie on the crate by the west wall.

## Rebuilding

```
python3 scripts/trials/scripted_clutter/build.py
python3 scripts/trials/scripted_clutter/check.py --rebuild --godot
/Applications/Godot.app/Contents/MacOS/Godot --audio-driver Dummy --path . res://scripts/trials/scripted_clutter/shots.tscn -- --sheet contact --out <png>
```

All code and art here is our own; neither of the two reference repositories was opened, and nothing was copied.

## Recommendation

**Scale it up for hard surfaces: walls, floors, pillars, doorways, crates, barrels, furniture, metalwork, simple weapons.** Keep generation for faces, bodies, creatures, cloth and carved figures. Start with one full crypt set, because these pieces don't sit beside KayKit.

Proposed CLAUDE.md wording, replacing "Do not hand-code complex geometry vertex-by-vertex…" under AI Model Generation:

> **Hard-surface props and level pieces may be scripted instead of generated:** a committed, seeded Blender generator per family (walls, crates, metalwork, simple weapons) on the shared helper and atlas, never live MCP edits. Each must pass the numeric checks and rebuild byte for byte, and an agent looks at fixed-view renders before the user does; at most three fix rounds, then generate or source it. Faces, bodies, creatures, cloth and carved figures are still AI-generated, and geometry is never typed in vertex by vertex.
