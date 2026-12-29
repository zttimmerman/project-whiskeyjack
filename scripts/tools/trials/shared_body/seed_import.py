"""Shared-body trial: write a character model's .import next to it, before Godot's first import.

    python3 scripts/tools/trials/shared_body/seed_import.py <model.gltf|glb> ...

Same retarget settings as the shipped player (humanoid BoneMap + Fix Silhouette), with the Quaternius map.
Godot fills in the rest (uid, remap, the other params) and keeps these.
"""
import sys
from pathlib import Path

TEMPLATE = """[remap]

importer="scene"
importer_version=1
type="PackedScene"

[deps]

[params]

meshes/generate_lods=false
animation/import=false
_subresources={
"nodes": {
"PATH:Armature/Skeleton3D": {
"retarget/bone_map": Resource("res://data/rigs/quaternius_bone_map.tres"),
"retarget/rest_fixer/fix_silhouette/enable": true
}
}
}
"""
for model in map(Path, sys.argv[1:]):
    target = model.with_name(model.name + ".import")
    if not target.exists():
        target.write_text(TEMPLATE)
        print("seeded", target)
