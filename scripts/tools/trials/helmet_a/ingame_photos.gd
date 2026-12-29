extends Node

# Photos of the trial helm on the player in Level 1, and the head's real motion in his clips. Review only:
#   scripts/tools/quiet_godot.sh <godot> --path . --resolution 1280x720 \
#       res://scripts/tools/trials/helmet_a/ingame_photos.tscn -- --out <dir>

const HELM := "res://assets/trials/helmet_a/helmet.glb"

const SAMPLES := 12

var _out := ""


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	_out = args[args.find("--out") + 1]
	var level: Node3D = load("res://scenes/world/Level1.tscn").instantiate()
	add_child(level)
	await _frames(5)
	var player: Node3D = get_tree().get_first_node_in_group("player")
	var skel: Skeleton3D = player.find_children("*", "Skeleton3D", true, false)[0]
	var head := skel.find_bone("Head")
	var hook := BoneAttachment3D.new()
	skel.add_child(hook)
	hook.bone_name = "Head"
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	doc.append_from_file(ProjectSettings.globalize_path(HELM), state)
	var helm: Node3D = doc.generate_scene(state)
	hook.add_child(helm)
	# The GLB is modelled in the bind pose, in the model's axes, with its origin at the Head bone.
	helm.transform = Transform3D(skel.get_bone_global_rest(head).basis.inverse(), Vector3.ZERO)
	for mi: MeshInstance3D in helm.find_children("*", "MeshInstance3D", true, false):
		mi.layers = 3  # the player's own fill light reaches it, as it does the rest of him
		var mat: StandardMaterial3D = mi.mesh.surface_get_material(0)
		mat.metallic_specular = 0.0

	_dump_motion(player, skel, helm)
	await _frames(60)
	await _save("level1_player_camera")
	var cam := Camera3D.new()
	add_child(cam)
	cam.fov = 40
	cam.make_current()
	var at := hook.global_position + Vector3(0, 0.08, 0)
	var fwd := -player.global_basis.z
	for shot: Array in [["front", 0.45, 1.7], ["rear", 2.6, 1.9], ["side", 1.5, 1.7]]:
		var d := fwd.rotated(Vector3.UP, shot[1])
		cam.global_position = at + d * shot[2] + Vector3(0, 0.25, 0)
		cam.look_at(at)
		await _frames(4)
		await _save("level1_" + shot[0])
	# Mid-clip, held still, from behind
	var ap: AnimationPlayer = player.find_children("*", "AnimationPlayer", true, false)[0]
	player.process_mode = Node.PROCESS_MODE_DISABLED
	for shot: Array in [["run", 0.42], ["attack_light", 0.33], ["idle_guard", 0.1], ["attack_heavy", 0.25]]:
		ap.play(shot[0], 0.0)
		ap.seek(ap.get_animation(shot[0]).length * shot[1], true)
		skel.force_update_all_bone_transforms()
		await _frames(2)
		at = hook.global_position + Vector3(0, 0.05, 0)
		var away := fwd.rotated(Vector3.UP, 2.7) * 1.3 + Vector3(0, 0.35, 0)
		cam.global_position = at + away
		cam.look_at(at)
		await _frames(4)
		await _save("clip_" + shot[0])
	get_tree().quit()


## Every joint's skin matrix, and the helm's, over each clip, for photograph_helmet.py's fit check.
func _dump_motion(player: Node3D, skel: Skeleton3D, helm: Node3D) -> void:
	var ap: AnimationPlayer = player.find_children("*", "AnimationPlayer", true, false)[0]
	var body: MeshInstance3D
	for mi: MeshInstance3D in skel.find_children("*", "MeshInstance3D", true, false):
		if mi.skin:
			body = mi
	var skin := body.skin
	var joints := []
	var origins := []
	for j in skin.get_bind_count():
		var bone := skel.find_bone(skin.get_bind_name(j))
		joints.append(bone if bone >= 0 else skin.get_bind_bone(j))
		origins.append(_rows(skin.get_bind_pose(j).affine_inverse()))
	var head := skel.find_bone("Head")
	var rows := []
	for clip in ap.get_animation_list():
		ap.play(clip, 0.0)
		for i in SAMPLES + 1:
			ap.seek(ap.get_animation(clip).length * i / SAMPLES, true)
			skel.force_update_all_bone_transforms()
			var m := []
			for j in joints.size():
				m.append(_rows(skel.get_bone_global_pose(joints[j]) * skin.get_bind_pose(j)))
			rows.append([clip, i, _rows(skel.get_bone_global_pose(head) * helm.transform), m])
	ap.play("idle")
	var data := {"binds": origins, "frames": rows}
	FileAccess.open(_out + "/motion.json", FileAccess.WRITE).store_string(JSON.stringify(data))


func _rows(t: Transform3D) -> Array:
	var b := t.basis
	return [b.x.x, b.y.x, b.z.x, t.origin.x, b.x.y, b.y.y, b.z.y, t.origin.y, b.x.z, b.y.z, b.z.z, t.origin.z]


func _frames(n: int) -> void:
	for i in n:
		await get_tree().process_frame


func _save(shot_name: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(_out + "/" + shot_name + ".png")
