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

Pending (`spike-shared-base-body`).
