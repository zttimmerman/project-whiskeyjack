extends SceneTree

# Helmet trial: every joint's deformation (pose x bind, Godot axes, row-major 3x4) in each shipped player clip,
# so the helmet's clearance is checked against the real motion.
#   godot --headless --path . -s scripts/tools/trials/helmet_b/dump_head_poses.gd -- <out.json> [frames per clip]

var _clips := {}


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var frames := int(args[1]) if args.size() > 1 else 16
	var model := (load("res://assets/meshes/line_soldier.glb") as PackedScene).instantiate()
	root.add_child(model)
	await process_frame
	var skeleton := model.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	var mesh := skeleton.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
	var library := load("res://data/animations/player_library.tres") as AnimationLibrary
	for clip in library.get_animation_list():
		var animation := library.get_animation(clip)
		var out := []
		for f in frames:
			_pose(skeleton, animation, animation.length * f / (frames - 1))
			await process_frame
			out.append(_deformation(skeleton, mesh.skin))
		_clips[clip] = out
	var file := FileAccess.open(args[0], FileAccess.WRITE)
	file.store_string(JSON.stringify(_clips))
	file.close()
	print("POSES %d clips x %d frames: %s" % [_clips.size(), frames, ", ".join(_clips.keys())])
	quit()


func _pose(skeleton: Skeleton3D, animation: Animation, time: float) -> void:
	skeleton.reset_bone_poses()
	for track in animation.get_track_count():
		var bone := skeleton.find_bone(animation.track_get_path(track).get_concatenated_subnames())
		if bone < 0:
			continue
		match animation.track_get_type(track):
			Animation.TYPE_ROTATION_3D:
				skeleton.set_bone_pose_rotation(bone, animation.rotation_track_interpolate(track, time))
			Animation.TYPE_POSITION_3D:
				skeleton.set_bone_pose_position(bone, animation.position_track_interpolate(track, time))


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
