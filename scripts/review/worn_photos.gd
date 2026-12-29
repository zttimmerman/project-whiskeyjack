extends Node

# Photos of a rigid worn piece (a helmet, a pauldron) on the player in Level 1, for the photo page
# (scripts/review/photo_page.py). Every piece gets the same cameras, light, pose and size.
#   scripts/tools/quiet_godot.sh <godot> --path . --resolution 1280x720 res://scripts/review/worn_photos.tscn \
#       -- --glb <file.glb> --out <existing dir> [--bone Head]
# The GLB is modelled in the bind pose, in the model's axes, with its origin at the bone.

const FOV := 34.0
const LAMP_ENERGY := 1.2
# name: [degrees around him from the front, distance (m), camera height above the piece (m)]
const VIEWS := {
	"front": [0.0, 1.1, 0.05],
	"three_quarter": [40.0, 1.1, 0.15],
	"side": [90.0, 1.1, 0.05],
	"back": [180.0, 1.0, 0.2],
	"rear_quarter": [145.0, 1.1, 0.25],
	"five_metres": [160.0, 5.0, 0.6],
}
# clip: how far through it to stop, from 0 to 1
const POSES := {"run": 0.42, "attack_light": 0.33, "idle_guard": 0.1, "dodge_roll": 0.5}

var _out := ""


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	_out = _arg(args, "--out", "")
	var level: Node3D = load("res://scenes/world/Level1.tscn").instantiate()
	add_child(level)
	await _frames(5)
	var player: Node3D = get_tree().get_first_node_in_group("player")
	var skel: Skeleton3D = player.find_children("*", "Skeleton3D", true, false)[0]
	var hook := _wear(skel, _arg(args, "--glb", ""), _arg(args, "--bone", "Head"))
	if hook == null:
		get_tree().quit(1)
		return
	for layer: CanvasLayer in level.find_children("*", "CanvasLayer", true, false):
		layer.hide()
	for npc: Node3D in level.find_children("VillageElder", "", true, false):
		npc.hide()  # stands in front of two of the cameras
	await _frames(60)  # the game's own camera settles behind him
	player.process_mode = Node.PROCESS_MODE_DISABLED
	var anim: AnimationPlayer = player.find_children("*", "AnimationPlayer", true, false)[0]
	_pose(anim, skel, "idle", 0.0)
	await _save("game_camera")
	var cam := Camera3D.new()
	cam.fov = FOV
	add_child(cam)
	cam.make_current()
	var forward := -player.global_basis.z
	for view: String in VIEWS:
		await _shoot(cam, hook, forward, VIEWS[view], view)
	var lamp := OmniLight3D.new()  # an even light from the camera, to judge the work and not the mood
	lamp.light_energy = LAMP_ENERGY
	lamp.omni_range = 3.0
	cam.add_child(lamp)
	for view: String in ["front", "side", "rear_quarter"]:
		await _shoot(cam, hook, forward, VIEWS[view], "lit_" + view)
	lamp.queue_free()
	for clip: String in POSES:
		_pose(anim, skel, clip, POSES[clip])
		await _shoot(cam, hook, forward, VIEWS["rear_quarter"], "pose_" + clip)
	get_tree().quit()


func _wear(skel: Skeleton3D, path: String, bone: String) -> BoneAttachment3D:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(path, state) != OK or skel.find_bone(bone) < 0:
		push_error("worn_photos: can't load %s on bone %s" % [path, bone])
		return null
	var hook := BoneAttachment3D.new()
	skel.add_child(hook)
	hook.bone_name = bone
	var piece := doc.generate_scene(state) as Node3D
	hook.add_child(piece)
	piece.transform = Transform3D(skel.get_bone_global_rest(skel.find_bone(bone)).basis.inverse(), Vector3.ZERO)
	for part: MeshInstance3D in piece.find_children("*", "MeshInstance3D", true, false):
		part.layers = 3  # the player's own fill light reaches it, as it does the rest of him
		for i in part.mesh.get_surface_count():
			(part.mesh.surface_get_material(i) as StandardMaterial3D).metallic_specular = 0.0
	return hook


func _pose(anim: AnimationPlayer, skel: Skeleton3D, clip: String, share: float) -> void:
	anim.play(clip, 0.0)
	anim.seek(anim.get_animation(clip).length * share, true)
	anim.pause()
	skel.force_update_all_bone_transforms()


func _shoot(cam: Camera3D, hook: Node3D, forward: Vector3, view: Array, shot: String) -> void:
	await _frames(2)
	var at := hook.global_position + Vector3(0, 0.12, 0)
	cam.global_position = at + forward.rotated(Vector3.UP, deg_to_rad(view[0])) * view[1] + Vector3(0, view[2], 0)
	cam.look_at(at)
	await _frames(3)
	await _save(shot)


func _arg(args: PackedStringArray, flag: String, fallback: String) -> String:
	var i := args.find(flag)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _frames(n: int) -> void:
	for i in n:
		await get_tree().process_frame


func _save(shot: String) -> void:
	await RenderingServer.frame_post_draw
	var path := _out.path_join(shot + ".png")
	if get_viewport().get_texture().get_image().save_png(path) != OK:
		push_error("worn_photos: can't write " + path)
