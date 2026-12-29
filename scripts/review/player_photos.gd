extends Node

# Review photos of the player in the crypt room: every model and stance of scenes/world/trials/PlayerCompare.tscn from
# the same spots, under the room's own lights and his own fill light. Windowed (headless can't render):
#   scripts/tools/quiet_godot.sh <godot> --path . --resolution 1280x720 res://scripts/review/player_photos.tscn \
#       -- <out dir> [set ...] [crowd=<n>]
# Sets: models (each model: play, front, back, side, face, props), stances (each stance: play, front, side), moves
# (gameplay camera, 6 clips at their worst moments, plus an outside view), time (frame time with a crowd, per model).
# Writes <set>_<shot>_<index>.png.

const COMPARE := "res://scenes/world/trials/PlayerCompare.tscn"
const SPOT := Vector3(0, 0.95, 1.5)
const FACING := 0.0  # his back to the stairs, looking down the hall
const SETTLE := 30
# [clip, seconds into it]
const MOVES := [
	["run", 0.2],
	["run", 0.65],
	["attack_light", 0.2],
	["attack_heavy", 0.45],
	["attack_heavy", 0.75],
	["dodge_roll", 0.12],
	["dodge_roll", 0.3],
	["death", 0.7],
	["death", 2.3],
	["idle_guard", 0.5]
]

var _crowd := 12  # crowd=<n>: at 12 a fast Mac sits at its display's cap, which hides any difference
var _room: Node3D
var _player: CharacterBody3D
var _switch: Node
var _camera := Camera3D.new()
var _out := ""


func _ready() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var args := OS.get_cmdline_user_args()
	_out = args[0]
	var sets := args.slice(1) if args.size() > 1 else PackedStringArray(["models", "stances", "moves", "time"])
	for i in range(sets.size() - 1, -1, -1):
		if sets[i].begins_with("crowd="):
			_crowd = int(sets[i].trim_prefix("crowd="))
			sets.remove_at(i)
	_room = (load(COMPARE) as PackedScene).instantiate()
	add_child(_room)
	_player = _room.get_node("Player")
	_player.set_process_input(false)  # a moving mouse must not turn the camera
	_switch = _room.get_node("ModelSwitch")
	_switch.get_node("Overlay").visible = false
	var hud := _room.get_node_or_null("CanvasLayer")
	if hud:
		hud.visible = false
	for enemy in get_tree().get_nodes_in_group("enemy"):
		enemy.queue_free()
	add_child(_camera)
	_camera.fov = 40.0
	if "models" in sets:
		for i: int in _switch.MODELS.size():
			_switch.show_choice(i, 1 if i == 2 else 0)  # the previous player as he stood
			await _portraits("models", i)
	if "stances" in sets:
		for i: int in _switch.STANCES.size():
			_switch.show_choice(0, i)
			await _portraits("stances", i)
	if "moves" in sets:
		_switch.show_choice(0, 0)
		for i in MOVES.size():
			await _move("moves", i)
	if "time" in sets:
		for i: int in _switch.MODELS.size():
			await _time(i)
	get_tree().quit()


func _portraits(group: String, index: int) -> void:
	await _place(FACING, 0.0)
	await _save("%s_play_%d" % [group, index], null)
	await _place(FACING, PI)
	await _from("%s_front_%d" % [group, index], Vector3(0, 0.25, 3.4), 0.0)
	await _from("%s_face_%d" % [group, index], Vector3(0.18, 0.72, 0.95), 0.68)
	await _place(FACING, PI * 0.72)
	await _from("%s_turned_%d" % [group, index], Vector3(0, 0.3, 3.2), 0.0)
	await _place(FACING, PI / 2)
	await _from("%s_side_%d" % [group, index], Vector3(0, 0.2, 3.4), 0.0)
	await _place(FACING, 0.0)
	await _from("%s_back_%d" % [group, index], Vector3(0.5, 0.45, 3.0), 0.0)
	await _from("%s_shoulder_%d" % [group, index], Vector3(0.7, 0.75, 1.3), 0.45)
	# Beside the walls and the standing dead
	_player.global_position = Vector3(-4.0, 0.95, -2.4)
	await _place(PI / 2, PI * 0.8, false)
	await _from("%s_props_%d" % [group, index], Vector3(3.6, 0.5, 0.8), 0.35)


