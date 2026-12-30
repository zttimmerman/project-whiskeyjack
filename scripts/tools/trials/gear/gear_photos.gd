extends Node

# Photos and cost of the swappable gear trial (gear.py runs it), in the crypt room under its own lights and the player's
# fill light. One rig stays in the player's place and changes clothes between photos.
#   gear_photos.tscn -- <out dir> <pieces.json> [stand] [move] [close] [bare] [same] [swap] [cost]
# <outfit>_<shot>.png; `today` is the shipped line_soldier. play_* is the game's own camera.

const GearRig := preload("res://scripts/tools/trials/gear/gear_rig.gd")
const HeldProps := preload("res://scripts/combat/HeldProps.gd")
const ROOM := "res://scenes/world/crypt/CryptRoom.tscn"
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
	"bare_chest": ["trousers", "low_boots"],
	"bare_feet": ["tunic", "trousers", "belt"],
	"no_belt_gambeson": ["gambeson", "trousers", "greaves", "bracers"],
	"no_belt_tunic": ["tunic", "trousers", "low_boots"],
	"nothing": [],
}
const CROWD := 24

var _out := ""
var _rules := {}
var _room: Node3D
var _player: CharacterBody3D
var _shipped: Node3D
var _rig: Node3D
var _rig_animator: AnimationPlayer
var _camera := Camera3D.new()


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	_out = args[0]
	_rules = JSON.parse_string(FileAccess.get_file_as_string(args[1]))
	var sets := (
		args.slice(2)
		if args.size() > 2
		else PackedStringArray(["stand", "move", "close", "bare", "same", "swap", "cost"])
	)
	_room = (load(ROOM) as PackedScene).instantiate()
	add_child(_room)
	_player = _room.get_node("Player")
	_player.set_process_input(false)
	var hud := _room.get_node_or_null("CanvasLayer") as CanvasLayer
	if hud:
		hud.visible = false
	for enemy in get_tree().get_nodes_in_group("enemy"):
		enemy.queue_free()
	add_child(_camera)
	_camera.fov = 40.0
	_shipped = _player.get_node("PlayerModel")
	_rig = _new_rig(_player)
	_rig.transform = _shipped.transform
	_rig_animator = _rig.get_child(0).get_node("AnimationPlayer")
	HeldProps.attach(_rig, _player.socket_map, _player.held_props, "GearRig")
	for mesh: VisualInstance3D in _rig.find_children("*", "VisualInstance3D", true, false):
		mesh.layers = LAYERS
	for outfit: String in ["today"] + _rules["outfits"].keys():
		if "stand" in sets:
			_dress(outfit)
			for shot: Array in STAND:
				await _take(outfit, shot)
			await _play(outfit, "idle", 0.0)
		if "close" in sets:
			_dress(outfit)
			for shot: Array in CLOSE:
				await _take(outfit, shot)
		if "move" in sets:
			_dress(outfit)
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
	if "same" in sets:
		await _same()
	if "swap" in sets:
		await _swap()
	if "cost" in sets:
		await _cost()
	get_tree().quit()


# Joining may not change the look: the same shot both ways, for each outfit
func _same() -> void:
	for outfit: String in _rules["outfits"]:
		for joined: bool in [false, true]:
			_rig.joined = joined
			_dress(outfit)
			await _take(
				"same_%s_%s" % [outfit, "joined" if joined else "pieces"], ["front", 0.0, "idle", 0.0, 0.95, 2.9]
			)


func _new_rig(parent: Node) -> Node3D:
	var rig := GearRig.new()
	parent.add_child(rig)
	rig.setup(_rules, LAYERS)
	var animator := AnimationPlayer.new()
	animator.name = "AnimationPlayer"
	rig.get_child(0).add_child(animator)
	animator.root_node = NodePath("..")
	animator.add_animation_library(&"", CLIPS)
	return rig


func _outfit(outfit: String) -> Array:
	return BARE.get(outfit, _rules["outfits"].get(outfit, []))


func _dress(outfit: String) -> void:
	_shipped.visible = outfit == "today"
	_rig.visible = outfit != "today"
	if outfit != "today":
		_rig.wear(_outfit(outfit))


func _hold(clip: String, seconds: float) -> void:
	for animator: AnimationPlayer in [_rig_animator, _shipped.get_node("AnimationPlayer")]:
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


# How long a change of clothes holds the game up, with the meshes already loaded, mid-run
func _swap() -> void:
	_dress("gambeson_greaves")
	_rig_animator.play("run")
	for outfit: String in _rules["outfits"]:
		_rig.wear(_outfit(outfit))
	print("SWAP bones in one order: %s" % _rig.same_bones())
	for joined: bool in [false, true]:
		await _swap_time(joined)


