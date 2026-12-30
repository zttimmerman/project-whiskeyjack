extends TextureRect

## The hero as he looks now, live, in a menu: a copy of the player's model in a small world of its own with one light.
## Nothing depends on it: without a player model it stays empty. It costs nothing while the menu is closed.

const MODEL := ^"PlayerModel"
const TURN_DEG := -24.0  # a three-quarter view
const HEIGHT := 2.04  # metres the picture shows, floor to top edge
const FOV := 22.0

var _view: SubViewport
var _model: Node3D


func _ready() -> void:
	_view = SubViewport.new()
	_view.own_world_3d = true
	_view.transparent_bg = true
	_view.msaa_3d = Viewport.MSAA_4X
	_view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(_view)
	var camera := Camera3D.new()
	camera.fov = FOV
	camera.position = Vector3(0, HEIGHT / 2.0 - 0.1, HEIGHT / 2.0 / tan(deg_to_rad(FOV / 2.0)))
	camera.environment = Environment.new()
	camera.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	camera.environment.ambient_light_color = Color("8f8073")  # the levels' ambient (art bible)
	camera.environment.ambient_light_energy = 0.8
	_view.add_child(camera)
	var light := DirectionalLight3D.new()
	light.light_color = Color("ffcc80").lerp(Color.WHITE, 0.4)
	light.rotation_degrees = Vector3(-30, -30, 0)
	_view.add_child(light)
	texture = _view.get_texture()


## Copies `player`'s model, with whatever he wears and holds. Call again when that changes
func show_model(player: Node) -> void:
	clear()
	var source := player.get_node_or_null(MODEL) as Node3D if player else null
	if source == null:
		return
	_model = source.duplicate(0)
	# The clips find the skeleton by its unique name, which a copy has only once it has an owner
	for node in _model.find_children("*", "Skeleton3D", true, false):
		node.owner = _model
		node.unique_name_in_owner = true
	_model.transform = Transform3D(Basis(Vector3.UP, deg_to_rad(TURN_DEG)), Vector3.ZERO)
	_view.add_child(_model)
	var clips := _model.get_node_or_null("AnimationPlayer") as AnimationPlayer
	if clips and clips.has_animation("idle"):
		clips.play("idle", 0.0)
	# The picture's own pixels, not the stretched canvas's, so he's as sharp as the game
	_view.size = Vector2i((size * get_viewport().get_final_transform().get_scale()).ceil()).max(Vector2i(2, 2))
	_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS


func clear() -> void:
	_view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	if _model:
		_model.free()
		_model = null
