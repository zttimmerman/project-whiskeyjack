extends GdUnitTestSuite

# The villagers' idles (build_animation_library.gd, POSTURES easy_man and easy_woman): any shared-body character who
# isn't old or a fighter. Measured on the locked skeletons; Godot axes, facing +Z, metres.

const PEOPLE := {
	"res://data/animations/villager_man_library.tres": "res://assets/shared_body/male_skeleton.glb",
	"res://data/animations/villager_woman_library.tres": "res://assets/shared_body/female_skeleton.glb",
}
const SAMPLES := 8
const STANCE_WIDTH := Vector2(0.12, 0.26)  # between the ankles, sideways: the pack's own is 0.40
const STANCE_STAGGER_MAX := 0.12
const GAZE_DROP_MAX_DEG := 12.0
const FOOT_DRIFT_MAX := 0.01


func _skeleton_playing(library: String, clip: String) -> Array:
	var model: Node3D = auto_free((load(PEOPLE[library]) as PackedScene).instantiate())
	add_child(model)
	var animator := AnimationPlayer.new()
	model.add_child(animator)
	animator.root_node = NodePath("..")
	animator.add_animation_library("", load(library))
	animator.play(clip)
	return [model.find_children("*", "Skeleton3D", true, false)[0], animator]


func _at(skeleton: Skeleton3D, bone: String) -> Vector3:
	return skeleton.get_bone_global_pose(skeleton.find_bone(bone)).origin


func test_villagers_stand_with_their_feet_together_and_planted() -> void:
	for library: String in PEOPLE:
		var playing := _skeleton_playing(library, "idle")
		var skeleton: Skeleton3D = playing[0]
		var animator: AnimationPlayer = playing[1]
		var start := Vector3.INF
		for i in SAMPLES:
			animator.seek(animator.current_animation_length * i / SAMPLES, true)
			skeleton.force_update_all_bone_transforms()
			var apart := _at(skeleton, "LeftFoot") - _at(skeleton, "RightFoot")
			assert_float(apart.x).override_failure_message("%s: %.2f" % [library, apart.x]).is_between(
				STANCE_WIDTH.x, STANCE_WIDTH.y
			)
			assert_float(absf(apart.z)).is_less_equal(STANCE_STAGGER_MAX)
			if i == 0:
				start = _at(skeleton, "LeftFoot")
			assert_float(_at(skeleton, "LeftFoot").distance_to(start)).is_less_equal(FOOT_DRIFT_MAX)


func test_villagers_look_ahead() -> void:
	for library: String in PEOPLE:
		var playing := _skeleton_playing(library, "idle")
		var skeleton: Skeleton3D = playing[0]
		var animator: AnimationPlayer = playing[1]
		var head := skeleton.find_bone("Head")
		for i in SAMPLES:
			animator.seek(animator.current_animation_length * i / SAMPLES, true)
			skeleton.force_update_all_bone_transforms()
			var turn := skeleton.get_bone_global_pose(head).basis * skeleton.get_bone_global_rest(head).basis.inverse()
			var gaze := (turn * Vector3.BACK).normalized()
			var drop := rad_to_deg(asin(-gaze.y))
			assert_float(absf(drop)).override_failure_message("%s: gaze %.1f" % [library, drop]).is_less_equal(
				GAZE_DROP_MAX_DEG
			)
