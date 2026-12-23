# Trial: one shared base body (started 2026-12-23)

**Why:** each character is generated whole today, with its own proportions, rig and defects. Recorded Tripo spend is small; the cost is repair loops and human checks.

## Research summary

- **No confirmed 3D game with unattended agent-made characters was found.** Better-supported habits: one skeleton, several candidates filtered by numbers, one scripted command per asset, few agent turns. [godogen motion tools](https://github.com/htdt/godogen_assets/blob/HEAD/motion/README.md), [AWS](https://aws.amazon.com/blogs/gametech/agentic-arcade-2026/), [blender-kiln benchmarks](https://github.com/elithril/blender-kiln/blob/main/docs/benchmarks.md)
- **Scripts suit hard surfaces, not faces or bodies.** [A Claude-scripted CC0 kit](https://github.com/danielgruginski/MedievalVillageKit); [a scripted head that passed 62 tests and was still wrong](https://github.com/RonildoBraga/lauder/issues/142)
- **Fitting generated clothes is the main risk.** No first-hand success with generated soft clothing on a shared body was found. [A studio's Tripo armour](https://forums.unrealengine.com/t/fitting-armour-clothing-to-metahumans-in-ue-5-8-3-best-workflow-to-avoid-hours-of-manual-fitting-per-set/2839852): helmets and bracers worked; chests, shoulders and boots took hours per set.
- **The counter-case:** [one author](https://github.com/bakboem/ai-3d-character-pipeline) generates whole outfits and aligns them to a shared skeleton. That's the fallback.

## Measured on the free packs (headless Blender 5.0.1, copied local poses, not Godot's retargeter)

- The body has the same 65 bone names as UAL1/UAL2. 14,318 triangles male, 15,060 female.
- Thigh joints differ between the free body and the outfits by 4.6 cm (male) and 7.2 cm (female). Names matching is not enough: lock one rest skeleton.
- Nearest-surface weight transfer stretched soft garments about as much as the artist's weights (99th percentile, Ranger body 1.29-1.92x against 1.26-1.80x). Rigid pieces went from 1.0x to 2.0-4.1x, so **plate is always bound to one bone**.
- Artist-made trousers peak at 5-15x on single edges, so a maximum-stretch limit of 1.0 may be unrealistic; judge by percentile.

## Licence

Both Standard zips, downloaded from itch.io on 2026-12-23, contain a CC0 1.0 `License_Standard.txt`, and both itch.io pages say CC0. Quaternius's newer licence (QAL v1.0, 2026-08-28) forbids redistribution but is per kit; the file in the download governs. Check it again for any new or updated download.

| Zip | SHA-256 |
|---|---|
| Universal Base Characters [Standard] | `fdbf1804c90dfc1ea03e992bff7da2dfd1a79318e13270a660180f9308455f40` |
| Modular Character Outfits - Fantasy [Standard] | `d7d1196601ddeadedfb7288f8e5624c35ad1a7287fc68de97c223b6e8ce2b926` |

## Results

Built 2026-12-23, for free. **One skeleton and one animation set carry both characters. The artist-made outfit is close to good enough; the scripted clothes aren't.** Two measured limits are missed (below). The user's playthrough is still open.

![Line-up](shared-base-body/1_lineup.jpg)

| Acceptance | Character 1 (Ranger outfit) | Character 2 (scripted clothes) |
|---|---|---|
| All 6 player clips through the existing BoneMap | pass | pass |
| p99 edge stretch within 15% of the artist's | **fail**: 5 of 6 clips pass, death is +17.3% | **fail**: all 6, +38.7% to +58.7% |
| Rigid parts at 1.0x (plate, scripted bracers) | pass, 1.0-1.0 | pass, 1.0-1.0 |
| No skin through clothing | **not strictly**: 0.07-0.80% of the character's pixels in each clip's worst frame | **not strictly**: 0.09-0.15% |
| At most 15,000 visible triangles | pass, 14,762 | pass, 14,761 |
| Fix rounds (limit 3) | 3 | 3 on shape, plus the colour darkening both characters shared |
| The user prefers it in play | open | open |

p99 stretch per clip (1.0 is unstretched):

| | heavy | light | death | roll | idle | run |
|---|---|---|---|---|---|---|
| Ranger, artist's weights | 1.723 | 1.765 | 1.606 | 1.684 | 1.661 | 1.803 |
| Character 1 | 1.895 | 1.997 | 1.884 | 1.881 | 1.855 | 1.989 |
| Character 2 | 2.497 | 2.772 | 2.426 | 2.672 | 2.304 | 2.528 |

- **Where the stretch is:** character 1's vest and trousers equal the artist's; the reduced sleeves (2.36 against 1.99) and the hood cut down to a collar (3.56) are worse. The artist's figure leaves out the hood, so the collar counts against character 1 only. Character 2's mantle (3.41) and shirt (3.05) are the worst parts.
- **The skin check** casts rays from 6 directions at 12 frames per clip, about 12 mm a pixel, so 0.80% is 18 pixels. It counts skin in front of a garment it should be under. Close-ups of four of the worst frames show no obvious skin through cloth; the small amounts are probably at the neck and wrist edges. Covered torso and leg faces are deleted, so those can't show.
- **The skeleton:** the `Legacy/` outfits and all three hair files used match at 0.0 cm. The free body is up to 3.4 cm off and is refitted by script; the current (non-Legacy) exports are 3-6.6 cm off and weren't used.

### What looks wrong

- **Character 1:** an olive patch of sleeve pokes through the back of the vest at the right armhole, and a teal sliver shows at the collar.
- **Character 2:** clothes sit skin-tight over a bodybuilder's torso, the mantle's edge is ragged, slivers of shirt poke through it, and the short hem reads as a loincloth.
- **Both:** teal turns green under the player's warm fill light. The wide crouch is the shared idle clip.

### Detail levels

![Retro, current rules, rich](shared-base-body/5_detail_levels.jpg)

- **Retro** (3,461 triangles, 256 px): the boots, bracers and collar break into shards and the face smears. That comes from automatic reduction; a model made for that budget would look better, so this isn't a fair test of a retro style.
- **Current rules** (14,762, 1024 px): holds up at every distance photographed.
- **Rich** (27,343, 2048 px plus normal and ORM maps): crisper hair and buckles close up, little gain at the gameplay camera. In the current lighting the plate goes nearly black and the hair gets bright rims, so it would need lighting work too.

More photos: [gameplay camera](shared-base-body/2_gameplay_camera.jpg), [faces](shared-base-body/3_faces.jpg), [run and heavy attack](shared-base-body/4_run_and_heavy.jpg).

### What this means

- **Use artist-made outfits for soft clothing** and scripts for rigid pieces. Three rounds didn't make body-offset cloth look like clothing.
- **15,000 triangles needed automatic reduction** of rigged parts (the sources are about 30,000), mostly boots and bracers. CLAUDE.md forbids decimating rigged meshes, so shipping this needs a decision: `decide-shared-body-triangles`.
- **Rebuilds aren't byte-identical.** Character 1 came out the same twice; character 2 moved by 2 triangles and up to 0.03x stretch. The cause wasn't found.

### Play it

```
scripts/tools/playtest-branch.sh spike/shared-base-body --no-launch
/Applications/Godot.app/Contents/MacOS/Godot --path ../project-whiskeyjack-review res://scenes/world/trials/SharedBodyTrial.tscn
```

**M** cycles today's player, character 1 and character 2; **N** cycles character 1's detail level. Everything else plays as in Level 1. The review copy keeps its own saves.

### Rebuild it

The scripts are in `scripts/tools/trials/shared_body/`; `assets/trials/shared_body/provenance.json` gives their order and the pack hashes, and `build_report.json` holds every number above.
