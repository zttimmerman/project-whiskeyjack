extends SceneTree

# Shared body: the deformation Godot's retargeted player clips give every joint of the locked
# skeleton, for the build (which faces can show, how far the clothes stretch), so it sees the real clips.
#   godot --headless --path . -s scripts/shared_body/dump_poses.gd \
#       -- <skeleton glb> <library> <out.json> [frames per clip]
# Writes {"clips": {clip: [frame: {bone: 12 floats}]}}: pose x bind as row-major 3x4 in mesh space (Godot axes).


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var frames := int(args[3]) if args.size() > 3 else 12
	var model := (load(args[0]) as PackedScene).instantiate()
	root.add_child(model)
	var skeleton := model.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	var mesh := skeleton.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
	var player := AnimationPlayer.new()
	model.add_child(player)
	player.root_node = NodePath("..")
	player.add_animation_library("", load(args[1]))
	player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	await process_frame
	DirAccess.make_dir_recursive_absolute(args[2].get_base_dir())
	var clips := {}
	for clip in player.get_animation_list():
		var animation := player.get_animation(clip)
		var out := []
		player.play(clip, 0.0)
		for f in frames:
			player.seek(minf(animation.length * f / (frames - 1), animation.length - 0.001), true)
			await process_frame
			out.append(_deformation(skeleton, mesh.skin))
		clips[clip] = out
	var file := FileAccess.open(args[2], FileAccess.WRITE)
	file.store_string(JSON.stringify({"clips": clips}))
	print("POSES %s: %d clips x %d frames, %d joints" % [args[2], clips.size(), frames, mesh.skin.get_bind_count()])
	quit()


func _deformation(skeleton: Skeleton3D, skin: Skin) -> Dictionary:
	var pose := {}
	for i in skin.get_bind_count():
		var bone := String(skin.get_bind_name(i))
		var index := skeleton.find_bone(bone) if bone else skin.get_bind_bone(i)
		var t := skeleton.get_bone_global_pose(index) * skin.get_bind_pose(i)
		var b := t.basis
		pose[skeleton.get_bone_name(index)] = [
			b.x.x, b.y.x, b.z.x, t.origin.x, b.x.y, b.y.y, b.z.y, t.origin.y, b.x.z, b.y.z, b.z.z, t.origin.z
		]
	return pose