func _move(group: String, index: int) -> void:
	await _place(FACING, 0.0)
	_player.set_physics_process(false)
	var animator := _player.get("_anim_player") as AnimationPlayer
	animator.play(MOVES[index][0], 0.0)
	animator.seek(MOVES[index][1], true)
	animator.pause()
	await _save("%s_play_%d" % [group, index], null)
	await _from("%s_back_%d" % [group, index], Vector3(1.4, 0.7, 2.2), 0.0)
	await _from("%s_front_%d" % [group, index], Vector3(1.4, 0.7, -2.2), 0.0)
	_player.set_physics_process(true)


# Median frame time with him and _crowd copies of his model running on the spot in view
func _time(index: int) -> void:
	_switch.show_choice(index, 0)
	await _place(FACING, 0.0)
	var crowd: Array[Node] = []
	var animator := _player.get("_anim_player") as AnimationPlayer
	for i in _crowd:
		var copy := (load((_switch.current_model() as Node3D).scene_file_path) as PackedScene).instantiate() as Node3D
		_room.add_child(copy)
		copy.global_position = Vector3(-2.5 + 1.0 * (i % 6), 0.05, -1.0 - 1.2 * (floori(i / 6.0) % 4))
		var player := AnimationPlayer.new()
		copy.add_child(player)
		player.root_node = NodePath("..")
		player.add_animation_library(&"", animator.get_animation_library(&""))
		player.play(&"run")
		player.seek(0.07 * i, true)
		crowd.append(copy)
	var viewport := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(viewport, true)
	var frame := []
	var cpu := []
	var gpu := []
	for f in 400:
		var start := Time.get_ticks_usec()
		await RenderingServer.frame_post_draw
		if f >= 100:
			frame.append((Time.get_ticks_usec() - start) / 1000.0)
			cpu.append(RenderingServer.viewport_get_measured_render_time_cpu(viewport))
			gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(viewport))
	for list: Array in [frame, cpu, gpu]:
		list.sort()
	print(
		(
			"TIME %s, %d on screen: frame %.2f ms (p95 %.2f), render CPU %.2f ms, GPU %.2f ms, %d primitives"
			% [
				_switch.MODELS[index]["label"],
				_crowd + 1,
				frame[150],
				frame[285],
				cpu[150],
				gpu[150],
				RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)
			]
		)
	)
	await _save("time_%d" % index, null)
	for copy in crowd:
		copy.queue_free()
	await get_tree().process_frame


# Stands him at the spot with the game camera behind `yaw`; he faces `turn` away from it
func _place(yaw: float, turn: float, at_spot := true) -> void:
	_player.velocity = Vector3.ZERO
	if at_spot:
		_player.global_position = SPOT
	_player.set("_cam_yaw", yaw)
	_player.set("_cam_pitch", 0.0)
	_player.rotation.y = yaw + turn
	_player.set("_playing_oneshot", false)
	(_player.get("_anim_player") as AnimationPlayer).play(&"idle", 0.0)
	for i in SETTLE:
		await get_tree().physics_frame


func _from(shot: String, offset: Vector3, aim_height: float) -> void:
	var at := _player.global_position
	_camera.look_at_from_position(at + offset, at + Vector3.UP * aim_height, Vector3.UP)
	await _save(shot, _camera)


func _save(shot: String, camera: Camera3D) -> void:
	var own := _player.get_node("CameraRig/Camera3D") as Camera3D
	(camera if camera else own).current = true
	get_tree().paused = true
	await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(_out.path_join(shot + ".png"))
	get_tree().paused = false
	own.current = true
	print("SAVED ", shot)
