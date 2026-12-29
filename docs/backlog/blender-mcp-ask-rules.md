---
id: blender-mcp-ask-rules
title: "Should paid Blender MCP tools ask before every call?"
status: done
kind: decision
targets: []
after: []
phase: C
branch: null
pr: null
updated: 2026-12-29
---
## Goal

`.claude/settings.json` used to force a permission prompt on the Blender MCP's paid generators. The MCP has since renamed its tools, so those four rules (`generate_hyper3d_model_via_text`, `generate_hyper3d_model_via_images`, `generate_tripo_model`, `generate_hunyuan3d_model`) match nothing. Only the skills' text now stops an agent from calling the new ones. May we fix the rules? Found in `skills-gap-pass`.

## Options

- **Deny** `generate_3d`, `generate_image`, `generate_video`, `generate_gaussian_world`, `rig_model` and `render_cloud`. The project never uses them.
- **Ask** before each of them, as the old rules did.
- **Leave it** to the skills' text.

## Recommendation

Deny them, plus `import_asset`, which brings in meshes without a licence record. Live sculpting needs none of them, and a rule can be lifted the day one is wanted.

## Outcome

The user approved blocking them on 2026-12-29. `.claude/settings.json` now denies `generate_3d`, `generate_image`, `generate_video`, `generate_gaussian_world`, `rig_model`, `render_cloud` and `import_asset`, and the four rules for renamed tools are gone. Live shaping (`execute_blender_code`, `look`) is unaffected. If the add-on renames its tools again, these rules need updating.
