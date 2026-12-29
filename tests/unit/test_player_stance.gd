extends GdUnitTestSuite

# The player's standing pose (docs/backlog/shared-body-production.md: "he's really hunched over in his standing
# stance"): upright out of combat, a guard only while he's locked on. Measured on the real scene's own rig and clips.

const PLAYER_SCENE := "res://scenes/player/Player.tscn"
const FakeEnemy := preload("res://tests/doubles/fake_enemy.gd")
const UPRIGHT_MIN := 0.94  # head height over its rest height; the old idle (Sword_Idle) reads 0.87
const SOLE_MIN_DROP_M := 0.05  # ankle over toe joint; level joints mean he stands on his heels, toes in the air
const GRIP_MIN_DEG := 25.0  # each middle finger joint bends at least this far from the flat bind hand

var _player: CharacterBody3D
var _animator: AnimationPlayer
var _skeleton: Skeleton3D


func before_test() -> void:
	_player = (load(PLAYER_SCENE) as PackedScene).instantiate()
	add_child(auto_free(_player))
	_player.set_physics_process(false)
	_animator = _player.get_node("PlayerModel/AnimationPlayer")
	_skeleton = _player.get_node("PlayerModel").find_children("*", "Skeleton3D", true, false)[0]


func _lowest_head(clip: String) -> float:
	var head := _skeleton.find_bone("Head")
	var rest := _skeleton.get_bone_global_rest(head).origin.y
	var lowest := INF
	_animator.play(clip, 0.0)
	for i in 10:
		_animator.seek(_animator.get_animation(clip).length * i / 10.0, true)
		_skeleton.force_update_all_bone_transforms()
		lowest = minf(lowest, _skeleton.get_bone_global_pose(head).origin.y)
	return lowest / rest


func test_idle_stands_upright() -> void:
	assert_float(_lowest_head("idle")).is_greater_equal(UPRIGHT_MIN)


func test_he_stands_on_his_soles() -> void:
	for clip: String in ["idle", "idle_guard"]:
		_animator.play(clip, 0.0)
		_animator.seek(0.5, true)
		_skeleton.force_update_all_bone_transforms()
		for side: String in ["Left", "Right"]:
			var ankle := _skeleton.get_bone_global_pose(_skeleton.find_bone(side + "Foot")).origin.y
			var toes := _skeleton.get_bone_global_pose(_skeleton.find_bone(side + "Toes")).origin.y
			(
				assert_float(ankle - toes)
				. override_failure_message("%s: %s toes only %.3f m below the ankle" % [clip, side, ankle - toes])
				. is_greater_equal(SOLE_MIN_DROP_M)
			)


func test_he_guards_only_while_locked_on() -> void:
	_player.call("_update_locomotion_anim")
	assert_str(_animator.current_animation).is_equal("idle")
	var enemy: Node3D = auto_free(FakeEnemy.new())
	add_child(enemy)
	_player.set("_lock_on_target", enemy)
	_player.call("_update_locomotion_anim")
	assert_str(_animator.current_animation).is_equal("idle_guard")
	_player.set("_lock_on_target", null)
	_player.call("_update_locomotion_anim")
	assert_str(_animator.current_animation).is_equal("idle")


func test_the_sword_hand_is_closed_standing_and_running() -> void:
	for clip: String in ["idle", "idle_guard", "run"]:
		_animator.play(clip, 0.0)
		for i in 5:
			_animator.seek(_animator.get_animation(clip).length * i / 5.0, true)
			for bone: String in ["RightIndexIntermediate", "RightMiddleIntermediate", "RightRingIntermediate"]:
				var b := _skeleton.find_bone(bone)
				assert_int(b).override_failure_message("no finger bone %s" % bone).is_not_equal(-1)
				if b == -1:
					return
				var bend := _skeleton.get_bone_pose_rotation(b).angle_to(
					_skeleton.get_bone_rest(b).basis.get_rotation_quaternion()
				)
				(
					assert_float(rad_to_deg(bend))
					. override_failure_message("%s: %s is bent %.0f degrees" % [clip, bone, rad_to_deg(bend)])
					. is_greater_equal(GRIP_MIN_DEG)
				)
