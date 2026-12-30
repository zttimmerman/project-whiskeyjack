---
name: godot-mcp
description: Drive a live Godot editor or game through the godot-ai MCP - launch the agent's own editor, pass its session, run a headless Claude playtest with input and screenshots, and trial an update of the plugin. Use before any mcp__godot-ai__ call, to run or write a playtest brief, or when the update check reports a new godot-ai release.
---

# Godot MCP (godot-ai)

**Execution:** live, through `mcp__godot-ai__*`. For playtests, diagnosing a running editor or game, and hand-authored scene edits only; anything that must reproduce exactly is scripted and headless (CLAUDE.md → Godot MCP). Research, tool list and per-op permission table: `docs/godot-ai-integration.md`.

**Version:** pinned 4.3.0, signature-verified, in `addons/godot_ai/plugin.cfg` and `.mcp.json`. Telemetry is off, and 18 tool domains are excluded at the server.

## The agent's editor

- **The guard only admits one worktree:** `/Users/zach/Documents/repos/project-whiskeyjack-agent` (`WORKTREE` in `.claude/hooks/godot_ai_guard.py`). Create it from the branch you want to test; calls from any other worktree's editor are denied.
- **Launch it from there:** `GODOT_AI_DISABLE_TELEMETRY=true GODOT_AI_TELEMETRY_ENDPOINT=invalid WHISKEYJACK_SAVE_SLOT=agent /Applications/Godot.app/Contents/MacOS/Godot --path . -e &`. The save slot keeps its playtests off the human's `save.json`, which every checkout shares (`user://` is keyed by the project name).
- **One server, one session per editor.** Every editor connects to the same local server as `<worktree-dir>@<hex>`. Find yours with `session_manage(op="list")` and pass it as `session_id` on every call. Never use `session_activate`: it moves the server-global default and can point calls at the human's editor.
- **Never press the plugin dock's Configure or Update,** which rewrite client configs or the addon. Editor settings for 4.7 are shared by every 4.7 editor on the machine; they keep telemetry off, the domain exclusions, and `save_before_running = false`.
- **Close it and remove the worktree** when you're done.

## The guard

`.claude/settings.json` and `.claude/hooks/godot_ai_guard.py` (fail-closed, with tests) enforce the agent's session on every call, a per-op allow/ask/deny table, `project_run(autosave=false)`, and no writes to generated paths. A denial is a project rule: don't retry it or work around it. Change the guard only with the user's OK. It applies only to Claude sessions started in a checkout that contains it.

## Headless playtests

Run them as a headless Claude session in the agent's worktree, so the guard applies:

```
GODOT_AI_GUARD_PROFILE=playtest claude -p "$(cat <brief>)" --mcp-config .mcp.json --strict-mcp-config \
  --allowedTools mcp__godot-ai Read --disallowedTools Bash Edit Write NotebookEdit WebFetch WebSearch --output-format json
```

- **The profile** allows running, stopping, stepping and input; edits stay blocked.
- **Briefs and reports** go in `docs/playtests/`. The report must describe its screenshots, because they reach the playtester only (there's no save to disk).
- **No lockstep.** `input_sequence` blocks until the sequence ends, and input sent to a suspended game is silently dropped. So time inputs inside one `input_sequence` and read the outcome afterwards; don't try to observe mid-sequence. Its steps need `at_frame`; `frame` is silently read as 0. Real-time play through tool calls lets 8–20 s of game time pass per call. **All of this was observed in 4.2.3.** 4.3.0's server tools are unchanged, but the live playtests haven't been repeated on it (`godot-ai-4-3-playtests`).
- **Check outcomes in the event log:** launch the agent's editor with `WHISKEYJACK_EVENT_LOG=<path>` and the game writes frame-stamped JSONL. For exact numbers use a replay scenario instead (CLAUDE.md → Testing). An input pressed during physics frame N reads as just-pressed on N+1.
- **Input:** every gameplay input is an Input Map action polled in the physics step (`move_*`, `attack_light`, `attack_heavy`, `dodge`, `lock_on`, `interact`), so frame-timed `input_sequence` drives movement and combat alike. A conversation is driven the same way: `interact` continues or picks the marked choice, `move_forward` and `move_backward` mark one (choices ignore a pick for their first 0.3 s). Only UI keys (inventory, pause, mouse look, number keys) are read in `_input`.

## Updates

The pin (`addons/godot_ai/plugin.cfg` and `godot-ai==X` in `.mcp.json`) only changes deliberately.

- **The check:** a SessionStart hook runs `scripts/tools/godot_ai_update.py check --hook`. It queries GitHub at most weekly and is silent unless a newer stable release exists or the two pins disagree. Tell the user when it reports one. `godot_ai_update.py check --force` gives the full list and changelog link.
- **Never update in place:** no dock Update button, and no editing the pin by hand on `main`.
- **An update is a trial on `chore/godot-ai-<version>`,** held to the same bar as the Godot 4.7.2 upgrade:
  1. Verify the new signed release with its own verifier. The signing key's SPKI fingerprint must match the one in `docs/godot-ai-integration.md`, and a changed key stops the update.
  2. Swap `addons/godot_ai/` and the `.mcp.json` pin, keeping the editor settings' domain exclusions in step.
  3. Diff the server's tool surface against the guard's tables. The hook denies anything unknown, so new tools can't slip in, but new ops and changed defaults get reviewed on purpose.
  4. Re-run the guard tests, validate, the motion metrics, the movement test and the saved playtest scenarios; they must match the pinned version.
  5. Update the version in this skill and the guard's docstring, and say which observed behaviours were re-tested.
  6. Open a PR with the changelog, the surface diff and the results.
- **Wanted features** (pausing mid-sequence, screenshots saved to disk) are reasons to look at a release sooner; **security fixes** are reasons to update promptly.
