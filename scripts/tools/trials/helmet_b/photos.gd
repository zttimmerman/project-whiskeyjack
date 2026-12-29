extends Node

# Helmet trial: photos of the helmet on the player in the crypt room, under its lights, bound to his Head bone:
#   scripts/tools/quiet_godot.sh <godot> --path . --resolution 1280x720 \
#       res://scripts/tools/trials/helmet_b/photos.tscn -- <out dir>
# head_* are close views, play_* the gameplay camera, clip_* the worst moments of the clips from behind.

const COMPARE := "res://scenes/world/trials/PlayerCompare.tscn"
const HELMET := "res://assets/trials/helmet_b/helmet.glb"
const SPOT := Vector3(0, 0.95, 1.5)
const HEAD_VIEWS := {
	"front": Vector3(0, 0.05, -1),
	"back": Vector3(0, 0.12, 1),
	"side": Vector3(1, 0.05, 0),
	"three_quarter": Vector3(0.7, 0.15, -0.75),
	"back_quarter": Vector3(-0.6, 0.25, 0.8)
}
const MOMENTS := [["run", 0.25], ["attack_light", 0.3], ["attack_heavy", 0.0], ["dodge_roll", 0.3], ["idle_guard", 0.5]]

var _player: CharacterBody3D
var _camera := Camera3D.new()
var _out := ""


func _ready() -> void:
	_out = OS.get_cmdline_user_args()[0]
	var room := (load(COMPARE) as PackedScene).instantiate()
	add_child(room)
	_player = room.get_node("Player")
	_player.set_process_input(false)
	room.get_node("ModelSwitch/Overlay").visible = false
	var hud := room.get_node_or_null("CanvasLayer")
	if hud:
		hud.visible = false
	for enemy in get_tree().get_nodes_in_group("enemy"):
		enemy.queue_free()
	add_child(_camera)
	_camera.fov = 30.0
	var model: Node3D = room.get_node("ModelSwitch").current_model()
	_wear(model)
	_player.global_position = SPOT
	_player.set("_cam_yaw", 0.0)
	_player.rotation.y = 0.0
	await _physics(30)
	await _save("play_idle", _player.get_node("CameraRig/Camera3D"))
	for view: String in HEAD_VIEWS:
		await _head("head_" + view, HEAD_VIEWS[view], 1.15)
	_camera.look_at_from_position(SPOT + Vector3(1.6, 0.5, -3.4), SPOT + Vector3(0, 0.05, 0))
	await _save("body_front", _camera)
	_player.set_physics_process(false)
	var animator := _player.get("_anim_player") as AnimationPlayer
	for moment: Array in MOMENTS:
		animator.play(moment[0], 0.0)
		animator.seek(moment[1], true)
		animator.pause()
		await _physics(2)
		await _save("play_" + moment[0], _player.get_node("CameraRig/Camera3D"))
		await _head("clip_%s_back" % moment[0], HEAD_VIEWS["back"], 1.3)
		await _head("clip_%s_front" % moment[0], HEAD_VIEWS["three_quarter"], 1.3)
	get_tree().quit()


func _wear(model: Node3D) -> void:
	var skeleton := model.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	var skin := (skeleton.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).skin
	var bind := Transform3D.IDENTITY
	for i in skin.get_bind_count():
		if skin.get_bind_name(i) == &"Head" or skin.get_bind_bone(i) == skeleton.find_bone("Head"):
			bind = skin.get_bind_pose(i)
	var socket := BoneAttachment3D.new()
	socket.name = "Helmet"
	skeleton.add_child(socket)
	socket.bone_name = "Head"
	var helmet := (load(HELMET) as PackedScene).instantiate() as Node3D
	socket.add_child(helmet)
	# The helmet is modelled in the bind pose, its origin on the Head joint
	helmet.transform = bind * Transform3D(Basis.IDENTITY, bind.affine_inverse().origin)
	for mesh: MeshInstance3D in helmet.find_children("*", "MeshInstance3D", true, false):
		mesh.layers |= 2  # the player's fill light, as Player.gd does for his own meshes
		var material := mesh.mesh.surface_get_material(0) as StandardMaterial3D
		print(
			(
				"HELMET %d triangles, texture %s, specular %.2f, metallic %.2f"
				% [
					mesh.mesh.get_faces().size() / 3.0,
					material.albedo_texture.get_size(),
					material.metallic_specular,
					material.metallic
				]
			)
		)


func _head(shot: String, direction: Vector3, distance: float) -> void:
	var skeleton := _player.find_children("Helmet", "BoneAttachment3D", true, false)[0] as Node3D
	var at := skeleton.global_position + Vector3.UP * 0.1
	_camera.look_at_from_position(at + direction.normalized() * distance, at)
	await _save(shot, _camera)


func _physics(frames: int) -> void:
	for i in frames:
		await get_tree().physics_frame


func _save(shot: String, camera: Camera3D) -> void:
	camera.current = true
	await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(_out.path_join(shot + ".png"))
	print("SAVED ", shot)
