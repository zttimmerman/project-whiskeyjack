extends GdUnitTestSuite

# A person's height (the brief's `height`) is the scale of their model: at both ends of the range, on both bodies, the
# feet stay planted on the floor through the idle, and the head is where a head of that height should be.

# library: [skeleton, the body's own height, shortest, tallest] (scripts/shared_body/catalog.py)
const PEOPLE := {
	"res://data/animations/villager_man_library.tres": ["res://assets/shared_body/male_skeleton.glb", 1.81, 1.62, 1.98],
	"res://data/animations/villager_woman_library.tres":
	["res://assets/shared_body/female_skeleton.glb", 1.767, 1.48, 1.84],
}
const SAMPLES := 8
const SOLE_MAX := 0.03
const DRIFT_MAX := 0.011
const HEAD_SHARE := Vector2(0.84, 0.92)  # the head joint's share of the standing height


func test_feet_and_head_at_both_ends_of_the_range() -> void:
	for library: String in PEOPLE:
		var body: Array = PEOPLE[library]
		for height: float in [body[2], body[3]]:
			var model: Node3D = auto_free((load(body[0]) as PackedScene).instantiate())
			add_child(model)
			model.scale = Vector3.ONE * (height / body[1])
			var animator := AnimationPlayer.new()
			model.add_child(animator)
			animator.root_node = NodePath("..")
			animator.add_animation_library("", load(library))
			animator.play("idle")
			var skeleton: Skeleton3D = model.find_children("*", "Skeleton3D", true, false)[0]
			var foot := skeleton.find_bone("LeftFoot")
			var rest := (skeleton.global_transform * skeleton.get_bone_global_rest(foot)).origin
			var start := Vector3.INF
			for i in SAMPLES:
				animator.seek(animator.current_animation_length * i / SAMPLES, true)
				skeleton.force_update_all_bone_transforms()
				var at := (skeleton.global_transform * skeleton.get_bone_global_pose(foot)).origin
				var head := (
					(skeleton.global_transform * skeleton.get_bone_global_pose(skeleton.find_bone("Head"))).origin
				)
				start = at if i == 0 else start
				assert_float(absf(at.y - rest.y)).is_less(SOLE_MAX)
				assert_float(at.distance_to(start)).is_less(DRIFT_MAX)
				assert_float(head.y / height).is_between(HEAD_SHARE.x, HEAD_SHARE.y)
