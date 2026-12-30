extends Node

# The hair pilot's photos (pilot.py runs it): <out>/<way>/<shot>_<who>.png, every way at the same cameras in
# the crypt room, under its own lights, and what each way costs to draw.
#   quiet_godot.sh <godot> --path . --resolution 1280x960 \
#       res://scripts/tools/trials/hair/hair_photos.tscn -- <out dir> <way>_<who> ...

const ROOM := "res://scenes/world/crypt/CryptRoom.tscn"
const SPOT := Vector3(0, 0, 1.5)
const SETTLE := 24
const HEIGHT := {"man": 1.94 / 1.81, "woman": 1.65 / 1.767}  # the briefs' heights over the bodies' own
const LIBRARY := {"man": "villager_man", "woman": "villager_woman"}
# [name, their turn away from the camera, clip, how far into it, the camera's distance]; all look at the head
const SHOTS := [
	["face", 0.0, "idle", 0.0, 0.62],
	["turned", 0.75, "idle", 0.0, 0.62],
	["back", PI - 0.5, "idle", 0.0, 0.62],
	["run", 0.9, "run", 0.35, 0.95],
	["run_back", PI - 0.7, "run", 0.8, 0.95],
	["idle", -0.6, "idle", 0.5, 0.95],
]

const MARK := """
shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled;
uniform sampler2D hair : filter_nearest;
uniform sampler2D albedo;
uniform bool cut;
void fragment() {
	if (cut && texture(albedo, UV).a < 0.5) {
		discard;
	}
	ALBEDO = texture(hair, UV).r > 0.5 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0);
}
"""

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
		await _photograph(person, room, player)
	get_tree().quit()


func _stand(id: String, who: String, room: Node) -> Node3D:
	var model := (load("res://assets/meshes/trial_hair_%s.glb" % id) as PackedScene).instantiate() as Node3D
	var animator := AnimationPlayer.new()
	animator.name = "Animator"
	model.add_child(animator)
	animator.root_node = NodePath("..")
	animator.add_animation_library("", load("res://data/animations/%s_library.tres" % LIBRARY[who]))
	animator.add_animation_library("player", load("res://data/animations/player_library.tres"))
	room.add_child(model)
	model.scale = Vector3.ONE * HEIGHT[who]
	model.global_position = SPOT
	return model


func _photograph(id: String, room: Node, player: CharacterBody3D) -> void:
	var parts := id.split("_")
	var who := parts[1]
	var folder := _out.path_join(parts[0])
	var hooded := parts.size() > 2
	DirAccess.make_dir_recursive_absolute(folder)
	var model := _stand(id, who, room)
	var animator := model.get_node("Animator") as AnimationPlayer
	var skeleton := model.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	var head := skeleton.find_bone("Head")
	var mesh := model.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
	player.visible = false
	player.global_position = SPOT + Vector3(0, 0.9, 6)
	for shot: Array in SHOTS:
		if hooded and shot[0] not in ["face", "turned"]:
			continue
		model.rotation.y = shot[1]
		var clip: String = "player/run" if shot[2] == "run" else "idle"
		animator.play(clip, 0.0)
		animator.seek(animator.get_animation(clip).length * float(shot[3]), true)
		animator.speed_scale = 0.0
		await get_tree().process_frame
		var target := (
			skeleton.global_transform * skeleton.get_bone_global_pose(head).origin + Vector3(0, 0.09 * model.scale.y, 0)
		)
		_camera.look_at_from_position(target + Vector3(0, 0.04, shot[4]), target, Vector3.UP)
		await _take(folder.path_join(("hood_" if hooded else "") + "%s_%s.png" % [shot[0], who]), _camera, 0.75)
	if not hooded:
		player.visible = true
		model.rotation.y = 0.0
		animator.speed_scale = 0.0
		for shot: Array in [["play", 4.0], ["talk", 1.7]]:
			player.global_position = SPOT + Vector3(0, 0.9, shot[1])
			player.velocity = Vector3.ZERO
			player.rotation.y = 0.0
			player.set("_cam_yaw", 0.0)
			player.set("_cam_pitch", 0.0)
			await _take(
				folder.path_join("%s_%s.png" % [shot[0], who]), player.get_node("CameraRig/Camera3D") as Camera3D, 1.0
			)
			_crop(folder.path_join("%s_%s.png" % [shot[0], who]), skeleton, head, player)
			if shot[0] == "talk":
				await _speckle(id, "%s_talk_%s.png" % [parts[0], who], mesh, player)
				if parts[0] in ["pack", "locks", "broad", "broad2"]:  # how much is only missing anti-aliasing
					get_viewport().msaa_3d = Viewport.MSAA_4X
					var smooth := _out.path_join("msaa/talk_%s_%s.png" % [parts[0], who])
					DirAccess.make_dir_recursive_absolute(smooth.get_base_dir())
					await _take(smooth, player.get_node("CameraRig/Camera3D") as Camera3D, 1.0)
					_crop(smooth, skeleton, head, player)
					await _speckle(id, "msaa_" + smooth.get_file(), mesh, player)
					get_viewport().msaa_3d = Viewport.MSAA_DISABLED
				_pixel(skeleton, head, player)
		await _cost(id, mesh)
	model.free()


