extends Node3D

## The hero's model: one nude body cut into regions, and the pieces of gear he wears on its skeleton, so the clips, the
## sockets and the held props don't notice a change of clothes. A piece switches off the regions it covers, and may
## switch on a stand-in (a slim neck inside a standing collar). The rest is joined into one mesh with one surface,
## because the renderer pays for each skinned surface in every frame.
## The pieces are built by scripts/gear/ (asset-pipeline skill -> Clothes the hero can take off).

const MESHES := "res://assets/meshes/%s.glb"
const PIECES := "res://data/gear/pieces.json"
const SHADER := preload("res://scenes/player/gear_joined.gdshader")
const REGION := "region_"
const STAND_IN := "stand_in_"  # a region that shows only while a worn piece asks for it
const SHADER_ALBEDOS := 8
const KEPT := [
	Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL, Mesh.ARRAY_TEX_UV, Mesh.ARRAY_BONES, Mesh.ARRAY_WEIGHTS, Mesh.ARRAY_INDEX
]

static var _pieces := {}  # piece -> {slot, hides, shows}
static var _parts := {}  # piece -> {"arrays", "albedo", "skin"}, read back from the renderer once

var _regions := {}  # region -> the same as a _parts entry
var _stand_ins := {}
var _drawn: MeshInstance3D
var _worn: Array[String] = []


func _enter_tree() -> void:
	if not _regions.is_empty():
		return
	if _pieces.is_empty():
		_pieces = JSON.parse_string(FileAccess.get_file_as_string(PIECES))
	var skeleton := find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	for mesh: MeshInstance3D in skeleton.find_children(REGION + "*", "MeshInstance3D", true, false):
		_regions[String(mesh.name).trim_prefix(REGION)] = _read(mesh)
		mesh.free()
	for mesh: MeshInstance3D in skeleton.find_children(STAND_IN + "*", "MeshInstance3D", true, false):
		_stand_ins[String(mesh.name).trim_prefix(STAND_IN)] = _read(mesh)
		mesh.free()
	_drawn = MeshInstance3D.new()
	_drawn.name = "Worn"
	_drawn.skin = _regions["head"]["skin"]
	skeleton.add_child(_drawn)
	_drawn.skeleton = NodePath("..")
	_join()


## Wears exactly these pieces
func wear(pieces: Array[String]) -> void:
	if pieces == _worn:
		return
	_worn = pieces.duplicate()
	_join()


func get_worn() -> Array[String]:
	return _worn.duplicate()


## The parts of his body that show, stand-ins included
func get_shown_regions() -> Array[String]:
	var shown: Array[String] = []
	for region: String in _regions:
		if not _worn.any(func(piece: String) -> bool: return region in _pieces[piece]["hides"]):
			shown.append(region)
	for region: String in _stand_ins:
		if _worn.any(func(piece: String) -> bool: return region in _pieces[piece]["shows"]):
			shown.append(region)
	return shown


## Whether a piece's bones are in the body's order, which joining relies on
func fits(piece: String) -> bool:
	return _binds(_part(piece)["skin"]) == _binds(_drawn.skin)


func _join() -> void:
	var shown: Array[Dictionary] = []
	for region in get_shown_regions():
		shown.append(_regions[region] if _regions.has(region) else _stand_ins[region])
	for piece in _worn:
		shown.append(_part(piece))
	var all := []
	all.resize(Mesh.ARRAY_MAX)
	var which := PackedVector2Array()
	var albedos: Array[Texture2D] = []
	var start := 0
	for part in shown:
		if part["albedo"] not in albedos:
			albedos.append(part["albedo"])
		var id := PackedVector2Array()
		id.resize((part["arrays"][Mesh.ARRAY_VERTEX] as PackedVector3Array).size())
		id.fill(Vector2(albedos.find(part["albedo"]), 0))
		which.append_array(id)
		for kind: int in KEPT:
			var add: Variant = part["arrays"][kind].duplicate()
			if kind == Mesh.ARRAY_INDEX and start:
				for i in (add as PackedInt32Array).size():
					add[i] += start
			if all[kind] == null:
				all[kind] = add
			else:
				all[kind].append_array(add)
		start += id.size()
	all[Mesh.ARRAY_TEX_UV2] = which
	assert(albedos.size() <= SHADER_ALBEDOS, "gear_joined.gdshader has no room for another albedo")
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, all)
	var material := ShaderMaterial.new()
	material.shader = SHADER
	for i in albedos.size():
		material.set_shader_parameter("albedo_%d" % i, albedos[i])
	mesh.surface_set_material(0, material)
	_drawn.mesh = mesh


static func _part(piece: String) -> Dictionary:
	if not _parts.has(piece):
		var scene := (load(MESHES % piece) as PackedScene).instantiate()
		_parts[piece] = _read(scene.find_children("*", "MeshInstance3D", true, false)[0])
		scene.free()
	return _parts[piece]


static func _read(from: MeshInstance3D) -> Dictionary:
	return {
		"arrays": from.mesh.surface_get_arrays(0),
		"albedo": (from.mesh.surface_get_material(0) as BaseMaterial3D).albedo_texture,
		"skin": from.skin,
	}


static func _binds(skin: Skin) -> Array:
	return range(skin.get_bind_count()).map(
		func(i: int) -> Array: return [skin.get_bind_name(i), skin.get_bind_pose(i)]
	)
