extends Node

# Photos of the hero's gear (scripts/gear/gear.py photos runs it), in the crypt room under its own lights and the
# player's fill light: the game's own player, changing clothes between photos. `today` is the one-mesh hero the user
# approved.
#   gear_photos.tscn -- <out dir> [stand] [move] [close] [collar] [bare] [held] [cost] [only=<outfit>]
# <outfit>_<shot>.png, one outfit for each allowed full set of data/gear/pieces.json; play_* is the game's own camera.
# `held` puts each thing for his hands in its slot (only=<hands> for one), and lays everything he can drop on the floor.
# `collar` follows his neck through every clip, from behind and both sides. `cost`, only when asked for, takes no
# photos: it prints the time to draw him, against the one-mesh hero, and to change his clothes.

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
const PLAYED := ["idle", "idle_guard", "run", "dodge_roll", "attack_light", "attack_heavy", "death"]
const COLLAR_TIMES := 4  # spread over each clip
const COLLAR_VIEWS := [["back", PI], ["side", PI / 2], ["far_side", -PI / 2], ["over_shoulder", PI - 0.8]]
const NECK_AT := Vector3(0, 1.5, 0)  # in the rest pose
const CROWD := 24  # one hero costs too little to measure
const MOVE_VIEWS := [["front", 0.5], ["back", PI - 0.5], ["side", PI / 2]]
const BARE := {
	"bare_chest": ["gear_trousers", "gear_low_boots"],
	"bare_feet": ["gear_tunic", "gear_trousers", "gear_belt"],
	"no_belt_gambeson": ["gear_gambeson", "gear_trousers", "gear_greaves"],
	"no_belt_tunic": ["gear_tunic", "gear_trousers", "gear_low_boots"],
	"nothing": [],
}

## Shot name -> what's in his hands
const HELD := {
	"levy_blade": ["levy_blade"],
	"iron_sword": ["sword_iron"],
	"iron_sword_and_shield": ["sword_iron", "shield_wooden"],
	"empty_hands": [],
}
const DROPPED := [
	["weapons", ["sword_iron", "levy_blade", "shield_wooden", "potion_health"]],
	["clothes", ["trousers", "gambeson", "greaves", "belt"]],
]
const DroppedItem := preload("res://scenes/items/DroppedItem.gd")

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
		sets = PackedStringArray(["stand", "move", "close", "collar", "bare", "held"])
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
		if "collar" in sets:
			await _collar(outfit)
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
	if "held" in sets:
		await _hold_each(only)
	if "cost" in sets:
		await _cost()
	get_tree().quit()


func _hold_each(only: String) -> void:
	_today.visible = false
	_model.visible = true
	var inventory: Inventory = _player.inventory
	for hands: String in HELD:
		if only and hands != only:
			continue
		for slot: String in ["weapon", "off_hand"]:
			inventory.unequip_item(slot, _player.stats)
		for id: String in HELD[hands]:
			inventory.equip_item(load("res://data/items/%s.tres" % id), _player.stats)
		_player.show_gear()  # the outfits above were put straight on his model
		for shot: Array in STAND:
			await _take(hands, shot)
		for i in MOVES.size():
			for view: Array in MOVE_VIEWS:
				var shot := ["%s_%d_%s" % [MOVES[i][0], i, view[0]], view[1], MOVES[i][0], MOVES[i][1], 0.85, 3.0]
				await _take(hands, shot)
		for played: Array in [["idle", 0.0], ["run", 0.2], ["attack_light", 0.2], ["attack_heavy", 0.45]]:
			await _play(hands, played[0], played[1])
	_model.visible = false
	for shown: Array in DROPPED:
		for i: int in shown[1].size():
			var at := Vector3(-1.5 + i, 0.05, 1.2)
			DroppedItem.place(load("res://data/items/%s.tres" % shown[1][i]), _player.get_parent(), at)
		_player.global_position = Vector3(0, 0.95, 3.0)
		_camera.look_at_from_position(Vector3(0, 2.3, 4.0), Vector3(0, 0.05, 1.3), Vector3.UP)
		await _save("dropped_%s" % shown[0], _camera, 0.0)
		for dropped in get_tree().get_nodes_in_group("dropped_item"):
			dropped.free()
	_model.visible = true


