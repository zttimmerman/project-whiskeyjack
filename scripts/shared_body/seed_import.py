"""Shared body: write a character GLB's .import next to it before Godot's first import. Godot fills in the
rest and keeps these. Unlike the other characters there's no Fix Silhouette: this skeleton is the animation packs' own, so
the clips already fit it, and the fixer would level his feet and stand him on his heels."""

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
"retarget/bone_map": Resource("res://%s")
}
}
}
"""


def seed(model, bone_map):
    target = model.with_name(model.name + ".import")
    if not target.exists():
        target.write_text(TEMPLATE % bone_map)
