extends Node3D

# Swappable gear trial: wears build_gear.py's pieces. The body's regions and every worn piece are MeshInstance3Ds
# on the body's one skeleton, so the clips, the sockets and the held props don't notice a swap. Putting a piece on
# switches off the body regions under it; nothing is cut or rebuilt while the game runs.

const MESHES := "res://assets/meshes/trial_gear_%s.glb"

var worn: Array[String] = []
var skeleton: Skeleton3D
var _rules := {}
var _regions := {}  # region -> MeshInstance3D
var _pieces := {}  # piece -> MeshInstance3D


# `rules` is pieces.json; `layers` the render layers of whoever wears it (the player's own fill light, Player.gd)
func setup(rules: Dictionary, layers := 1) -> void:
	_rules = rules
	var body := (load(MESHES % "body") as PackedScene).instantiate()
	add_child(body)
	skeleton = body.find_children("*", "Skeleton3D", true, false)[0]
	for mesh: MeshInstance3D in skeleton.find_children("*", "MeshInstance3D", true, false):
		_regions[String(mesh.name).trim_prefix("region_")] = mesh
		mesh.layers = layers


func put_on(piece: String) -> void:
	var slot: String = _rules["pieces"][piece]["slot"]
	for other in worn.duplicate():
		if _rules["pieces"][other]["slot"] == slot:
			take_off(other)
	var scene := (load(MESHES % piece) as PackedScene).instantiate()
	var mesh := scene.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
	mesh.owner = null
	mesh.get_parent().remove_child(mesh)
	scene.free()
	skeleton.add_child(mesh)
	mesh.skeleton = NodePath("..")
	mesh.layers = (_regions["head"] as MeshInstance3D).layers
	_pieces[piece] = mesh
	worn.append(piece)
	_show_skin()


func take_off(piece: String) -> void:
	(_pieces[piece] as Node).free()
	_pieces.erase(piece)
	worn.erase(piece)
	_show_skin()


func wear(outfit: Array) -> void:
	for piece in worn.duplicate():
		if piece not in outfit:
			take_off(piece)
	for piece: String in outfit:
		if piece not in worn:
			put_on(piece)


func _show_skin() -> void:
	for region: String in _regions:
		var hidden := worn.any(func(p: String) -> bool: return region in _rules["pieces"][p]["hides"])
		(_regions[region] as MeshInstance3D).visible = not hidden