func _collar(outfit: String) -> void:
	for clip in CLIPS.get_animation_list():
		if clip not in PLAYED:
			continue
		for i in COLLAR_TIMES:
			var seconds := CLIPS.get_animation(clip).length * (i + 0.5) / COLLAR_TIMES
			for view: Array in COLLAR_VIEWS:
				await _place(view[1], clip, seconds)
				var neck := _neck()
				_camera.look_at_from_position(neck + Vector3(0, 0.2, 1.0), neck, Vector3.UP)
				await _save("%s_collar_%s_%d_%s" % [outfit, clip, i, view[0]], _camera, 0.75)
			await _play("%s_collar" % outfit, clip, seconds)


# Where the bone nearest his neck is now; bone names stay in the SocketMap
func _neck() -> Vector3:
	var skeleton := _model.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	var nearest := 0
	for bone in skeleton.get_bone_count():
		var away := skeleton.get_bone_global_rest(bone).origin.distance_to(NECK_AT)
		if away < skeleton.get_bone_global_rest(nearest).origin.distance_to(NECK_AT):
			nearest = bone
	return skeleton.global_transform * skeleton.get_bone_global_pose(nearest).origin


func _cost() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	await _place(-PI, "run", 0.2)
	(_player.get_node("CameraRig/Camera3D") as Camera3D).current = true
	var dressed: String = _outfits.keys()[1]
	for turn in 3:
		for way: String in ["nobody", "today", dressed]:
			_today.visible = false
			_model.visible = false
			var crowd := _make_crowd(way)
			await _measure("COST %d x %s, round %d" % [crowd.size(), way, turn])
			for copy in crowd:
				copy.free()
	var changes := _outfits.values().slice(1)
	var spent: Array[float] = []
	for i in 200:
		var worn: Array[String] = []
		worn.assign(changes[i % changes.size()])
		var from := Time.get_ticks_usec()
		_model.wear(worn)
		spent.append((Time.get_ticks_usec() - from) / 1000.0)
		await get_tree().process_frame
	print("SWAP first %.2f ms" % spent[0])
	spent.sort()
	print("SWAP median %.2f ms, worst %.2f ms of %d" % [spent[100], spent[199], spent.size()])


func _make_crowd(outfit: String) -> Array[Node]:
	if outfit != "nobody":
		_dress(outfit)
	var from := _today if outfit == "today" else _model
	var crowd: Array[Node] = []
	for i in 0 if outfit == "nobody" else CROWD:
		var copy := from.duplicate(0) as Node3D
		for node in copy.find_children("*", "Skeleton3D", true, false):  # as HeroView does
			node.owner = copy
			node.unique_name_in_owner = true
		_player.get_parent().add_child(copy)
		copy.visible = true
		copy.global_position = Vector3(-2.5 + (i % 6), 0.05, -0.5 - 1.1 * floori(i / 6.0))
		var animator: AnimationPlayer = copy.get_node("AnimationPlayer")
		animator.play(&"run")
		animator.seek(0.07 * i, true)
		crowd.append(copy)
	_today.visible = false
	_model.visible = false
	return crowd


func _measure(label: String) -> void:
	var viewport := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(viewport, true)
	var frame: Array[float] = []
	var cpu: Array[float] = []
	for f in 500:
		var from := Time.get_ticks_usec()
		await RenderingServer.frame_post_draw
		if f >= 150:
			frame.append((Time.get_ticks_usec() - from) / 1000.0)
			cpu.append(RenderingServer.viewport_get_measured_render_time_cpu(viewport))
	frame.sort()
	cpu.sort()
	print("%s: frame %.2f ms, render CPU %.3f ms" % [label, frame[175], cpu[175]])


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
