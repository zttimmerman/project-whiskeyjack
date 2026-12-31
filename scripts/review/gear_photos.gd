extends Node

# Photos of the hero's gear (scripts/gear/gear.py photos runs it), in the crypt room under its own lights and the
# player's fill light: the game's own player, changing clothes between photos. `today` is the one-mesh hero the user
# approved.
#   gear_photos.tscn -- <out dir> [stand] [move] [close] [bare] [only=<outfit>]
# <outfit>_<shot>.png, one outfit for each allowed full set of data/gear/pieces.json; play_* is the game's own camera.

const HeldProps := preload("res://scripts/combat/HeldProps.gd")
const ROOM := "res://scenes/world/crypt/CryptRoom.tscn"
const TODAY := "res://assets/meshes/line_soldier.glb"
const CLIPS := preload("res://data/animations/player_library.tres")
const SPOT := Vector3(0, 0.95, 1.5)
const SETTLE := 20
const LAYERS := 3  # the world's, and the one only the player's fill light reaches (Player.gd)
# [name, turn away from the camera, clip, seconds into it, height aimed at, distance]
const STAND := [
	["front", 0.0, "idle", 0.0, 0.95, 2.9],
	["turned", 0.7, "idle", 0.0, 0.95, 2.9],
	["side", PI / 2, "idle", 0.0, 0.95, 2.9],
	["far_side", -PI / 2, "idle", 0.0, 0.95, 2.9],
	["back", PI, "idle", 0.0, 0.95, 2.9],
]
const CLOSE := [
	["waist_front", 0.0, "idle", 0.0, 1.05, 1.15],
	["waist_side", PI / 2, "idle", 0.0, 1.05, 1.15],
	["waist_back", PI, "idle", 0.0, 1.05, 1.15],
	["neck_front", 0.0, "idle", 0.0, 1.5, 0.9],
	["neck_back", PI - 0.4, "idle", 0.0, 1.5, 0.9],
	["knee_front", 0.4, "idle", 0.0, 0.4, 1.25],
	["knee_back", PI - 0.4, "run", 0.3, 0.4, 1.4],
	["waist_run", 0.6, "run", 0.2, 1.0, 1.3],
	["waist_heavy", -0.6, "attack_heavy", 0.75, 1.0, 1.4],
	["neck_run", PI - 0.5, "run", 0.2, 1.45, 1.1],
]
const MOVES := [
	["run", 0.2],
	["run", 0.65],
	["attack_light", 0.2],
	["attack_light", 0.4],
	["attack_heavy", 0.45],
	["attack_heavy", 0.75],
	["dodge_roll", 0.12],
	["dodge_roll", 0.3],
	["dodge_roll", 0.5]
]
const MOVE_VIEWS := [["front", 0.5], ["back", PI - 0.5], ["side", PI / 2]]
const BARE := {
	"bare_chest": ["gear_trousers", "gear_low_boots"],
	"bare_feet": ["gear_tunic", "gear_trousers", "gear_belt"],
	"no_belt_gambeson": ["gear_gambeson", "gear_trousers", "gear_greaves"],
	"no_belt_tunic": ["gear_tunic", "gear_trousers", "gear_low_boots"],
	"nothing": [],
}

var _out := ""
var _outfits := {}
var _player: CharacterBody3D
var _model: Node3D
var _today: Node3D
var _camera := Camera3D.new()


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	_out = args[0]
	var sets := args.slice(1)
	var only := ""
	for word in args:
		if word.begins_with("only="):
			only = word.trim_prefix("only=")
			sets.erase(word)
	if sets.is_empty():
		sets = PackedStringArray(["stand", "move", "close", "bare"])
	_find_outfits()
	var room := (load(ROOM) as PackedScene).instantiate()
	add_child(room)
	_player = room.get_node("Player")
	_player.set_process_input(false)
	var hud := room.get_node_or_null("CanvasLayer") as CanvasLayer
	if hud:
		hud.visible = false
	for enemy in get_tree().get_nodes_in_group("enemy"):
		enemy.queue_free()
	add_child(_camera)
	_camera.fov = 40.0
	_model = _player.get_node("PlayerModel")
	_add_today()
	for outfit: String in _outfits:
		if only and outfit != only:
			continue
		_dress(outfit)
		if "stand" in sets:
			for shot: Array in STAND:
				await _take(outfit, shot)
			await _play(outfit, "idle", 0.0)
		if "close" in sets:
			for shot: Array in CLOSE:
				await _take(outfit, shot)
		if "move" in sets:
			for i in MOVES.size():
				for view: Array in MOVE_VIEWS:
					var shot := ["%s_%d_%s" % [MOVES[i][0], i, view[0]], view[1], MOVES[i][0], MOVES[i][1], 0.85, 3.0]
					await _take(outfit, shot)
				await _play(outfit, MOVES[i][0], MOVES[i][1])
	if "bare" in sets:
		for outfit: String in BARE:
			_dress(outfit)
			for shot: Array in STAND:
				await _take(outfit, shot)
	get_tree().quit()