func _swap_time(joined: bool) -> void:
	_rig.joined = joined
	var spent: Array[float] = []
	for i in 200:
		var start := Time.get_ticks_usec()
		_rig.wear(_outfit(_rules["outfits"].keys()[i % 4]))
		spent.append((Time.get_ticks_usec() - start) / 1000.0)
		await get_tree().process_frame
	spent.sort()
	var way := "joined" if joined else "pieces"
	var clip: String = _rig_animator.current_animation
	print("SWAP %s: median %.2f ms, worst %.2f ms, playing %s" % [way, spent[100], spent[199], clip])


# Draw calls, memory and frame time: him alone, then a crowd, one mesh against pieces
func _cost() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	for way: String in ["nobody", "today", "pieces", "joined"]:
		await _place(-PI, "run", 0.2)
		_ways(way)
		for animator: AnimationPlayer in [_rig_animator, _shipped.get_node("AnimationPlayer")]:
			animator.play("run")
		(_player.get_node("CameraRig/Camera3D") as Camera3D).current = true
		await _measure("COST alone, running", way)
	_ways("nobody")
	for turn in 3:
		for way: String in ["today", "pieces", "joined"]:
			var crowd := _make_crowd(way)
			await _measure("COST crowd of %d, round %d" % [CROWD, turn], way)
			for copy: Node in crowd:
				copy.free()
	print("MEMORY today: %s" % _memory([_shipped]))
	_rig.joined = false
	for outfit: String in _rules["outfits"]:
		_dress(outfit)
		print("MEMORY %s: %s" % [outfit, _memory([_rig])])


func _ways(way: String) -> void:
	_rig.joined = way == "joined"
	_dress("gambeson_greaves")
	_shipped.visible = way == "today"
	_rig.visible = way in ["pieces", "joined"]


func _make_crowd(way: String) -> Array[Node]:
	var crowd: Array[Node] = []
	for i in CROWD:
		var copy: Node3D
		var animator: AnimationPlayer
		if way == "today":
			copy = (load("res://assets/meshes/line_soldier.glb") as PackedScene).instantiate()
			_room.add_child(copy)
			animator = AnimationPlayer.new()
			copy.add_child(animator)
			animator.root_node = NodePath("..")
			animator.add_animation_library(&"", CLIPS)
		else:
			copy = _new_rig(_room)
			copy.joined = way == "joined"
			copy.wear(_outfit("gambeson_greaves"))
			animator = copy.get_child(0).get_node("AnimationPlayer")
		copy.global_position = Vector3(-2.5 + 1.0 * (i % 6), 0.05, -0.5 - 1.1 * floori(i / 6.0))
		animator.play(&"run")
		animator.seek(0.07 * i, true)
		crowd.append(copy)
	return crowd


func _measure(label: String, way: String) -> void:
	var viewport := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(viewport, true)
	var frame: Array[float] = []
	var cpu: Array[float] = []
	var gpu: Array[float] = []
	for f in 500:
		var start := Time.get_ticks_usec()
		await RenderingServer.frame_post_draw
		if f >= 150:
			frame.append((Time.get_ticks_usec() - start) / 1000.0)
			cpu.append(RenderingServer.viewport_get_measured_render_time_cpu(viewport))
			gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(viewport))
	for list: Array in [frame, cpu, gpu]:
		list.sort()
	var info := [RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_SHADOW]
	var calls := info.map(
		func(type: int) -> int:
			return RenderingServer.viewport_get_render_info(
				viewport, type, RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME
			)
	)
	print(
		(
			"%s, %s: frame %.2f ms (p95 %.2f), render CPU %.3f ms, GPU %.3f ms, draw calls %d seen + %d shadow"
			% [label, way, frame[175], frame[332], cpu[175], gpu[175], calls[0], calls[1]]
		)
	)


# What its meshes and albedos take, each counted once, and its surfaces
func _memory(roots: Array) -> String:
	var seen := {}
	var textures := 0
	var buffers := 0
	var surfaces := 0
	for root: Node in roots:
		for mesh: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
			if not mesh.skin or mesh.name == "Worn":
				continue  # the sword, and the joined copy: this is what the pieces themselves take
			if mesh.visible:
				surfaces += mesh.mesh.get_surface_count()
			for s in mesh.mesh.get_surface_count():
				var data := RenderingServer.mesh_get_surface(mesh.mesh.get_rid(), s)
				for key: String in ["vertex_data", "attribute_data", "skin_data", "index_data"]:
					buffers += (data.get(key, PackedByteArray()) as PackedByteArray).size()
				var albedo := (mesh.mesh.surface_get_material(s) as BaseMaterial3D).albedo_texture
				if albedo and not seen.has(albedo):
					seen[albedo] = true
					textures += albedo.get_image().get_data().size()
	return (
		"%d surfaces shown, albedos %d KB in %d, mesh buffers %d KB"
		% [surfaces, textures / 1024.0, seen.size(), buffers / 1024.0]
	)
