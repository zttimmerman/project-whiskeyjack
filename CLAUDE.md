# CLAUDE.md — 3D Low-Poly Action RPG (Godot 4)

## Project Overview
This is a 3D open-world RPG built in Godot 4. **Gameplay** follows the Elder Scrolls, Fallout (gameplay, not setting) and The Witcher: exploration, quests with choices, character growth, hub-and-spoke areas built to open up later. **Combat** is Witcher-style third-person action: lock-on, dodge, light and heavy attacks, RPG stats underneath. **The look** draws on early PS1/PS2-era games (early Final Fantasy, Legend of Dragoon, early Zelda 3D): stylized low-poly with generous budgets in a dark epic fantasy after the Souls series and The Witcher: restrained earthy colour with saturated accents, readable silhouettes, and simple albedo-only textures over realism. **`docs/design-bible.md` governs how it plays** (camera, combat, encounters, levels, RPG systems, with measurable targets). `docs/art-bible.md` governs how it looks, and `docs/world/` governs what it's about. **Before writing any quest, dialogue, item text, name, place, creature or character, read the `lore` skill.** `docs/world/08-ages.md` is the author's truth, and `docs/world/canon.json` is the only list of names.

---

## Tech Stack & Conventions

- **Engine:** Godot 4.7 (`/Applications/Godot.app`; 4.6.1 kept as `/Applications/Godot-4.6.1.app` for old branches)
- **Language:** GDScript exclusively (no C#)
- **Renderer:** Mobile or Compatibility renderer preferred to maintain low-poly aesthetic; avoid expensive post-processing
- **Naming:** snake_case for variables and functions, PascalCase for class names and node names
- **Scenes:** One scene per major system or entity (Player, Enemy, NPC, UI, etc.)
- **Scripts:** Attach scripts directly to the relevant root node of each scene
- **Signals:** Prefer Godot signals over direct node references for loose coupling between systems
- **Autoloads (Singletons):** Use sparingly — only for truly global systems (GameManager, SaveManager, QuestManager, DialogueRunner, AudioManager)

---

## Visual Style Rules

**Target: the look is stylized low-poly with generous budgets: dark epic fantasy after the Souls series and The Witcher. Restrained, earthy colour with saturated accents saved for fire, gold, blood and magic; the read comes from value contrast and readable silhouettes; simple albedo-only textures, worn and lived-in, over realism.** PS1/PS2-era games are the reference for readability, not something to emulate authentically. Smooth limbs, recognizable faces and hands — not box people.

- **Budgets are hard ceilings, and `docs/art-bible.md` is their only source.** Triangle budgets, texture sizes and Tripo face limits are set there and copied per asset into `assets/briefs/<asset-id>.yaml`; never write the numbers anywhere else. **The budget unit is triangles** (after triangulation, summed across the `.glb`); vertex counts shift with UV-seam splitting and are recorded as metrics only. Meshes are brought within budget at generation (the brief's `face_limit`); the pipeline fails anything over budget rather than decimating it, and a rigged mesh is never decimated, with one exception: sourced outfit parts for the shared body may be reduced by script, checked by the stretch measurement and photos. No exceptions for "it already looks fine"
- **Textures are albedo (base color) only:** one texture per asset, at the size in the art bible, or vertex colors. No normal, roughness, metallic, occlusion, emissive, or specular maps. Materials are `StandardMaterial3D` with `albedo_texture` set and everything else at defaults, **except specular (`metallic_specular`) = 0**: Godot's default 0.5 gives stylized albedo-only assets a plastic sheen. The `addons/stylized_materials` glTF import extension sets it on every imported material (Godot 4.6 ignores glTF's own specular), so keep that plugin enabled and reimport GLBs imported before it
- **Lighting:** one `DirectionalLight3D` + ambient per area; local `OmniLight3D`s are allowed only for visible light sources (torches, candelabras). **One exception:** the player's `CameraRig/FillLight`, a dim warm fill on the camera side of the player. It's culled to render layer 2, which only the player's meshes are on (set in `Player.gd`), so it never lights walls or enemies. Without it his back renders near-black in dark interiors
- Depth fog and filmic tonemapping are allowed; no bloom, SSAO or screen-space reflections
- **Silhouettes matter:** characters should read clearly from the gameplay camera distance. Proportions are naturalistic and adult, slightly heroic (broad shoulders, long legs); the silhouette is carried by costume masses (helms, mantles, pauldrons, the skirt line), not by enlarged heads
- Camera: Third-person, behind the player, with optional lock-on targeting for combat
- UI: iron and leather panels, bone text and gold names in Alegreya; parchment only for things that are paper in the world (quest log, letters, maps, notes); bars in play stay thin and plain
- **Post-MVP — do not implement unless explicitly asked:** palette quantization, vertex-snapping or affine-texture-warp shaders, pixel fonts

---

## Project Structure

```
res://
├── autoloads/               # Global singletons (DialogueRunner is registered from scripts/dialogue/)
│   ├── GameManager.gd       # Game state, scene transitions
│   ├── SaveManager.gd       # Save/load via JSON
│   ├── QuestManager.gd      # Active quests, quest state
│   └── AudioManager.gd      # Audio buses, music, SFX helpers
├── addons/
│   ├── stylized_materials/  # glTF import extension: specular 0 on every imported material
│   ├── godot_ai/            # Godot MCP editor plugin, pinned v4.3.0 (see Godot MCP); never updated in place
│   ├── gdUnit4/             # test framework, pinned v6.2.1; never updated in place
│   ├── dialogue_manager/    # Dialogue Manager, pinned v4.1.0 + local patches; never updated in place
│   └── func_godot/          # .map brush builder, pinned 2025.12; disabled, used only by build_brush_maps.gd
├── scenes/
│   ├── player/              # Player.tscn / Player.gd
│   ├── enemies/             # BaseEnemy, ArcherEnemy, Projectile
│   ├── npcs/                # NPC.tscn / NPC.gd
│   ├── props/               # Held*.tscn wrappers aligning held props to a hand bone
│   ├── world/               # area/level scenes (Level1, Level2); crypt/ holds the scripted crypt set
│   └── ui/                  # HUD, InventoryUI, DialogueUI, QuestLogUI, PauseMenu
├── scripts/
│   ├── combat/              # HitboxComponent, HurtboxComponent, HeldProps
│   ├── inventory/           # Inventory.gd, Item.gd
│   ├── dialogue/            # DialogueRunner.gd (autoload)
│   ├── stats/               # CharacterStats.gd
│   ├── debug/               # EventLog.gd (autoload, off unless enabled)
│   ├── pipeline.py          # asset pipeline orchestrator (asset-pipeline skill)
│   ├── blender_cleanup.py   # pipeline clean stage (headless Blender)
│   ├── blender_views.py     # review renders
│   ├── godot_validate.gd    # pipeline validate stage (headless Godot)
│   ├── judge.py             # asset judge packets and verdict log
│   ├── judge_images.py      # judge image copies and color metrics (headless Blender)
│   ├── make_texture_overlay.py
│   ├── scripted_props/      # seeded generators for props and level pieces, their checks, and shots.tscn (photos)
│   ├── shared_body/         # assembles human characters from CC0 body and outfit parts
│   ├── gear/                # builds and measures the clothes the hero can take off
│   ├── tools/               # build_animation_library, bake_navmeshes, import_pack, quiet_godot.sh, playtest-branch.sh, backlog.py
│   └── review/              # motion_review, replays, level_luminance, player_photos, worn_photos, photo_page.py (the user's photo page)
├── data/
│   ├── gear/                # equipment slots, gear pieces and their known misses
│   ├── items/               # Item .tres resources
│   ├── dialogues/           # .dialogue files (Dialogue Manager)
│   ├── quests/              # JSON quest definitions
│   ├── rigs/                # BoneMaps and per-rig SocketMaps
│   └── animations/          # per-character AnimationLibraries and shared clips (built, don't hand-edit)
├── docs/                    # design-bible.md (gameplay targets), art-bible.md (budgets, palette, briefs, judge tolerances), decisions.md (handoff, decisions), backlog/ (work items), world/,
│                            # playtests/ (briefs and reports), godot-ai-integration.md (MCP research and permission table)
└── assets/
    ├── briefs/              # per-asset brief YAML (copied from the art bible)
    ├── manifests/           # per-asset pipeline manifests and judge logs (JSON committed, images local)
    ├── meshes/              # cleaned, shipped .glb files
    ├── atlases/             # shared atlases: one per kit pack, and the scripted set's
    ├── shared_body/         # the locked skeleton human characters are built on
    ├── overlays/            # texture overlays composited at clean time
    ├── animations/          # Quaternius packs (CC0)
    ├── textures/
    ├── audio/
    ├── fonts/
    └── sources.json         # provenance of every downloaded asset (CC0 only)
```
Outside `res://`: `.claude/skills/` (asset-pipeline, level-building, live-blender, tripo, godot-mcp, playtest-branch, lore, sound), `.claude/agents/` (asset-judge, package-worker), `.claude/hooks/` (the Godot MCP guard), `.mcp.json` (the Godot MCP server), `.github/workflows/ci.yml` and `ci/` (CI and its baselines), `.githooks/` (pre-commit and pre-push), `tests/` (gdUnit4 suites, replay scenarios, critical paths), and the gitignored `.tripo-out/` (raw Tripo downloads, spend records, scratch work), `.downloads/` (CC0 packs) and `.replay-out/` and `reports/` (replay and test output).

---

## Core Systems

### Player (scenes/player/Player.gd)
- Extends CharacterBody3D
- Third-person movement using camera-relative directions
- Actions: move, dodge/roll, light attack, heavy attack, interact, open inventory
- Lock-on system: cycle through nearby enemies, adjust camera to face target
- Integrates with: CharacterStats, Inventory, HitboxComponent

### Combat
- Real-time, no menus — all actions mapped to controller/keyboard inputs
- Hitbox/Hurtbox component pattern: HitboxComponent emits `hit(target, damage)`, HurtboxComponent receives it
- Blow sounds come from `scripts/combat/HitSounds.gd`, by the hitbox's `kind` (blade, fist) and the hurtbox's `made_of` (flesh, bone); they play alongside the particle burst. The hero's grunts and cries are `HeroVoice.gd`
- Attack combos tracked via a combo timer and attack index
- Enemy stagger/knockback on successful hits
- Player i-frames during dodge roll
- A light button held for 0.15 s becomes the charged heavy; a clip's `charge` marker is the pose he holds. A heavy lands on one enemy (`HitboxComponent.one_target`): the one he's locked on to if the blade touches him, else the nearest it touches
- Heavy attacks trigger camera shake; all hits trigger a particle burst at the hurtbox position
- Death: emit `died` signal, trigger death animation, notify GameManager

### CharacterStats (scripts/stats/CharacterStats.gd)
- Resource-based (extends Resource) so it can be saved and shared
- Fields: max_hp, current_hp, attack, defense, speed, level, experience, experience_to_next_level
- Method: `take_damage(amount)`, `heal(amount)`, `gain_experience(amount)`, `level_up()`
- Emit signals: `health_changed`, `died`, `leveled_up`
- Used by both Player and Enemies (enemies use simpler stat sets)

### Inventory & Equipment (scripts/inventory/)
- `Item` is a Resource with fields: id, name, description, icon, type (weapon/armor/consumable/key), stats_modifier (Dictionary)
- `Inventory` manages an Array of Items with a max capacity
- Equipment slots are listed once, in `data/gear/slots.json`. An armour `Item` also has `slot`, and `gear`: the piece the hero shows while it's worn
- Equipping an item applies its stats_modifier to CharacterStats
- Item data stored as `.tres` files in res://data/items/ — use Godot's native Resource format, not JSON, so items load directly via `load()` with no custom parser

### Dialogue System (scripts/dialogue/DialogueRunner.gd)
- Dialogue lives in `data/dialogues/<id>.dialogue` (Dialogue Manager v4.1.0 in `addons/dialogue_manager/`, pinned, with 4 local patches in `docs/trials/dialogue-manager-v4.1.0.patch`; never use its in-editor updater). Every file starts at `~ start`
- Conditions and mutations call `QuestManager.start_quest/advance_quest/complete_quest("id")` and `set_flag/get_flag("name")`; world flags live in QuestManager and are saved with it
- DialogueRunner autoload wraps the addon with the original API: `start(id)`, `advance(choice)`, `is_active()`, `accepts_interact()`; emits `dialogue_started`, `line_ready(speaker, text, choices)`, `dialogue_ended`
- CI compiles every file (`ci/check_dialogue.gd`) and lints its text limits (`ci/data_lint.py`)
- DialogueUI listens to DialogueRunner signals and renders text box + choices. It polls its actions (interact, up, down), so replays can drive it; choices ignore a pick for their first 0.3 s, so ending a line never answers it
- **Interact** takes the nearest thing within 2.2 m that the camera or the body roughly faces (`scripts/interaction/InteractFinder.gd`), with no wall between. Anything with `interact()` counts; give it `interact_prompt()` for the on-screen text and `can_interact()` when it can have nothing to do
- **UI scenes take their look from the shared theme:** `theme = UiTheme.current()` on the root, then its named styles (`scripts/ui/UiTheme.gd`), never colours in code. Key names on screen come from `scripts/ui/KeyNames.gd`
- NPCs trigger dialogue via their interact() method calling DialogueRunner.start(dialogue_id)
- Dialogue can set quest flags via QuestManager

### Quest System (autoloads/QuestManager.gd)
- Quests defined in JSON: id, title, description, stages (array of {id, description, completion_condition})
- QuestManager tracks active quests and their current stage as a Dictionary
- Methods: `start_quest(id)`, `advance_quest(id)`, `complete_quest(id)`, `is_quest_active(id)`, `get_quest_stage(id)`
- Emits signals: `quest_started`, `quest_updated`, `quest_completed`
- QuestLog UI subscribes to these signals

### Save System (autoloads/SaveManager.gd)
- Saves to user://save.json
- Serializes: player position, CharacterStats, Inventory contents, equipment, QuestManager state, any world flags (doors opened, enemies killed, etc.)
- Methods: `save_game()`, `load_game()`, `save_exists()`
- Called by GameManager on scene transitions and from pause menu

### Audio System (autoloads/AudioManager.gd)
- Three buses created at startup, **Music**, **SFX** and **UI**, all routed to Master
- `play_music(stream)` (looping OGG on Music, started in each world scene's `_ready()`), `stop_music()`, `play_ui(stream)` (one-shot on UI), `play_sfx_at(stream, world_position)` (a temporary, self-freeing `AudioStreamPlayer3D` on SFX)
- **`assets/audio/` and `data/audio/` are written only by `scripts/audio/build_sounds.py`.** Read the `sound` skill before adding or changing a sound: CC0 only, with its source recorded, and loudness set by kind (`ci/check_sounds.py`), never in a scene
- Footsteps are timer-based in Player (0.4 s, on the floor, lateral speed > 0.5); a swing's sound starts 0.06 s before its clip's `contact` mark, where the hitbox opens (`_tick_blow()`)

---

## Enemy Design Pattern
- All enemies extend a `BaseEnemy` scene/script (CharacterBody3D)
- BaseEnemy handles: health, taking damage, death, basic NavigationAgent3D pathfinding toward player
- Each enemy type is its own scene that extends BaseEnemy and overrides `_get_next_action()` for unique behavior
- States: IDLE, PATROL, CHASE, ATTACK, STAGGER, DEAD — use a simple enum + match statement, not a full state machine plugin
- **Animation:** BaseEnemy looks for `$SkeletonModel/AnimationPlayer` in `_ready()` and plays state-driven animations (idle, run, attack, stagger, death). Locomotion anim (idle vs run) updates each frame during CHASE based on horizontal speed. On death, velocity and navigation stop that frame, and the enemy is freed after the death clip (2.4 s), fading out over the last 0.3 s through material alpha. Subclasses that override `_change_state()` must call `_play_anim()` themselves for the overridden state (see ArcherEnemy)
- **Model node convention:** Enemy scenes use a `SkeletonModel` node (instanced GLB) with `Transform3D(-1, 0, 0, 0, 1, 0, 0, 0, -1, 0, -0.9, 0)` — same 180° Y rotation + grounding offset as the player

---

## Input Map (expected actions defined in Project Settings)
```
move_forward, move_backward, move_left, move_right
camera_left, camera_right, camera_up, camera_down
attack_light, attack_heavy
off_hand
dodge
interact
lock_on
open_inventory
open_quest_log
pause
```

---

## Data Format Examples

### Item resource (res://data/items/sword_iron.tres)
```
[gd_resource type="Resource" script_class="Item" format=3 uid="uid://..."]

[ext_resource type="Script" uid="uid://bwm1ug8dkvml6" path="res://scripts/inventory/Item.gd" id="1_item"]

[resource]
script = ExtResource("1_item")
id = "sword_iron"
name = "Iron Sword"
description = "A dependable iron blade."
type = 0
stats_modifier = {"attack": 5}
```
`type` is the Item.Type enum index: WEAPON=0, ARMOR=1, CONSUMABLE=2, KEY=3.
For consumables, use `stats_modifier = {"heal": 30}` — the `use()` method reads this key.

### Dialogue (res://data/dialogues/village_elder.dialogue)
See the file itself: one `~ start` cue branching on quest state and world flags, speaker lines (`Idrenna: ...`), choices (`- text`), mutations (`$> QuestManager.start_quest("clear_eastern_road")`) and jumps (`=> cue`, `=> END`). Each line keeps the world bible's limit of 2 sentences.
---

## Scene Files (.tscn)
- Claude builds scenes itself — do not ask the user to set up scenes manually in the editor. **Prefer the Godot MCP** (node, scene and signal tools) for hand-authored scenes when the agent's editor is running: Godot writes valid UIDs, types and properties. Otherwise write the `.tscn` directly. **Levels follow the level-building skill.** **Never hand-edit generated scenes** (`scenes/props/Held*.tscn`); rerun their generator
- Always create the `.tscn` alongside its `.gd` when building a new scene
- UIDs (`uid://...`) in `.tscn` files may be regenerated by Godot on first open — this is harmless
- When instancing one scene inside another, reference it via `[ext_resource type="PackedScene"]` and an `instance=ExtResource(...)` node entry
- Always verify node types match the script's `extends` (e.g. root must be `CharacterBody3D`, not `CharacterBody2D`)
- Node names in `.tscn` must exactly match `$NodeName` references in the attached script
- UI panels that must remain active while the game is paused (`get_tree().paused = true`) need `process_mode = 3` (`PROCESS_MODE_ALWAYS`) on their root node; child nodes inherit this automatically via `PROCESS_MODE_INHERIT`

---

## Git Workflow

### Branches and pull requests
- **Never commit directly to `main`.** Start each feature or session on a short-lived branch off an up-to-date `main`, with a prefix and a name for the work: `feature/` (gameplay and systems code), `fix/` (bug fixes), `asset/` (a pipeline run for one asset, e.g. `asset/sett-boar`), `docs/` (docs and CLAUDE.md), `chore/` (tooling, config, cleanup).
- **Merge through a pull request** (`gh pr create`, then `gh pr merge --merge`). Use a merge commit so the atomic commit history survives; don't squash. **Claude merges its own PRs once they're validated** (tests, checks and the PR's own acceptance criteria pass), unless the user asks to review first. Open questions or design decisions in a PR go to the user before merging.
- **Remove a finished worktree only with `python3 scripts/tools/retire_worktree.py <worktree>`.** It refuses on uncommitted or unpushed work, and moves the photos and downloads git ignores to `.replay-out/retired/` first. A hook (`.claude/hooks/worktree_guard.py`) blocks `git worktree remove` and `gh pr merge --delete-branch`, which delete them silently: that lost a set of trial photos on 2026-12-30.
- **Merge often.** GLBs, textures and hand-edited `.tscn` files don't merge well, so two long-lived branches touching the same asset or scene means one side gets redone by hand.
- **Delete branches once merged.** GitHub deletes head branches automatically; locally, `git fetch --prune` and the `clean_gone` command. Mark milestones with tags (`poc-slice`, `mvp`), not kept branches.
- **Name the branch right before opening its PR.** Renaming a PR's head branch on GitHub closes the PR (PR #2 was lost that way and replaced by #3).
- **Parallel agents** each get their own worktree and branch; clean both up when done.
- **Worktree commands never depend on a `cd`.** Use `git -C <absolute path>` and absolute paths, and fail closed if the directory is missing (`test -d <dir> || exit 1`). A failed `cd` in a chained command once ran the rest in the human's checkout and switched its branch.
- **Refresh the session handoff** in `docs/decisions.md` and the item's status before opening a PR, and again at merge.

### Backlog
- **Work is tracked in `docs/backlog/`,** one file per item, through `scripts/tools/backlog.py` (`next`, `status`, `show`, `lint`; CI lints it). Schema and workflow: `docs/backlog/README.md`.
- **Open questions are `needs-user` items,** never only chat. Found work becomes a `proposed` item.
- **Rethink the method, not only the piece:** pilot one before a batch, and stop for a spike when a sign in `docs/backlog/README.md` → "When to stop and rethink the method" appears. Check them after every merge.
- **Every PR body names its item** (`Backlog: <id>`); package subagents run as `package-worker` (`.claude/agents/package-worker.md`).

### Commits
- **Commit atomically:** one logical change per commit (a new system, a bug fix, a scene setup); don't bundle unrelated changes.
- **Ask before committing** unless the user has asked for commits in this session (for example "commit at logical checkpoints").
- **Commit message format:** an imperative subject line saying what changed, then body bullets for the why and notable details.
- **Always commit `.tscn` files with their `.gd` files:** a script and its scene are one logical unit.
- **Commit `.uid` files:** Godot 4 generates them alongside scripts, and they should be tracked.

### What stays out of git
- **Never commit** `.godot/` (editor and shader cache), `.DS_Store`, `.tripo-out/` (raw downloads and scratch), `.downloads/` (CC0 packs; `assets/sources.json` records their SHA-256), or `.replay-out/` and `reports/` (replay captures and test reports). All are gitignored.
- **Commit finished assets, not their working artifacts,** and each finished model once: git keeps every version forever. `ci/repo_weight.py` (in the hooks) refuses a model without a brief, a file over 5 MB, and a push carrying over 1 MB of discarded models or pictures. `assets/meshes/`, `assets/overlays/`, briefs and manifest JSON are committed. Pipeline evidence images under `assets/manifests/` (review renders, judge packet copies, replays, animation sheets) stay local and gitignored; the committed JSON records each image's SHA-256.
- **Secrets never go in the repo or the remote URL.** GitHub access goes through `gh` (`gh auth login`, `gh auth setup-git`), and `origin` is the bare `https://github.com/...` URL. Check new commits for tokens before a first push.
- **Never rewrite pushed history.** To drop files, make a removal commit (`git rm --cached` plus a `.gitignore` rule), not a rewrite.

---

## Godot MCP (godot-ai)

The `addons/godot_ai` editor plugin (pinned v4.3.0) lets Claude drive a running Godot editor and game through `.mcp.json`. **Read the `godot-mcp` skill before any `mcp__godot-ai__*` call, playtest or plugin update.**

**Which route for which work (every skill states its own Execution):**
- **Scripted and headless, never the MCP:** anything that must reproduce exactly: the asset pipeline, the judge, the motion review, the animation library build, validation and imports. These run without an open editor.
- **The Godot MCP:** live work in the editor or game: playtests (input, screenshots, the live scene tree, logs), diagnosing a running editor or game, and hand-authored scene, UI-layout and signal edits.

**Generated files are changed only by their generators,** whatever the tool. CI fails stale ones where it can rebuild them.

| Files | Their only writer |
|---|---|
| `data/animations/` | `scripts/tools/build_animation_library.gd` |
| `data/rigs/*_bone_map.tres` | `scripts/tools/make_bone_maps.gd`; the rest of `data/rigs/` is off limits to the MCP |
| `assets/meshes/` | `scripts/pipeline.py` |
| `scenes/props/Held*.tscn` | `scripts/tools/make_held_props.gd` |
| `scenes/world/**/*_navmesh.tres` | `scripts/tools/bake_navmeshes.gd`: rerun it after changing level geometry, and commit the result |
| `scenes/world/trials/*_brushes.tscn` | `scripts/tools/build_brush_maps.gd`, from `.map` files |
| `assets/audio/`, `data/audio/` | `scripts/audio/build_sounds.py` |
| `assets/textures/ui/` | `scripts/tools/make_ui_textures.py` |
| `assets/textures/items/` (item pictures) | `scripts/tools/make_item_icons.gd` |
| `assets/textures/surfaces/` | `scripts/tools/make_textures.py`, from the `.ptex` graphs and ramps in `assets/textures/src/`, with Material Maker 1.5p1 in the gitignored `.tools/` (Mac only) |

**Always:** the agent works in its own worktree with its own editor, passes its own `session_id` on every call, and never uses `session_activate` or the plugin dock's Configure or Update. A guard denial is a project rule: don't retry it or work around it, and change the guard only with the user's OK.

**The human playtesting the agent's work:** use the `playtest-branch` skill. It opens a disposable review copy, and the human's checkout is never touched.

---

## 3D Asset Workflow

**Start at the `asset-pipeline` skill's route table** for any mesh, character, clothing or animation, and at the **`level-building` skill** for any level or room. The skills hold the steps; the rules below hold everywhere. All shipped meshes are `.glb` files in `assets/meshes/`.

| Making | Route |
|---|---|
| Props, level pieces, anything repeated or sized to the grid | A committed, seeded Blender script, run headless (`scripts/scripted_props/`) |
| A one-off sculpted hero piece (ornate helmet, statue, garment shape) | Shaped live in the user's open Blender first (`live-blender` skill), otherwise by script. Either way it ships as a committed script that rebuilds it byte for byte |
| Clothes the hero can take off | A piece on the shared skeleton, `source: gear` (`scripts/gear/`), fitted to the body and the shared lines, never to another piece |
| Human characters | One shared body and locked skeleton with artist-made outfits (`scripts/shared_body/`); scripts make only rigid pieces for them, each bound 100% to one bone |
| Creatures, and what the rows above can't do | A sourced CC0 mesh, then Tripo as the paid fallback (`tripo` skill) |

- **Three fix rounds at most** on a route; then the next one, or stop and report. An agent looks at photos of its own work in the game's lighting before the user does.
- **Never hand-code a body, face or creature, or type geometry in vertex by vertex,** and don't repair generated meshes by script (baked-in weapons, hands, faces): regenerate with a better prompt, or fix them by hand in Blender's GUI.
- **Everything goes through `scripts/pipeline.py`** and gets a committed manifest: brief, clean, validate. Clean drops every map but the albedo and fails anything over budget; it never decimates.
- **Judge every stage that prints a `judge:` command** (scripted assets don't): run it, with the `asset-judge` subagent. `escalate` goes to the user. The judge misses faint facial features, so check faces on new characters yourself.
- **The user checks looks on a photo page** (`scripts/review/photo_page.py`), only when the asset-pipeline skill → The human check calls for one.
- **Sourced assets are CC0 only,** with provenance in `assets/sources.json`. Raw packs stay in the gitignored `.downloads/`.
- **Blender MCP:** it's the user's open program. Read the `live-blender` skill before any call, tell the user first, and never use its generators, libraries or cloud render (`generate_*`, `rig_model`, `render_cloud`, `search_assets`, `import_asset`): they bypass the manifest, the licence check and the spend cap.

### API Spend Safeguards

**Hard rules, without exception** (the procedure is in the `tripo` skill):
- **500 credits max per session** (1 credit = $0.01). Refuse to generate past it unless the user raises the limit for that session; **stop and warn** at 400.
- **State the estimated cost and get the user's explicit yes in chat** before every paid `tripo` command. The CLI auto-confirms when run non-interactively, so nothing else will ask reliably. `.claude/settings.json` also prompts on paid `tripo` subcommands.
- **Every paid call goes through the `tripo` skill.** `pipeline.py` only prints `tripo` commands, and only when the brief has a true `tripo_reason`.
- **Track actual spend** (the balance difference) and show `used / 500` with each request. Failed and unusable generations count.

### Rigging & Animation

- **Animation comes from the shared Quaternius library,** retargeted onto each character, never authored per model. Use the asset-pipeline skill → Animation library for any clip work, its fix ladder for a bad clip, and the motion review to judge it.
- **No armatures, painted weights or keyframes by hand or through an MCP.** The only exceptions are deterministic steps or committed scripts: rigid rebinding, skirt reweighting, scripted keyframe clips, and weight transfer onto clothing shells. When each applies is in the asset-pipeline skill → Rigging rules.
- **Human-shaped characters use a humanoid skeleton that maps onto `SkeletonProfileHumanoid`.** If a model has none, stop and ask the user how it should be rigged. Creatures keep their own rig, with a limb map (asset-pipeline skill).
- **Never write bone names in scripts, scenes or call sites:** they live in the rig's `SocketMap` (`data/rigs/<rig>_sockets.tres`), and props attach through `held_props`.
- **Clip names the game code plays:** player `idle`, `idle_guard`, `walk`, `run`, `dodge_roll`, `attack_cut_1` to `_3`, `attack_cleave` (the heavy), `attack_jab`, `attack_cross`, `attack_hook`, `guard_shield`, `guard_blade`, `guard_fists`, `death`; enemies `idle`, `run`, `attack`, `stagger`, `death`.

### Blender → Godot Integration Gotchas

Models face −Y in Blender, which is backward in Godot, and the 1.8 m capsule centres on the node's origin. So a character's model node is `Transform3D(-1, 0, 0, 0, 1, 0, 0, 0, -1, 0, -0.9, 0)`. Never turn the armature instead.

---

## Testing (test-first for new gameplay)

- **Rules with a right answer are test-first.** Damage, i-frame and recovery windows, attack tokens, telegraph durations, level bands, save rules. Write the failing gdUnit4 test first, named after its design-bible target ID where there is one (for example `test_enemy_melee_telegraph`), then implement until it passes.
- **Behaviour measured in play is scenario-first.** Camera framing, encounter pacing, level metrics. Write the replay scenario (`tests/scenarios/`) and its target check first, confirm it fails at today's value, then iterate. Feel is still judged by playtests and the user.
- **Existing code gets characterization tests before a refactor,** written after the fact, so behaviour is pinned before it changes.
- **Commit the test before the implementation,** so the order shows in review. Throwaway spikes on scratch branches are fine, but the real branch starts with the failing test.
- **CI requires tests to pass;** it doesn't police the order. CI (`.github/workflows/ci.yml`) must be green before merging.
- **Running them:** `tests/run.sh` runs every gdUnit4 suite (`tests/unit/test_*.gd`; scene-reloading tests run as their own process from `tests/integration/`), at a fixed 60 frames, one drawn frame per physics frame. A test that needs the real clock also runs in its own Godot there; to look for timing faults, run a suite without `--fixed-fps` and with `--frame-delay 20` or `40`. A pending design target is a test with `do_skip := true, skip_reason := "pending: …"`; the implementing PR deletes the skip. Replay scenarios are `tests/scenarios/*.json`, run with `scripts/review/run_scenario.sh <scenario>` (two headless runs, compared, then metrics); each check carries a target, `pending` and a `baseline`, and the implementing PR updates the baseline and drops `pending`. `scripts/review/capture_evidence.sh <scenario>` renders an MP4, event frames and a contact sheet for review.
- **Every Godot and Blender call runs under a time limit** (`scripts/tools/godot_timeout.sh` / `.py`). On macOS a fatal Godot error waits at a modal alert forever, so exit 124 means it hung: raise the named `GODOT_TIMEOUT_*` / `BLENDER_TIMEOUT` variable, never remove the limit.
- **Agent runs stay quiet:** use `--headless` whenever pixels aren't needed. A run that needs a window goes through `scripts/tools/quiet_godot.sh <godot> [args]`, which mutes it, parks the window past the screen's corner (autoload `QuietWindow`, off otherwise) and hands keyboard focus back; batch captures into few launches. Builds opened for the user to play keep normal sound and focus.
- **Warnings only go down:** a new warning is fixed, never added to `ci/warnings-baseline.txt`; a fixed one's line is deleted.
- **Git hooks** (`git config core.hooksPath .githooks`, with `pipx install gdtoolkit==4.5.0`): pre-commit runs gdformat and gdlint (config in `gdlintrc`, 120 columns) and the data lint; pre-push runs the warnings check and the tests. Format with `gdformat --line-length=120`.

---

## What Claude Should Always Do
- Write complete, runnable GDScript — no pseudocode or placeholder stubs unless explicitly asked
- Use Godot 4 syntax (not Godot 3) — e.g., `CharacterBody3D` not `KinematicBody`, `velocity` not `move_and_slide(velocity)`
- Prefer signals and composition over inheritance chains deeper than 2 levels
- Omit `class_name` if it causes a "hides a global script class" error — it is not required for scene scripts and can conflict with Godot's global class registry
- When modifying an existing system, preserve all existing signals and public method signatures
- Add brief comments on non-obvious logic; skip comments on self-explanatory lines
- If a task touches multiple files, list all files to be changed before writing any code