# One piece for every slot that has any, in each combination
func _find_outfits() -> void:
	var pieces: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/gear/pieces.json"))
	var sets: Array[Array] = [[]]
	for slot: String in Inventory.new().equipment:
		var fitting := pieces.keys().filter(func(piece: String) -> bool: return pieces[piece]["slot"] == slot)
		if fitting.is_empty():
			continue
		var more: Array[Array] = []
		for worn in sets:
			for piece: String in fitting:
				more.append(worn + [piece])
		sets = more
	_outfits["today"] = []
	for worn in sets:
		_outfits["+".join(worn.map(func(piece: String) -> String: return piece.trim_prefix("gear_")))] = worn


func _add_today() -> void:
	_today = (load(TODAY) as PackedScene).instantiate()
	_player.add_child(_today)
	_today.transform = _model.transform
	var animator := AnimationPlayer.new()
	animator.name = "AnimationPlayer"
	_today.add_child(animator)
	animator.root_node = NodePath("..")
	animator.add_animation_library(&"", CLIPS)
	HeldProps.attach(_today, _player.socket_map, _player.held_props, "Today")
	for mesh: VisualInstance3D in _today.find_children("*", "VisualInstance3D", true, false):
		mesh.layers = LAYERS


func _dress(outfit: String) -> void:
	_today.visible = outfit == "today"
	_model.visible = outfit != "today"
	var worn: Array[String] = []
	worn.assign(BARE.get(outfit, _outfits.get(outfit, [])))
	_model.wear(worn)


func _hold(clip: String, seconds: float) -> void:
	for model: Node3D in [_model, _today]:
		var animator: AnimationPlayer = model.get_node("AnimationPlayer")
		animator.play(clip, 0.0)
		animator.seek(seconds, true)
		animator.pause()


func _place(turn: float, clip: String, seconds: float) -> void:
	_player.set_physics_process(false)
	_player.global_position = SPOT
	_player.rotation.y = PI + turn
	_hold(clip, seconds)
	for i in SETTLE:
		await get_tree().physics_frame


func _take(outfit: String, shot: Array) -> void:
	await _place(shot[1], shot[2], shot[3])
	var target := Vector3(SPOT.x, shot[4] + 0.05, SPOT.z)
	_camera.look_at_from_position(target + Vector3(0, 0.15, shot[5]), target, Vector3.UP)
	await _save(outfit + "_" + shot[0], _camera, 0.75)


# The game's own camera, behind him
func _play(outfit: String, clip: String, seconds: float) -> void:
	await _place(-PI, clip, seconds)
	_player.set("_cam_yaw", 0.0)
	_player.set("_cam_pitch", 0.0)
	_player.get_node("CameraRig").update_view(1.0, 0.0, 0.0, null)
	await _save("%s_play_%s_%d" % [outfit, clip, roundi(seconds * 100)], _player.get_node("CameraRig/Camera3D"), 0.0)


func _save(shot: String, camera: Camera3D, shape: float) -> void:
	camera.current = true
	await get_tree().process_frame
	await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var image := get_viewport().get_texture().get_image()
	if shape > 0.0:
		var width := mini(image.get_width(), roundi(image.get_height() * shape))
		image = image.get_region(Rect2i(roundi((image.get_width() - width) / 2.0), 0, width, image.get_height()))
	image.save_png(_out.path_join(shot + ".png"))
