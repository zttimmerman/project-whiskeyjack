extends Node

# Photographs items' own models for Item.icon: one light, no background, 192 x 192. Needs a window for its pixels:
#   scripts/tools/quiet_godot.sh /Applications/Godot.app/Contents/MacOS/Godot --path . \
#       res://scripts/tools/make_item_icons.tscn [-- <item id> ...]
# Writes assets/textures/items/<item id>.png; then set `icon` in the item's .tres. For a new item, add a line to
# MODELS, its longest side across the picture's diagonal if it's thin. An item without a model needs nothing: the
# menu shows its slot's symbol (scripts/tools/ui_symbols.py).

const OUT := "res://assets/textures/items/"
const SIZE := 192
const FILL := 0.94  # of the picture, by the model's longer side
## Item id -> its model, and how it's turned in degrees: about its own height first, then leaned in the picture
const MODELS := {
	"sword_iron": ["res://assets/meshes/crypt_sword.glb", 0.0, -45.0],
	"levy_blade": ["res://assets/meshes/prop_levy_blade.glb", 0.0, -45.0],
	"shield_wooden": ["res://assets/meshes/round_shield.glb", 25.0, 0.0],
	"potion_health": ["res://assets/meshes/crypt_bottle.glb", 20.0, -14.0],
	"gambeson": ["res://assets/meshes/gear_gambeson.glb", -58.0, 0.0],
	"tunic_wool": ["res://assets/meshes/gear_tunic.glb", -45.0, 0.0],
	"trousers": ["res://assets/meshes/gear_trousers.glb", -20.0, 0.0],
	"greaves": ["res://assets/meshes/gear_greaves.glb", -35.0, 0.0],
	"low_boots": ["res://assets/meshes/gear_low_boots.glb", -35.0, 0.0],
	"belt": ["res://assets/meshes/gear_belt.glb", -20.0, 0.0],
}

var _view: SubViewport
var _camera: Camera3D


func _ready() -> void:
	_view = SubViewport.new()
	_view.size = Vector2i.ONE * SIZE
	_view.own_world_3d = true
	_view.transparent_bg = true
	_view.msaa_3d = Viewport.MSAA_8X
	_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(_view)
	_camera = Camera3D.new()
	_camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	_camera.position.z = 10.0
	_camera.environment = Environment.new()
	_camera.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	_camera.environment.ambient_light_color = Color("cfc4b4")
	_camera.environment.ambient_light_energy = 1.3
	_view.add_child(_camera)
	var light := DirectionalLight3D.new()
	light.light_color = Color("ffe6bf")
	light.light_energy = 2.4
	light.rotation_degrees = Vector3(-35, -35, 0)
	_view.add_child(light)
	DirAccess.make_dir_recursive_absolute(OUT)
	var wanted := OS.get_cmdline_user_args()
	for id: String in MODELS:
		if wanted.is_empty() or id in wanted:
			await _photograph(id)
	get_tree().quit()


func _photograph(id: String) -> void:
	var model: Node3D = (load(MODELS[id][0]) as PackedScene).instantiate()
	var lean := Basis(Vector3.BACK, deg_to_rad(MODELS[id][2]))
	model.basis = lean * Basis(Vector3.UP, deg_to_rad(MODELS[id][1])) * model.basis
	_view.add_child(model)
	var seen := _seen(model)
	_camera.position = Vector3(seen.get_center().x, seen.get_center().y, 10.0)
	_camera.size = maxf(seen.size.x, seen.size.y) / FILL
	for _i in 3:
		await RenderingServer.frame_post_draw
	_view.get_texture().get_image().save_png(OUT + id + ".png")
	print("ICON ", id)
	model.free()


# The rectangle its corners fill as the camera sees them, by vertices: a leaning model's box is far too large
func _seen(model: Node3D) -> Rect2:
	var seen := Rect2()
	var first := true
	for node: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		for point in node.mesh.get_faces():
			var at := node.global_transform * point
			seen = Rect2(at.x, at.y, 0, 0) if first else seen.expand(Vector2(at.x, at.y))
			first = false
	return seen
