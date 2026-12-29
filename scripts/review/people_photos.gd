extends Node

# Shared-body characters side by side, at the same cameras, before any of them has a scene in the game. Windowed:
#   scripts/tools/quiet_godot.sh <godot> --path . --resolution 1280x720 res://scripts/review/people_photos.tscn \
#       -- <out dir> <mesh id>:<animation library> ...
# such as line_soldier:player keeper_idrenna:keeper. In the crypt room, under its own lights, each playing
# `idle`, at the height in their brief.
# Refuses (exit 1) when a mesh is older than its brief or Godot hasn't imported it.
# Writes one sheet per shot, everyone in the order given: face, face_turned, face_side, body, body_side, body_back, and
# play and talk (the game's own camera: across the room, and at the distance they're spoken to). Also line_up.png,
# everyone together in one row, eight to a photo.

const ROOM := "res://scenes/world/crypt/CryptRoom.tscn"
const SPOT := Vector3(0, 0, 1.5)  # on the floor
const ACROSS := 4.0
const TALK_DISTANCE := 1.7
const SETTLE := 30
const IN_A_ROW := 8  # the line-up
const APART := 0.72
const LINE_UP_SPOT := Vector3(0, 0, 0.2)
const LINE_UP_DISTANCE := 4.4
const LINE_UP_FOV := 48.0
const TILE := Vector2i(480, 640)
# [name, their turn away from the camera, the camera's distance]; the face shots look at the head, wherever it's carried
const SHOTS := [
	["face", 0.0, 0.85],
	["face_turned", 0.7, 0.85],
	["face_side", PI / 2, 0.85],
	["body", 0.0, 3.4],
	["body_side", PI / 2, 3.4],
	["body_back", PI, 3.4],
]

var _out := ""
var _camera := Camera3D.new()
var _tiles := {}


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	_out = args[0]
	for person in args.slice(1):
		var stale := _stale(person.split(":")[0])
		if stale:
			push_error("people_photos: STALE, no photos taken: %s" % stale)
			get_tree().quit(1)
			return
	DirAccess.make_dir_recursive_absolute(_out)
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
	await _line_up(args.slice(1), room, player)
	for shot: String in _tiles:
		_sheet(shot)
	get_tree().quit()


# How big they're shown: their brief's height over their body's own
func _size(id: String) -> float:
	var manifest: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/manifests/%s.json" % id))
	return manifest["stages"]["clean"]["params"]["shown_at_scale"]


# Why photos of this mesh would show something older than its brief ("" when they wouldn't)
func _stale(id: String) -> String:
	var mesh := "res://assets/meshes/%s.glb" % id
	var rebuild := "; run python3 scripts/pipeline.py %s --stage all" % id
	var manifest: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://assets/manifests/%s.json" % id))
	if not (manifest is Dictionary and FileAccess.file_exists(mesh)):
		return "%s has never been built%s" % [id, rebuild]
	var clean: Dictionary = manifest["stages"].get("clean", {})
	for file: Dictionary in clean.get("inputs", []) + clean.get("outputs", []):
		var path: String = file["path"]
		if path.ends_with(".yaml") or path.ends_with(id + ".glb"):
			if FileAccess.get_sha256("res://" + path) != file["sha256"]:
				return "%s changed since the mesh was built%s" % [path, rebuild]
	var settings := ConfigFile.new()
	settings.load(mesh + ".import")
	var imported := String(settings.get_value("remap", "path", "")).get_basename() + ".md5"
	if not FileAccess.get_file_as_string(imported).contains(FileAccess.get_md5(mesh)):
		return "Godot hasn't imported the latest %s%s" % [mesh, rebuild]
	return ""


func _stand(person: PackedStringArray, room: Node, spot: Vector3) -> Node3D:
	var model := (load("res://assets/meshes/%s.glb" % person[0]) as PackedScene).instantiate() as Node3D
	var animator := AnimationPlayer.new()
	model.add_child(animator)
	animator.root_node = NodePath("..")
	animator.add_animation_library("", load("res://data/animations/%s_library.tres" % person[1]))
	room.add_child(model)
	model.scale = Vector3.ONE * _size(person[0])
	model.global_position = spot
	animator.play("idle")
	return model


func _line_up(people: PackedStringArray, room: Node, player: CharacterBody3D) -> void:
	player.visible = false
	player.global_position = SPOT + Vector3(0, 0.9, 6)
	_camera.fov = LINE_UP_FOV
	for first in range(0, people.size(), IN_A_ROW):
		var row := people.slice(first, first + IN_A_ROW)
		var models: Array[Node3D] = []
		for i in row.size():
			models.append(
				_stand(row[i].split(":"), room, LINE_UP_SPOT + Vector3((i - (row.size() - 1) / 2.0) * APART, 0, 0))
			)
		var target := LINE_UP_SPOT + Vector3(0, 0.95, 0)
		_camera.look_at_from_position(target + Vector3(0, 0, LINE_UP_DISTANCE), target, Vector3.UP)
		_camera.current = true
		await _settle()
		get_viewport().get_texture().get_image().save_png(
			_out.path_join("line_up%s.png" % ("" if first == 0 else "_%d" % (first / IN_A_ROW + 1)))
		)
		for model in models:
			model.free()


func _photograph(person: PackedStringArray, room: Node, player: CharacterBody3D) -> void:
	var model := _stand(person, room, SPOT)
	var skeleton := model.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	var head := skeleton.find_bone("Head")
	var height := 1.8 * model.scale.y
	player.visible = false
	player.global_position = SPOT + Vector3(0, 0.9, 6)
	for shot: Array in SHOTS:
		model.rotation.y = shot[1]
		var target := SPOT + Vector3(0, height / 2, 0)
		if shot[0].begins_with("face"):
			target = skeleton.global_transform * skeleton.get_bone_global_pose(head).origin + Vector3(0, 0.08, 0)
		var eye := target + Vector3(0, 0.05 if shot[2] < 1.0 else 0.35, shot[2])
		_camera.look_at_from_position(eye, target, Vector3.UP)
		await _take(shot[0], _camera)
	player.visible = true
	model.rotation.y = 0.0
	for shot: Array in [["play", ACROSS], ["talk", TALK_DISTANCE]]:
		player.global_position = SPOT + Vector3(0, 0.9, shot[1])
		player.velocity = Vector3.ZERO
		player.rotation.y = 0.0
		player.set("_cam_yaw", 0.0)
		player.set("_cam_pitch", 0.0)
		await _take(shot[0], player.get_node("CameraRig/Camera3D") as Camera3D)
	model.free()


func _settle() -> void:
	for i in SETTLE:
		await get_tree().physics_frame
	await RenderingServer.frame_post_draw


func _take(shot: String, camera: Camera3D) -> void:
	camera.current = true
	await _settle()
	var image := get_viewport().get_texture().get_image()
	var width := mini(image.get_width(), roundi(image.get_height() * float(TILE.x) / TILE.y))
	image = image.get_region(Rect2i(roundi((image.get_width() - width) / 2.0), 0, width, image.get_height()))
	image.resize(TILE.x, TILE.y, Image.INTERPOLATE_LANCZOS)
	_tiles.get_or_add(shot, []).append(image)


func _sheet(shot: String) -> void:
	var images: Array = _tiles[shot]
	var sheet := Image.create(TILE.x * images.size(), TILE.y, false, images[0].get_format())
	for i in images.size():
		sheet.blit_rect(images[i], Rect2i(Vector2i.ZERO, TILE), Vector2i(TILE.x * i, 0))
	sheet.save_png(_out.path_join(shot + ".png"))
	print("SAVED ", shot)
