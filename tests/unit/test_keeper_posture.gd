extends GdUnitTestSuite

# Keeper Idrenna's posture (docs/backlog/keeper-posture.md): an old woman's stoop in both of her clips, built by
# scripts/tools/clip_posture.gd. Measured on her own skeleton; Godot axes, she faces +Z, metres before the scene's 95%.

const MODEL := "res://assets/meshes/keeper_idrenna.glb"
const LIBRARY := "res://data/animations/keeper_library.tres"
const SAMPLES := 12
const BACK_CURVE_DEG := Vector2(12.0, 35.0)  # how far the upper back leans past the lower back: age, not injury
const HEAD_FORWARD_MIN := 0.12  # the head joint ahead of the chest joint
const GAZE_DROP_MAX_DEG := 15.0  # she still looks at whoever she talks to
const STANCE_WIDTH := Vector2(0.14, 0.26)  # between the ankles, sideways
const STANCE_STAGGER_MAX := 0.18  # one foot ahead of the other
const KNEE_BEND_DEG := Vector2(12.0, 45.0)
const SOLE_TILT_MAX_DEG := 4.0
const SOLE_HEIGHT_MAX := 0.015
const FOOT_DRIFT_MAX := 0.01  # over the whole idle
const ARM_CLEARANCE_MIN := 0.11  # folded forearms from the line of the spine; her chest is about 0.1 deep in front

var _skeleton: Skeleton3D
var _animator: AnimationPlayer


func before_test() -> void:
	var model: Node3D = auto_free((load(MODEL) as PackedScene).instantiate())
	add_child(model)
	_skeleton = model.find_children("*", "Skeleton3D", true, false)[0]
	_animator = AnimationPlayer.new()
	model.add_child(_animator)
	_animator.root_node = NodePath("..")
	_animator.add_animation_library("", load(LIBRARY))


func _pose(clip: String, sample: int) -> void:
	_animator.play(clip)
	_animator.seek(_animator.get_animation(clip).length * sample / SAMPLES, true)
	_skeleton.force_update_all_bone_transforms()


func _at(bone: String) -> Vector3:
	return _skeleton.get_bone_global_pose(_skeleton.find_bone(bone)).origin


func _lean_deg(from: String, to: String) -> float:
	var up := _at(to) - _at(from)
	return rad_to_deg(atan2(up.z, up.y))


# A bone's turn from its rest, applied to a direction the bone has at rest
func _turned(bone: String, direction: Vector3) -> Vector3:
	var i := _skeleton.find_bone(bone)
	return _skeleton.get_bone_global_pose(i).basis * _skeleton.get_bone_global_rest(i).basis.inverse() * direction


func test_her_upper_back_is_rounded_and_her_head_carried_forward() -> void:
	for clip: String in ["idle", "walk"]:
		for i in SAMPLES:
			_pose(clip, i)
			var curve := _lean_deg("UpperChest", "Neck") - _lean_deg("Hips", "Chest")
			assert_float(curve).override_failure_message("%s: curve %.1f" % [clip, curve]).is_between(
				BACK_CURVE_DEG.x, BACK_CURVE_DEG.y
			)
			assert_float(_at("Head").z - _at("Chest").z).is_greater_equal(HEAD_FORWARD_MIN)


func test_her_gaze_stays_level() -> void:
	for clip: String in ["idle", "walk"]:
		for i in SAMPLES:
			_pose(clip, i)
			var gaze := _turned("Head", Vector3.BACK)
			var drop := rad_to_deg(asin(-gaze.normalized().y))
			assert_float(absf(drop)).override_failure_message("%s: gaze %.1f" % [clip, drop]).is_less_equal(
				GAZE_DROP_MAX_DEG
			)


func test_she_stands_narrow_with_soft_knees() -> void:
	for i in SAMPLES:
		_pose("idle", i)
		var apart := _at("LeftFoot") - _at("RightFoot")
		assert_float(apart.x).is_between(STANCE_WIDTH.x, STANCE_WIDTH.y)
		assert_float(absf(apart.z)).is_less_equal(STANCE_STAGGER_MAX)
		for side: String in ["Left", "Right"]:
			var thigh := _at(side + "LowerLeg") - _at(side + "UpperLeg")
			var shin := _at(side + "Foot") - _at(side + "LowerLeg")
			assert_float(rad_to_deg(thigh.angle_to(shin))).is_between(KNEE_BEND_DEG.x, KNEE_BEND_DEG.y)


func test_her_feet_are_flat_and_planted() -> void:
	for side: String in ["Left", "Right"]:
		_pose("idle", 0)
		var start := _at(side + "Foot")
		var rest := _skeleton.get_bone_global_rest(_skeleton.find_bone(side + "Foot")).origin
		for i in SAMPLES:
			_pose("idle", i)
			var tilt := rad_to_deg(_turned(side + "Foot", Vector3.UP).angle_to(Vector3.UP))
			assert_float(tilt).override_failure_message("%s sole tilt %.1f" % [side, tilt]).is_less_equal(
				SOLE_TILT_MAX_DEG
			)
			assert_float(absf(_at(side + "Foot").y - rest.y)).is_less_equal(SOLE_HEIGHT_MAX)
			assert_float(_at(side + "Foot").distance_to(start)).is_less_equal(FOOT_DRIFT_MAX)


func test_her_folded_arms_stay_clear_of_her_body() -> void:
	for i in SAMPLES:
		_pose("idle", i)
		for side: String in ["Left", "Right"]:
			var middle := (_at(side + "LowerArm") + _at(side + "Hand")) / 2.0
			var nearest := INF
			for part: Array in [["Spine", "Chest"], ["Chest", "UpperChest"], ["UpperChest", "Neck"]]:
				var on_spine := Geometry3D.get_closest_point_to_segment(middle, _at(part[0]), _at(part[1]))
				nearest = minf(nearest, middle.distance_to(on_spine))
			assert_float(nearest).override_failure_message("%s forearm %.3f" % [side, nearest]).is_greater_equal(
				ARM_CLEARANCE_MIN
			)
