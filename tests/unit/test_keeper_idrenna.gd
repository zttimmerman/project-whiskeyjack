extends GdUnitTestSuite

# Keeper Idrenna in the NPC scene (docs/backlog/keeper-idrenna-character.md): a standing character instead of the grey
# capsule, with the collision and the talking range the capsule had.

const NPC_SCENE := "res://scenes/npcs/NPC.tscn"
const FLOOR_BELOW := 1.0  # both levels place the NPC's origin 1 m above the floor
const FEET_TOLERANCE := 0.03
const UPRIGHT_MIN := 0.94  # head height over its rest height, as the player's stance test

var _npc: CharacterBody3D


func before_test() -> void:
	_npc = (load(NPC_SCENE) as PackedScene).instantiate()
	add_child(auto_free(_npc))


func _animator() -> AnimationPlayer:
	return _npc.get_node_or_null("Model/AnimationPlayer")


func test_she_replaces_the_capsule() -> void:
	assert_object(_npc.get_node_or_null("MeshInstance3D")).is_null()
	assert_array(_npc.find_children("*", "Skeleton3D", true, false)).has_size(1)


func test_she_idles_on_a_loop() -> void:
	assert_object(_animator()).is_not_null()
	if _animator() == null:
		return
	assert_str(_animator().current_animation).is_equal("idle")
	assert_int(_animator().get_animation("idle").loop_mode).is_equal(Animation.LOOP_LINEAR)


func test_she_stands_upright_with_her_feet_on_the_floor() -> void:
	assert_object(_animator()).is_not_null()
	if _animator() == null:
		return
	var skeleton: Skeleton3D = _npc.find_children("*", "Skeleton3D", true, false)[0]
	var head := skeleton.find_bone("Head")
	for i in 10:
		_animator().seek(_animator().get_animation("idle").length * i / 10.0, true)
		skeleton.force_update_all_bone_transforms()
		var upright := skeleton.get_bone_global_pose(head).origin.y / skeleton.get_bone_global_rest(head).origin.y
		assert_float(upright).is_greater_equal(UPRIGHT_MIN)
		for side: String in ["Left", "Right"]:
			var foot := skeleton.find_bone(side + "Foot")
			var lift := skeleton.get_bone_global_pose(foot).origin.y - skeleton.get_bone_global_rest(foot).origin.y
			var sole := skeleton.global_position.y + lift + FLOOR_BELOW - _npc.global_position.y
			assert_float(absf(sole)).is_less(FEET_TOLERANCE)


func test_her_collision_and_talking_range_are_unchanged() -> void:
	var body := (_npc.get_node("CollisionShape3D") as CollisionShape3D).shape as CapsuleShape3D
	assert_float(body.radius).is_equal_approx(0.4, 0.001)
	assert_float(body.height).is_equal_approx(1.8, 0.001)
	var reach := (_npc.get_node("InteractArea/CollisionShape3D") as CollisionShape3D).shape as SphereShape3D
	assert_float(reach.radius).is_equal_approx(2.0, 0.001)
	assert_str(_npc.dialogue_id).is_equal("village_elder")
