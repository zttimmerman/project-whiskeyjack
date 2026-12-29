extends GdUnitTestSuite
@warning_ignore_start("redundant_await")

# Shared-body trial (docs/trials/shared-base-body.md): every trial model plays the player's clips through the
# existing BoneMap, holds the sword and stays within the trial's triangle limit; the scene switches models.

const SCENE := "res://scenes/world/trials/SharedBodyTrial.tscn"
const CLIPS := ["idle", "run", "dodge_roll", "attack_light", "attack_heavy", "death"]
const TRIANGLE_LIMIT := 15000

var _runner: GdUnitSceneRunner
var _switch: Node


func before_test() -> void:
	_runner = scene_runner(SCENE)
	_switch = _runner.scene().get_node("ModelSwitch")
	await _runner.simulate_frames(2)


func test_every_model_plays_all_six_clips() -> void:
	for i in _switch.MODELS.size():
		_switch.show_model(i)
		var animator := _switch.current_model().get_node("AnimationPlayer") as AnimationPlayer
		var skeleton := _switch.current_model().find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
		for clip: String in CLIPS:
			assert_bool(animator.has_animation(clip)).override_failure_message("no %s" % clip).is_true()
			var animation := animator.get_animation(clip)
			for t in animation.get_track_count():
				var path := animation.track_get_path(t)
				var bone := String(path.get_concatenated_subnames())
				(
					assert_int(skeleton.find_bone(bone))
					. override_failure_message("%s: %s has no bone %s" % [_switch.current_label(), clip, bone])
					. is_not_equal(-1)
				)


func test_the_sword_follows_the_right_hand_on_every_model() -> void:
	for i in _switch.MODELS.size():
		_switch.show_model(i)
		await _runner.simulate_frames(2)
		var model: Node3D = _switch.current_model()
		var skeleton := model.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
		var socket := skeleton.get_node("Socket_hand_r") as BoneAttachment3D
		var hand := skeleton.global_transform * skeleton.get_bone_global_pose(skeleton.find_bone("RightHand"))
		assert_int(socket.get_child_count()).is_equal(1)
		assert_float(socket.global_position.distance_to(hand.origin)).is_less(0.02)


func test_current_rules_models_stay_within_the_trial_limit() -> void:
	for i: int in [1, 2, 3]:
		_switch.show_model(i)
		var triangles := 0
		for mesh: MeshInstance3D in _switch.current_model().find_children("Character*", "MeshInstance3D", true, false):
			for s in mesh.mesh.get_surface_count():
				@warning_ignore("integer_division")
				triangles += (mesh.mesh as ArrayMesh).surface_get_array_index_len(s) / 3
		assert_int(triangles).is_between(1, TRIANGLE_LIMIT)


func test_m_cycles_the_model_and_the_player_animates_it() -> void:
	_switch.show_model(0)
	var player := _runner.scene().get_node("Player")
	for expected: int in [1, 2, 0]:
		await _runner.simulate_key_pressed(KEY_M)
		assert_str(_switch.current_label()).is_equal(_switch.MODELS[expected]["label"])
		assert_bool(_switch.current_model().visible).is_true()
		assert_object(player.get("_anim_player")).is_same(_switch.current_model().get_node("AnimationPlayer"))


func test_switching_in_the_middle_of_a_swing_returns_to_locomotion() -> void:
	_switch.show_model(0)
	var player := _runner.scene().get_node("Player")
	player.call("_play_anim", "attack_light", true)
	await _runner.simulate_frames(5)
	_switch.show_model(1)
	var animator := player.get("_anim_player") as AnimationPlayer
	assert_str(animator.current_animation).is_equal("attack_light")
	animator.seek(animator.current_animation_length - 0.02, true)
	await _runner.simulate_frames(30)
	assert_bool(player.get("_playing_oneshot")).is_false()
	assert_str(animator.current_animation).is_equal("idle")
