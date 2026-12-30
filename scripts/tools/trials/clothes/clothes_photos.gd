extends Node

# Photos of trial clothes (people.py runs it): <out>/<name>/<shot>.png, everybody at the same cameras in the crypt room,
# under its own lights.
#   quiet_godot.sh <godot> --path . --resolution 1280x960 \
#       res://scripts/tools/trials/clothes/clothes_photos.tscn -- <out dir> <name>:<library>:<scale> ...
# `talk` and `play` are the game's own camera; `talk_near` and `play_near` its pixels, three times as large.

const ROOM := "res://scenes/world/crypt/CryptRoom.tscn"
const SPOT := Vector3(0, 0, 1.5)
const SETTLE := 24
const BODY := Vector2(0.95, 2.9)  # what the camera looks at, in metres above the floor, and from how far
const NECK := Vector2(1.45, 0.85)
# [name, their turn away from the camera, clip, how far into it, BODY or NECK]
const SHOTS := [
	["front", 0.0, "idle", 0.0, BODY],
	["turned", 0.7, "idle", 0.0, BODY],
	["side", PI / 2, "idle", 0.0, BODY],
	["far_side", -PI / 2, "idle", 0.0, BODY],
	["back", PI, "idle", 0.0, BODY],
	["neck", 0.0, "idle", 0.0, NECK],
	["neck_turned", 0.8, "idle", 0.0, NECK],
	["neck_back", PI - 0.4, "idle", 0.0, NECK],
	["neck_walk", -0.5, "walk", 0.25, NECK],
	["walk", 0.5, "walk", 0.25, BODY],
	["walk_side", PI / 2, "walk", 0.5, BODY],
	["walk_far_side", -PI / 2, "walk", 0.5, BODY],
	["walk_back", PI - 0.4, "walk", 0.0, BODY],
]

var _out := ""
var _camera := Camera3D.new()


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	_out = args[0]
	add_child(_camera)
	_camera.fov = 40.0
	var room := (load(ROOM) as PackedScene).instantiate()
	add_child(room)
	var player := room.get_node("Player") as CharacterBody3D
	player.set_process_input(false)
	var hud := room.get_node_or_null("CanvasLayer") as CanvasLayer
	if hud:
		hud.visible = false
	for enemy in get_tree().get_nodes_in_group("enemy"):
		enemy.queue_free()
	for person in args.slice(1):
		await _photograph(person.split(":"), room, player)
	get_tree().quit()


func _photograph(person: PackedStringArray, room: Node, player: CharacterBody3D) -> void:
	var folder := _out.path_join(person[0])
	DirAccess.make_dir_recursive_absolute(folder)
	var model := (load("res://assets/meshes/trial_clothes_%s.glb" % person[0]) as PackedScene).instantiate() as Node3D
	var animator := AnimationPlayer.new()
	model.add_child(animator)
	animator.root_node = NodePath("..")
	animator.add_animation_library("", load("res://data/animations/%s.tres" % person[1]))
	room.add_child(model)
	model.scale = Vector3.ONE * float(person[2])
	model.global_position = SPOT
	player.visible = false
	player.global_position = SPOT + Vector3(0, 0.9, 6)
	for shot: Array in SHOTS:
		model.rotation.y = shot[1]
		_hold(animator, shot[2], shot[3])
		var view: Vector2 = shot[4]
		var target := SPOT + Vector3(0, view.x * model.scale.y, 0)
		_camera.look_at_from_position(target + Vector3(0, 0.15, view.y), target, Vector3.UP)
		await _take(folder.path_join(shot[0] + ".png"), _camera, 0.75)
	player.visible = true
	_hold(animator, "idle", 0.0)
	for shot: Array in [["talk", 1.7, 0.0], ["talk_back", 1.7, PI], ["play", 4.0, 0.0]]:
		model.rotation.y = shot[2]
		player.global_position = SPOT + Vector3(0, 0.9, shot[1])
		player.velocity = Vector3.ZERO
		player.rotation.y = 0.0
		player.set("_cam_yaw", 0.0)
		player.set("_cam_pitch", 0.0)
		var camera := player.get_node("CameraRig/Camera3D") as Camera3D
		var path := folder.path_join(shot[0] + ".png")
		await _take(path, camera, 0.0)
		_near(path, camera, SPOT + Vector3(0, 1.25 * model.scale.y, 0))
	model.free()


func _hold(animator: AnimationPlayer, clip: String, share: float) -> void:
	animator.play(clip, 0.0)
	animator.seek(animator.get_animation(clip).length * share, true)
	animator.speed_scale = 0.0


# The game's own pixels round their chest, three times as large
func _near(path: String, camera: Camera3D, target: Vector3) -> void:
	var image := Image.load_from_file(path)
	var scale := float(image.get_width()) / get_viewport().get_visible_rect().size.x
	var size := Vector2i(270, 360)
	var corner := Vector2i(camera.unproject_position(target) * scale - Vector2(size) * 0.5)
	image = image.get_region(Rect2i(corner.clamp(Vector2i.ZERO, image.get_size() - size), size))
	image.resize(size.x * 3, size.y * 3, Image.INTERPOLATE_NEAREST)
	image.save_png(path.replace(".png", "_near.png"))


# `shape` is the photo's width over its height, or 0 for the whole frame
func _take(path: String, camera: Camera3D, shape: float) -> void:
	camera.current = true
	for i in SETTLE:
		await get_tree().physics_frame
	await RenderingServer.frame_post_draw
	var image := get_viewport().get_texture().get_image()
	if shape > 0.0:
		var width := mini(image.get_width(), roundi(image.get_height() * shape))
		image = image.get_region(Rect2i(roundi((image.get_width() - width) / 2.0), 0, width, image.get_height()))
	image.save_png(path)
