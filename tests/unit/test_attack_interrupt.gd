extends "res://tests/doubles/hit_case.gd"

# A hit against his own attack (design bible §3; user, 2026-12-30): it cuts a light attack short while its blow hasn't
# landed, a committed heavy goes through, once a second at most, and he can always dodge out of it.


func _swinging() -> bool:
	return _player._swing_timer > 0.0


func _assert_cut() -> void:
	assert_bool(_swinging()).override_failure_message("the attack went on").is_false()
	assert_bool(_player.hitbox.is_active() or _player.fist_hitbox.is_active()).is_false()
	assert_str(_player._anim_player.current_animation).is_not_equal("attack_light")


func _empty_his_hand() -> void:
	_player.inventory.unequip_item("weapon", _player.stats)


func test_a_hit_cuts_a_light_attack_whose_blow_hasnt_landed() -> void:
	_equip("levy_blade")
	await _press("attack_light")
	await _strike(_player.position)
	_assert_cut()


func test_a_cut_punch_never_opens_its_hitbox() -> void:
	_empty_his_hand()
	await _press("attack_light")
	await _strike(_player.position)
	_assert_cut()
	for _i in 40:
		assert_bool(_player.fist_hitbox.is_active()).is_false()
		await _frames(1)


func test_a_light_attack_that_landed_goes_on() -> void:
	_equip("levy_blade")
	_levy(_player.position + Vector3(0, 0, -1.1))
	await _frames(3)
	await _press("attack_light")
	for _i in 30:  # until its contact mark
		if _landed.is_empty():
			await _frames(1)
	assert_int(_landed.size()).is_equal(1)
	await _strike(_player.position)
	assert_int(_landed.size()).is_equal(2)
	assert_bool(_swinging()).override_failure_message("a blow that had landed was cut").is_true()


# Past its contact mark the blow is spent, whether it met anyone or not: what's left is the follow-through
func test_a_light_attack_past_its_contact_goes_on() -> void:
	_equip("levy_blade")
	await _press("attack_light")
	await _frames(15)
	await _strike(_player.position)
	assert_bool(_swinging()).is_true()


func test_a_committed_heavy_goes_through() -> void:
	for armed: bool in [true, false]:
		if armed:
			_equip("levy_blade")
		else:
			_empty_his_hand()
		await _press("attack_heavy")
		await _frames(COMMIT_FRAMES)
		var hp: int = _player.stats.current_hp
		await _strike(_player.position)
		assert_int(_player.stats.current_hp).is_less(hp)
		assert_bool(_swinging()).override_failure_message("a committed heavy was cut").is_true()
		if not armed:
			var opened := false
			for _i in 30:
				opened = opened or _player.fist_hitbox.is_active()
				await _frames(1)
			assert_bool(opened).override_failure_message("the hook never came").is_true()
		await _frames(150)


func test_a_heavy_that_has_only_begun_is_cut() -> void:
	_empty_his_hand()
	await _press("attack_heavy")
	await _strike(_player.position)
	_assert_cut()


# He can't be stun-locked: the next blow within the second costs him health and nothing else
func test_a_hit_cuts_at_most_one_attack_a_second() -> void:
	_empty_his_hand()
	await _press("attack_light")
	await _strike(_player.position)
	_assert_cut()
	while _player.is_flinching():
		await _frames(1)
	await _press("attack_light")
	await _strike(_player.position)
	assert_bool(_swinging()).override_failure_message("cut twice within a second").is_true()


func test_he_can_dodge_out_of_a_cut_attack() -> void:
	_empty_his_hand()
	await _press("attack_light")
	await _strike(_player.position)
	while Engine.time_scale == 0.0:
		await _frames(1)
	await _press_dodge()
	assert_bool(_player.is_flinching()).is_false()
