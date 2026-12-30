extends Node3D

# Swappable gear trial: wears build_gear.py's pieces on the body's one skeleton, so the clips, the sockets and the held
# props don't notice a swap. Putting a piece on switches off the body regions under it.
# Two ways to draw them, to compare their cost: `joined` puts what's worn into one surface at each change of clothes;
# otherwise every region and piece is its own MeshInstance3D. The renderer pays for each skinned surface in every frame.

const MESHES := "res://assets/meshes/trial_gear_%s.glb"
const SHADER := preload("res://scripts/tools/trials/gear/gear_joined.gdshader")
const KEPT := [
	Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL, Mesh.ARRAY_TEX_UV, Mesh.ARRAY_BONES, Mesh.ARRAY_WEIGHTS, Mesh.ARRAY_INDEX
]

static var _read := {}  # mesh -> its arrays, read back from the renderer once

var joined := true
var worn: Array[String] = []
var skeleton: Skeleton3D
var _rules := {}
var _regions := {}  # region -> MeshInstance3D
var _pieces := {}  # piece -> MeshInstance3D
var _one := MeshInstance3D.new()
var _layers := 1


# `rules` is pieces.json; `layers` the render layers of whoever wears it (the player's own fill light, Player.gd)
func setup(rules: Dictionary, layers := 1) -> void:
	_rules = rules
	_layers = layers
	var body := (load(MESHES % "body") as PackedScene).instantiate()
	add_child(body)
	skeleton = body.find_children("*", "Skeleton3D", true, false)[0]
	for mesh: MeshInstance3D in skeleton.find_children("*", "MeshInstance3D", true, false):
		_regions[String(mesh.name).trim_prefix("region_")] = mesh
		mesh.layers = layers
	_one.name = "Worn"
	_one.layers = layers
	skeleton.add_child(_one)
	_one.skeleton = NodePath("..")
	_one.skin = (_regions["head"] as MeshInstance3D).skin
	_refresh()


func wear(outfit: Array) -> void:
	for piece in worn.duplicate():
		if piece not in outfit:
			_take_off(piece)
	for piece: String in outfit:
		if piece not in worn:
			_put_on(piece)
	_refresh()


func _put_on(piece: String) -> void:
	for other in worn.duplicate():
		if _rules["pieces"][other]["slot"] == _rules["pieces"][piece]["slot"]:
			_take_off(other)
	var scene := (load(MESHES % piece) as PackedScene).instantiate()
	var mesh := scene.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
	mesh.owner = null
	mesh.get_parent().remove_child(mesh)
	scene.free()
	skeleton.add_child(mesh)
	mesh.skeleton = NodePath("..")
	mesh.layers = _layers
	_pieces[piece] = mesh
	worn.append(piece)


func _take_off(piece: String) -> void:
	(_pieces[piece] as Node).free()
	_pieces.erase(piece)
	worn.erase(piece)


func _refresh() -> void:
	var shown: Array[MeshInstance3D] = []
	for region: String in _regions:
		var hidden := worn.any(func(p: String) -> bool: return region in _rules["pieces"][p]["hides"])
		(_regions[region] as MeshInstance3D).visible = not hidden and not joined
		if not hidden:
			shown.append(_regions[region])
	for piece: String in _pieces:
		(_pieces[piece] as MeshInstance3D).visible = not joined
		shown.append(_pieces[piece])
	_one.visible = joined
	if joined:
		_join(shown)


func _join(shown: Array[MeshInstance3D]) -> void:
	var all := []
	all.resize(Mesh.ARRAY_MAX)
	var which := PackedVector2Array()
	var albedos: Array[Texture2D] = []
	var start := 0
	for mesh in shown:
		var arrays := _arrays(mesh.mesh)
		var albedo := (mesh.mesh.surface_get_material(0) as BaseMaterial3D).albedo_texture
		if albedo not in albedos:
			albedos.append(albedo)
		var id := PackedVector2Array()
		id.resize((arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size())
		id.fill(Vector2(albedos.find(albedo), 0))
		which.append_array(id)
		for kind: int in KEPT:
			var add: Variant = arrays[kind]
			if kind == Mesh.ARRAY_INDEX and start:
				add = (add as PackedInt32Array).duplicate()
				for i in (add as PackedInt32Array).size():
					add[i] += start
			if all[kind] == null:
				all[kind] = add.duplicate()
			else:
				all[kind].append_array(add)
		start += id.size()
	all[Mesh.ARRAY_TEX_UV2] = which
	var out := ArrayMesh.new()
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, all)
	var material := ShaderMaterial.new()
	material.shader = SHADER
	for i in albedos.size():
		material.set_shader_parameter("albedo_%d" % i, albedos[i])
	out.surface_set_material(0, material)
	_one.mesh = out


static func _arrays(mesh: Mesh) -> Array:
	if not _read.has(mesh):
		_read[mesh] = mesh.surface_get_arrays(0)
	return _read[mesh]


# Whether every piece's bones are in the body's order, which joining relies on
func same_bones() -> bool:
	return _pieces.values().all(func(m: MeshInstance3D) -> bool: return _binds(m.skin) == _binds(_one.skin))


func _binds(skin: Skin) -> Array:
	return range(skin.get_bind_count()).map(
		func(i: int) -> Array: return [skin.get_bind_name(i), skin.get_bind_pose(i)]
	)
