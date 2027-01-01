extends GdUnitTestSuite

# How long a hit holds the world still at a steady 60 frames a second (design bible §3: 60 ms light, 120 ms heavy). The
# suites run at that rate exactly. What a long frame does to it is in tests/test_hit_stop_after_a_hitch.gd.


func _frames_held(seconds: float) -> int:
	await get_tree().physics_frame  # blows land in a physics frame
	GameManager.trigger_hit_stop(seconds)
	assert_float(Engine.time_scale).is_equal(0.0)
	var drawn := Engine.get_process_frames()
	while Engine.time_scale == 0.0:
		await get_tree().process_frame
	return Engine.get_process_frames() - drawn


func after_test() -> void:
	while Engine.time_scale == 0.0:
		await get_tree().process_frame


func test_a_light_and_a_heavy_hold_as_long_as_they_did() -> void:
	assert_int(await _frames_held(HurtboxComponent.HIT_STOP_LIGHT)).is_equal(4)
	assert_int(await _frames_held(HurtboxComponent.HIT_STOP_HEAVY)).is_equal(8)


# One that lands while time is stopped neither adds to the stop nor ends it
func test_a_second_blow_changes_nothing() -> void:
	await get_tree().physics_frame
	GameManager.trigger_hit_stop(HurtboxComponent.HIT_STOP_HEAVY)
	var drawn := Engine.get_process_frames()
	await get_tree().process_frame
	GameManager.trigger_hit_stop(HurtboxComponent.HIT_STOP_LIGHT)
	while Engine.time_scale == 0.0:
		await get_tree().process_frame
	assert_int(Engine.get_process_frames() - drawn).is_equal(8)


func test_it_runs_on_through_a_pause() -> void:
	await get_tree().physics_frame
	GameManager.trigger_hit_stop(HurtboxComponent.HIT_STOP_LIGHT)
	get_tree().paused = true
	for _i in 10:
		await get_tree().process_frame
	get_tree().paused = false
	assert_float(Engine.time_scale).is_equal(1.0)
