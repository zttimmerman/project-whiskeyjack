extends Node

# Shared-body trial (docs/trials/shared-base-body.md): Level 1 as it is, with one key to change the player's
# model. Lives only in SharedBodyTrial.tscn; Player.gd is untouched, so this swaps the animation player it drives.
#   M  today's player -> character 1 -> character 2
#   N  character 1's level of detail: current rules -> retro -> rich
# Launch: godot --path . res://scenes/world/trials/SharedBodyTrial.tscn

signal model_changed(label: String)

const HeldProps := preload("res://scripts/combat/HeldProps.gd")
const TRIAL := "res://assets/trials/shared_body/"
const FINGER_CLIPS := preload("res://assets/trials/shared_body/player_with_fingers.res")
const PLAYER_LAYER := 2  # CameraRig/FillLight's render layer, as in Player.gd
const TODAY := "Today's player"
const MODELS: Array[Dictionary] = [
	{"label": TODAY},
	{"label": "Character 1: Ranger outfit", "path": TRIAL + "character1/character1.gltf"},
	{"label": "Character 2: scripted clothes", "path": TRIAL + "character2/character2.gltf"},
	{"label": "Character 1, retro (3.5k triangles, 256 px)", "path": TRIAL + "character1/character1_retro.gltf"},
	{
		"label": "Character 1, rich (27k triangles, normal + ORM maps)",
		"path": TRIAL + "character1/character1_rich.gltf"
	},
]
const MAIN_CYCLE := [0, 1, 2]
const DETAIL_CYCLE := [1, 3, 4]

static var _current := 1  # kept across the scene reload after a death

var _models: Array[Node3D] = []
var _players: Array[AnimationPlayer] = []

@onready var _player: CharacterBody3D = get_parent().get_node("Player")
@onready var _label: Label = $Overlay/ModelName


func _ready() -> void:
	for spec in MODELS:
		_add_model(spec)
	show_model(_current)


func _unhandled_key_input(event: InputEvent) -> void:
	var key := event as InputEventKey
	if not key.pressed or key.echo:
		return
	if key.physical_keycode == KEY_M:
		show_model(_next(MAIN_CYCLE))
	elif key.physical_keycode == KEY_N:
		show_model(_next(DETAIL_CYCLE))


func current_label() -> String:
	return MODELS[_current]["label"]


func current_model() -> Node3D:
	return _models[_current]


func show_model(index: int) -> void:
	var before: AnimationPlayer = _player.get("_anim_player")
	var clip := before.current_animation
	var at := before.current_animation_position if clip else 0.0
	_current = index
	for i in _models.size():
		_models[i].visible = i == index
		if i != index:
			_players[i].stop(true)
	var now := _players[index]
	_player.set("_anim_player", now)
	now.play(clip if clip else &"idle")
	now.seek(at, true)
	_label.text = "%s\nM: next model    N: character 1 detail level" % current_label()
	model_changed.emit(current_label())


func _next(cycle: Array) -> int:
	return cycle[(cycle.find(_current) + 1) % cycle.size()]


func _add_model(spec: Dictionary) -> void:
	var today := _player.get_node("PlayerModel") as Node3D
	var today_player := today.get_node("AnimationPlayer") as AnimationPlayer
	if not spec.has("path"):
		_models.append(today)
		_players.append(today_player)
		return
	var model := (load(spec["path"]) as PackedScene).instantiate() as Node3D
	model.transform = today.transform
	_player.add_child(model)
	var animator := AnimationPlayer.new()
	animator.name = "AnimationPlayer"
	model.add_child(animator)
	animator.root_node = NodePath("..")
	animator.add_animation_library("", FINGER_CLIPS)
	animator.playback_default_blend_time = today_player.playback_default_blend_time
	for from in FINGER_CLIPS.get_animation_list():
		for to in FINGER_CLIPS.get_animation_list():
			animator.set_blend_time(from, to, today_player.get_blend_time(from, to))
	animator.animation_finished.connect(Callable(_player, "_on_animation_finished"))
	HeldProps.attach(model, _player.socket_map, _player.held_props, spec["label"])
	for mesh: VisualInstance3D in model.find_children("*", "VisualInstance3D", true, false):
		mesh.layers |= 1 << (PLAYER_LAYER - 1)
	if spec["path"].contains("_rich"):
		_give_back_specular(model)
	_models.append(model)
	_players.append(animator)


# The project's importer turns specular off for albedo-only assets; the rich variant's roughness map needs it.
func _give_back_specular(model: Node3D) -> void:
	for mesh: MeshInstance3D in model.find_children("Character*", "MeshInstance3D", true, false):
		for i in mesh.mesh.get_surface_count():
			var material := mesh.mesh.surface_get_material(i).duplicate() as BaseMaterial3D
			material.metallic_specular = 0.5
			mesh.set_surface_override_material(i, material)