# Beside the whole frame, the same pixels round their head three times as large: <shot>_near
func _crop(path: String, skeleton: Skeleton3D, head: int, player: Node) -> void:
	var camera := player.get_node("CameraRig/Camera3D") as Camera3D
	var at := camera.unproject_position(skeleton.global_transform * skeleton.get_bone_global_pose(head).origin)
	var image := Image.load_from_file(path)
	var scale := float(image.get_width()) / get_viewport().get_visible_rect().size.x
	var size := Vector2i(240, 240)
	var corner := Vector2i(at * scale - Vector2(size) / 2.0) - Vector2i(0, 40)
	image = image.get_region(Rect2i(corner.clamp(Vector2i.ZERO, image.get_size() - size), size))
	image.resize(960, 960, Image.INTERPOLATE_NEAREST)
	image.save_png(path.replace(".png", "_near.png"))


# The same photo with the hair green and the rest of them red, for speckle.py: <out>/meshes/marked/<name>
func _speckle(id: String, file: String, mesh: MeshInstance3D, player: Node) -> void:
	var marked := _out.path_join("meshes/marked")
	DirAccess.make_dir_recursive_absolute(marked)
	var where := ImageTexture.create_from_image(Image.load_from_file(_out.path_join("meshes/%s/hair.png" % id)))
	for i in mesh.mesh.get_surface_count():
		var material := ShaderMaterial.new()
		material.shader = Shader.new()
		material.shader.code = MARK
		material.set_shader_parameter("hair", where)
		material.set_shader_parameter("albedo", (mesh.mesh.surface_get_material(i) as BaseMaterial3D).albedo_texture)
		material.set_shader_parameter("cut", i > 0)
		mesh.set_surface_override_material(i, material)
	await _take(marked.path_join(file), player.get_node("CameraRig/Camera3D") as Camera3D, 1.0)
	for i in mesh.mesh.get_surface_count():
		mesh.set_surface_override_material(i, null)


# How much of the head, in its own metres, one pixel covers at this camera
func _pixel(skeleton: Skeleton3D, head: int, player: Node) -> void:
	var camera := player.get_node("CameraRig/Camera3D") as Camera3D
	var at := skeleton.global_transform * skeleton.get_bone_global_pose(head).origin
	var side := camera.global_basis.x * 0.1
	var pixels := camera.unproject_position(at + side).distance_to(camera.unproject_position(at - side))
	print("PIXEL %.2f mm at the talk camera" % (200.0 / pixels / skeleton.global_basis.get_scale().y))


# What it takes to draw them: surfaces, draw calls and triangles with and without them, and their texture's memory
func _cost(id: String, mesh: MeshInstance3D) -> void:
	var before := _drawn()
	mesh.visible = false
	for i in 3:
		await RenderingServer.frame_post_draw
	var without := _drawn()
	mesh.visible = true
	var kinds := []
	var bytes := 0
	for i in mesh.mesh.get_surface_count():
		var material := mesh.mesh.surface_get_material(i) as BaseMaterial3D
		kinds.append("%d:%s" % [roundi(mesh.mesh.surface_get_array_index_len(i) / 3.0), material.transparency])
		bytes = maxi(bytes, material.albedo_texture.get_image().get_data_size())
	print(
		(
			"COST %s surfaces (triangles:transparency) %s draw calls %d texture %d KB"
			% [id, kinds, before - without, floori(bytes / 1024.0)]
		)
	)


func _drawn() -> int:
	return RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)


func _take(path: String, camera: Camera3D, shape: float) -> void:
	camera.current = true
	for i in SETTLE:
		await get_tree().physics_frame
	await RenderingServer.frame_post_draw
	var image := get_viewport().get_texture().get_image()
	var width := mini(image.get_width(), roundi(image.get_height() * shape)) if shape < 1.0 else image.get_width()
	image = image.get_region(Rect2i(roundi((image.get_width() - width) / 2.0), 0, width, image.get_height()))
	image.save_png(path)
