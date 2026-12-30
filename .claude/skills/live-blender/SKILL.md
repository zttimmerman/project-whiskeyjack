---
name: live-blender
description: Shape a one-off hero piece (ornate helmet, statue, altar, garment shape) in the user's open Blender through the Blender MCP, then commit it as a script that rebuilds it. Use when the asset-pipeline route table says "live first", when a script is stuck on a shape, or before any mcp__blender__ call. Also covers setup and what must never be touched.
---

# Live Blender

**Execution:** the Blender MCP (`mcp__blender__*`), in **the user's own open Blender**. It's their program and their file. The result is always a committed script; nothing made live ships by itself.

**When:** the asset-pipeline skill's route table decides. In short:
- **Live first:** a one-off sculpted hero piece.
- **Never live:** families, variants, anything repeated or sized to the grid, whole characters, rigs, skin weights and animation.
- **Not possible live** (Blender is closed, the tools are missing, or the user hasn't been told): write the script directly. Don't wait, and don't open Blender yourself.

**The evidence is thin** (`docs/backlog/spike-helmet-two-ways.md`): one helmet each way, and the user picked the live one "really narrow, but slightly", calling it style preference. Live took 18 minutes and about 12 rounds, the script 11.5 minutes and 7, so about 1.5 minutes per look either way. The user wants live work used more (2026-12-29). Record minutes and rounds each time, so the rule can be checked. The miller's apron (2026-12-30): 3 minutes and 6 looks live, then about 45 minutes to make the script match it, clear the legs in the walk and photograph it. So the live part is the cheap one: use it to settle the shape. The herb seller's cloak, pouch and herbs (2026-12-30): 2.5 minutes and 6 looks live, then about an hour for the script. The live shape was right on her and in one pose; what took the time was the arms in the idle and the walk, and places at the belt that no hand or thigh reaches on any body. So bring the idle's and the walk's extremes into the live scene when arms hang near the cloth. Its back was then shaped again, because the script had turned the live shape into a shell: under a minute and 4 looks, with a slim man beside her, both in the idle. **Shape on two bodies at once, and compare the script's back view with the live one before any photos.**

## Procedure

1. **Tell the user** what you'll make, that it happens in their open Blender, and roughly how long. A subagent can't reach the user, so whoever starts it does this and says so in its brief.
2. **One live agent at a time.** There's one Blender, so parallel agents would work in each other's scene.
3. **Look before touching:** `get_addon_status`, then `get_scene_info`. Note the open file, the scene's name and its objects. If `get_addon_status` offers an update, tell the user and don't run it.
4. **Work in your own scene:** create one with a clear name, such as `whiskeyjack_<asset-id>`, and make it the window's scene, because `look` and `get_scene_info` read the current one. Never change, hide, rename or delete anything in the user's scenes.
5. **Set the scale first:** import a copy of what it has to fit (the character's mesh, a wall bay) into your scene. Work in metres, facing −Y. A worn piece has its origin at its bone.
6. **Small steps, `look` after each:** one shape change per `execute_blender_code` call, then `look` from several angles (front, back, side, top), plus one from about the game camera's distance. Check for gaps, and keep the triangle count inside the budget. Fix the big silhouette before details. Colour and texture rules are the art bible's: one albedo, no other maps.
7. **Keep the code as you go,** in a script file in your worktree. Rebuild from it regularly, rather than reconstructing the steps at the end.
8. **Finish with the script** (below). Then switch the window back to the user's scene, leave your scene unless they want it gone, and **tell the user you're done**, with its name.

**Stop at three rounds of the same fault,** as on every route. Looks that move the shape forward don't count: the trial helmet took about 12.

## Never

- **No undo** (`bpy.ops.ed.undo()`): it can crash or disconnect Blender. Rebuild from your script instead.
- **No saving:** don't save the user's `.blend`, or write over any existing file.
- **No preference, add-on or scene-setting changes** outside your own scene, and no `read_factory_settings` or opening another file, which would throw away their work.
- **No generators or libraries:** `generate_3d`, `generate_image`, `generate_video`, `generate_gaussian_world`, `rig_model`, `render_cloud`, `search_assets`, `import_asset`. Several cost money, and all of them skip our provenance and spend records. Sourced meshes go through `import_pack.py`; paid generation goes through the tripo skill.
- **No armatures, skin weights or keyframes,** and no edits to an already skinned mesh (asset-pipeline skill → Rigging rules).
- **No repairing generated meshes** (baked-in weapons, hands, faces). Regenerate them, or let the user fix them by hand.

## The deliverable: a script that rebuilds it

1. **It starts from nothing,** in headless Blender (`-b --factory-startup`), with fixed seeds, no downloads and no reference to the live file. Example: `git show spike/helmet-b:scripts/tools/trials/helmet_b/build_helmet.py`.
2. **Run it twice** under `scripts/tools/godot_timeout.sh BLENDER_TIMEOUT 300 <label>` and compare the GLBs' SHA-256: they must be identical.
3. **Compare it with the live shape:** same triangle count, bounding box and vertex positions (allow rounding), and the same view of both side by side. If they differ, the script is wrong or a live step is missing from it.
4. **Carry on with its route** in the asset-pipeline skill: a prop becomes a generator with a `source: scripted` brief. A worn piece can't ship until its brief type and budget exist (the same skill → Pick the route first, "Anything worn and rigid").
5. **Photograph it in the game,** then the human check. Blender's view isn't the game's light.

## Setup

- **Server:** the PyPI package is now `mcp-for-blender`: `claude mcp add blender -- uvx mcp-for-blender`. The old name, `uvx blender-mcp`, is a shim that installs the new one, and it's what this Mac is registered with (checked 2026-12-29). It isn't in `.mcp.json`, because it's per user.
- **Add-on:** "MCP for Blender" 2.11, in Blender 5.0. The panel is in the 3D view's sidebar (N) → MCP for Blender → "Connect to MCP server".
- **Blender stops answering?** The Mac has probably gone to sleep, which drops the connection (2026-12-30). Before a live session the orchestrator runs `caffeinate -i -t 7200` in the background and tells the user; it ends by itself. A closed lid still sleeps. If it drops anyway, retry for a few minutes, then ask the user to wake the Mac.
- **Tools missing?** Ask the user to open Blender and connect in that panel. If the MCP was only just installed, the Claude Code session has to restart.

## Blender facts that cost us time

- Blender's −Y forward becomes +Z in Godot, so the model's node is turned 180° (asset-pipeline skill → Blender to Godot).
- Check world as well as local coordinates before measuring; they match only when `matrix_world` is the identity.
- Never turn an armature to fix facing: it breaks the skinning. Turn the node in Godot.
- `bmesh.ops.delete(context='FACES')` can leave loose vertices; remove them in a second pass.
- A mesh with vertex colours needs a colour on every corner of every new face, or the face renders black.
- For something that covers something else (hair on a skull, armour on a body), read the real vertices underneath; they often reach higher than expected.
- Hair and accessories are usually separate pieces from the body, so they can be removed and rebuilt on their own.
- Look materials' nodes up by type, never by name (names are translated).
- `export_scene.gltf` in Blender 5 has no `export_colors`; vertex colours export anyway. Use `export_format='GLB', export_yup=True`.
