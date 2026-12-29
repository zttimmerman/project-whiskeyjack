extends Node

# Side-by-side check for docs/backlog/shared-body-production.md: the crypt room as it is, with keys to swap the
# player's model and his standing pose. Lives only in PlayerCompare.tscn; Player.gd is untouched, so this swaps the
# animation player it drives.
#   M  the new player (15,000 triangles) -> the same at 28,000 -> the previous player
#   N  how he stands: upright, guard when locked on (shipped) -> always the old crouch -> two more upright poses
# Launch: godot --path . res://scenes/world/trials/PlayerCompare.tscn

const HeldProps := preload("res://scripts/combat/HeldProps.gd")
const CLIPS := preload("res://data/animations/player_library.tres")
const CANDIDATES := preload("res://data/animations/player_idle_candidates_library.tres")
const PLAYER_LAYER := 2  # CameraRig/FillLight's render layer, as in Player.gd
const MODELS: Array[Dictionary] = [
	{"label": "New player, 15,000 triangles"},
	{"label": "New player, 28,000 triangles", "path": "res://assets/meshes/line_soldier_detail.glb"},
	{"label": "Previous player", "path": "res://assets/meshes/player.glb"},
]
const STANCES: Array[Dictionary] = [
	{"label": "upright, guard when locked on"},
	{"label": "always the old crouch", "idle": "idle_guard"},
	{"label": "upright, left arm forward", "idle": "torch_arm"},
	{"label": "upright, left arm across", "idle": "shield_arm"},
]

static var _model := 0  # kept across the scene reload after a death
static var _stance := 0

var _models: Array[Node3D] = []
var _players: Array[AnimationPlayer] = []
var _blends := {}  # [from, to] -> seconds, as Player.tscn sets them; removing a library forgets them

@onready var _player: CharacterBody3D = get_parent().get_node("Player")
@onready var _label: Label = $Overlay/ModelName


func _ready() -> void:
	var shipped := _player.get_node("PlayerModel/AnimationPlayer") as AnimationPlayer
	for from in CLIPS.get_animation_list():
		for to in CLIPS.get_animation_list():
			_blends[[from, to]] = shipped.get_blend_time(from, to)
	for spec in MODELS:
		_add_model(spec)
	show_choice(_model, _stance)


func _unhandled_key_input(event: InputEvent) -> void:
	var key := event as InputEventKey
	if not key.pressed or key.echo:
		return
	if key.physical_keycode == KEY_M:
		show_choice((_model + 1) % MODELS.size(), _stance)
	elif key.physical_keycode == KEY_N:
		show_choice(_model, (_stance + 1) % STANCES.size())


func current_model() -> Node3D:
	return _models[_model]


func show_choice(model: int, stance: int) -> void:
	_model = model
	_stance = stance
	for i in _models.size():
		_models[i].visible = i == model
		_players[i].stop(true)
	var now := _players[model]
	now.remove_animation_library(&"")
	now.add_animation_library(&"", _library(MODELS[model].has("path") and not _has_fingers(_models[model])))
	for pair: Array in _blends:
		now.set_blend_time(pair[0], pair[1], _blends[pair])
	_player.set("_anim_player", now)
	_player.set("_playing_oneshot", false)
	now.play(&"idle")
	_label.text = "M: %s\nN: standing %s" % [MODELS[model]["label"], STANCES[stance]["label"]]


# The player's clips with the chosen stance as his idle; the previous model has no finger bones to drive
func _library(strip_fingers: bool) -> AnimationLibrary:
	var out := AnimationLibrary.new()
	for clip in CLIPS.get_animation_list():
		out.add_animation(clip, _clip(CLIPS.get_animation(clip), strip_fingers))
	var idle: String = STANCES[_stance].get("idle", "")
	if idle:
		var source: AnimationLibrary = CLIPS if CLIPS.has_animation(idle) else CANDIDATES
		out.remove_animation(&"idle")
		out.add_animation(&"idle", _clip(source.get_animation(idle), strip_fingers))
	return out


func _clip(clip: Animation, strip_fingers: bool) -> Animation:
	if not strip_fingers:
		return clip
	var out := clip.duplicate() as Animation
	for t in range(out.get_track_count() - 1, -1, -1):
		var bone := String(out.track_get_path(t).get_concatenated_subnames())
		for finger: String in ["Thumb", "Index", "Middle", "Ring", "Little"]:
			if bone.contains(finger):
				out.remove_track(t)
				break
	return out


func _has_fingers(model: Node3D) -> bool:
	return _skeleton(model).find_bone("RightIndexProximal") != -1


func _skeleton(model: Node3D) -> Skeleton3D:
	return model.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D


func _add_model(spec: Dictionary) -> void:
	var shipped := _player.get_node("PlayerModel") as Node3D
	var shipped_player := shipped.get_node("AnimationPlayer") as AnimationPlayer
	if not spec.has("path"):
		_models.append(shipped)
		_players.append(shipped_player)
		return
	var model := (load(spec["path"]) as PackedScene).instantiate() as Node3D
	model.transform = shipped.transform
	_player.add_child(model)
	var animator := AnimationPlayer.new()
	animator.name = "AnimationPlayer"
	model.add_child(animator)
	animator.root_node = NodePath("..")
	animator.add_animation_library(&"", CLIPS)
	animator.playback_default_blend_time = shipped_player.playback_default_blend_time
	animator.animation_finished.connect(Callable(_player, "_on_animation_finished"))
	HeldProps.attach(model, _player.socket_map, _player.held_props, spec["label"])
	for mesh: VisualInstance3D in model.find_children("*", "VisualInstance3D", true, false):
		mesh.layers |= 1 << (PLAYER_LAYER - 1)
	_models.append(model)
	_players.append(animator)
