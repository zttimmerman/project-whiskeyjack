extends Node

# Review photos of an NPC beside the player. Windowed (headless can't render):
#   scripts/tools/quiet_godot.sh <godot> --path . --resolution 1280x720 \
#       res://scripts/review/npc_photos.tscn -- <out dir>
# In the crypt room, under its own lights: both of them front, side and back, then the NPC alone, her face and head.
# Then her walk, side and front, stopped where the back heel lifts.
# In Level 1's start room, with the game's camera: from where the player starts, at talking distance, and mid-talk.
# Every run uses the same cameras, so two versions of a character can be compared shot for shot.

const NPC_SCENE := "res://scenes/npcs/NPC.tscn"
const ROOM := "res://scenes/world/crypt/CryptRoom.tscn"
const LEVEL := "res://scenes/world/Level1.tscn"
const SPOT := Vector3(0, 0, 1.5)  # on the floor
const APART := 0.55
const TALK_DISTANCE := 1.7
const SETTLE := 30
const HEAD := 1.62  # her eyes, above the floor
# [name, her turn away from the camera, the camera's place from the spot, height it looks at]
const PAIR := [["pair_front", 0.0], ["pair_side", PI / 2], ["pair_back", PI]]
const ALONE := [
	["front", 0.0, Vector3(0, 1.2, 3.0), 0.92],
	["turned", 0.7, Vector3(0, 1.25, 3.0), 0.92],
	["side", PI / 2, Vector3(0, 1.2, 3.0), 0.92],
	["back", PI, Vector3(0, 1.3, 3.0), 0.92],
	["face", 0.0, Vector3(0.0, 1.66, 0.85), HEAD],
	["face_turned", 0.65, Vector3(0.0, 1.66, 0.85), HEAD],
	["arms", 0.0, Vector3(0.0, 1.45, 0.95), 1.24],
	["arms_left", 0.7, Vector3(0.0, 1.45, 0.95), 1.24],
	["arms_right", -0.7, Vector3(0.0, 1.45, 0.95), 1.24],
	["shoulders_back", PI - 0.5, Vector3(0, 1.75, 1.3), 1.42],
]
const WALK := [["walk_side", PI / 2], ["walk_front", 0.0]]
const WALK_MOMENT := 0.5  # share of the clip

var _out := ""
var _camera := Camera3D.new()


func _ready() -> void:
	_out = OS.get_cmdline_user_args()[0]
	DirAccess.make_dir_recursive_absolute(_out)
	add_child(_camera)
	_camera.fov = 40.0
	await _in_the_room()
	await _in_the_level()
	get_tree().quit()


func _in_the_room() -> void:
	var room := (load(ROOM) as PackedScene).instantiate()
	add_child(room)
	var player := _quiet(room)
	var npc := (load(NPC_SCENE) as PackedScene).instantiate() as Node3D
	room.add_child(npc)
	var model := npc.get_node("Model") as Node3D
	model.rotation.y = 0.0  # facing the camera; her scene turns her towards the level's start
	player.set_physics_process(false)
	for shot: Array in PAIR:
		var side := Vector3(APART, 0, 0)
		npc.global_position = SPOT + side - Vector3(0, model.position.y, 0)
		player.global_position = SPOT - side + Vector3(0, 0.9, 0)
		npc.rotation.y = shot[1]
		player.rotation.y = shot[1] + PI
		await _from(shot[0], SPOT + Vector3(0, 1.25, 3.4), SPOT + Vector3(0, 0.92, 0))
	player.global_position = SPOT + Vector3(0, 0.9, 6)
	player.visible = false
	npc.global_position = SPOT - Vector3(0, model.position.y, 0)
	for shot: Array in ALONE:
		npc.rotation.y = shot[1]
		await _from(shot[0], SPOT + shot[2], SPOT + Vector3(0, shot[3], 0))
	await _walking(npc)
	room.free()


func _walking(npc: Node3D) -> void:
	var clips := npc.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
	if not clips.has_animation("walk"):
		return
	clips.play("walk", 0.0)
	clips.speed_scale = 0.0
	clips.seek(clips.current_animation_length * WALK_MOMENT, true)
	for shot: Array in WALK:
		npc.rotation.y = shot[1]
		await _from(shot[0], SPOT + Vector3(0, 1.2, 3.0), SPOT + Vector3(0, 0.92, 0))


func _in_the_level() -> void:
	var level := (load(LEVEL) as PackedScene).instantiate()
	add_child(level)
	var player := _quiet(level)
	var npc := level.get_node("VillageElder") as Node3D
	var start := player.global_position
	await _look_at_her("level_start", player, npc, start)
	var away := (start - npc.global_position) * Vector3(1, 0, 1)
	var close := npc.global_position + away.normalized() * TALK_DISTANCE
	await _look_at_her("level_talk", player, npc, Vector3(close.x, start.y, close.z))
	npc.call("interact")
	(level.get_node("CanvasLayer") as CanvasLayer).visible = true
	await get_tree().create_timer(2.0, true, false, true).timeout  # the line types out while the tree is paused
	await _save("level_dialogue", null)
	get_tree().paused = false


func _look_at_her(shot: String, player: CharacterBody3D, npc: Node3D, at: Vector3) -> void:
	var to := npc.global_position - at
	player.global_position = at
	player.velocity = Vector3.ZERO
	player.rotation.y = atan2(-to.x, -to.z)
	player.set("_cam_yaw", player.rotation.y)
	player.set("_cam_pitch", 0.0)
	for i in SETTLE * 2:
		await get_tree().physics_frame
	await _save(shot, null)


# No enemies, no HUD, and no mouse on the player's camera
func _quiet(world: Node) -> CharacterBody3D:
	var player := world.get_node("Player") as CharacterBody3D
	player.set_process_input(false)
	var hud := world.get_node_or_null("CanvasLayer") as CanvasLayer
	if hud:
		hud.visible = false
	for enemy in get_tree().get_nodes_in_group("enemy"):
		enemy.queue_free()
	return player


func _from(shot: String, eye: Vector3, target: Vector3) -> void:
	_camera.look_at_from_position(eye, target, Vector3.UP)
	for i in SETTLE:
		await get_tree().physics_frame
	await _save(shot, _camera)


func _save(shot: String, camera: Camera3D) -> void:
	var player := get_tree().get_first_node_in_group("player")
	(camera if camera else player.get_node("CameraRig/Camera3D") as Camera3D).current = true
	await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(_out.path_join(shot + ".png"))
	print("SAVED ", shot)
