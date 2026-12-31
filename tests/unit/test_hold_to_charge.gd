extends "res://tests/doubles/hit_case.gd"

# One button for both attacks (user, 2026-12-31, as in Skyrim): a click is a light blow, which starts on the press and
# lands when it always did; the same button held turns the wind-up into the heavy's charge (test_heavy_charge).

const LIGHTS := ["attack_cut_1", "attack_cut_2", "attack_cut_3"]
const LIGHT_CONTACT_FRAMES := 11.0  # 0.18 s from the press
const LONG_CLICK := 8  # frames: 0.13 s; most are 0.08-0.12


func before_test() -> void:
	await super()
	_equip("levy_blade")


# Holds the button for `held` frames, and says how long after the press the blade's hitbox opened
func _click(held: int) -> int:
	Input.action_press("attack_light")
	var opened := -1
	for frame in range(1, 40):
		await _frames(1)
		if frame == held:
			Input.action_release("attack_light")
		if opened < 0 and _player.hitbox.is_active():
			opened = frame - 1  # the press is read a frame after it's made
		if frame > held and _player._attack_timer <= 0.0:
			break
	return opened


func test_a_click_lands_as_soon_as_it_ever_did() -> void:
	for held: int in [1, 5, 7, LONG_CLICK]:
		for clip: String in LIGHTS:
			var opened := await _click(held)
			assert_str(_player._anim_player.current_animation).override_failure_message(str(held)).is_equal(clip)
			assert_float(float(opened)).override_failure_message("%s, %d" % [clip, held]).is_equal_approx(
				LIGHT_CONTACT_FRAMES, 1.0
			)


# The button is down again before the first blow lands, but it wasn't held
func test_quick_clicking_never_charges() -> void:
	for rhythm: Array in [[4, 4], [5, 3], [6, 2], [7, 1], [3, 9], [7, 8], [8, 12]]:
		var lights := 0
		var was_open := false
		for _i in 14:
			for part in 2:
				if part == 0:
					Input.action_press("attack_light")
				else:
					Input.action_release("attack_light")
				for _f in rhythm[part]:
					await _frames(1)
					assert_bool(_player.is_charging()).override_failure_message(str(rhythm)).is_false()
					if _player.hitbox.is_active() and not was_open:
						lights += 1
					was_open = _player.hitbox.is_active()
		assert_int(lights).override_failure_message(str(rhythm)).is_greater(3)
		await _frames(60)


# Each blow of the combo, and his fists too
func test_the_button_held_charges_a_heavy() -> void:
	for armed: bool in [true, false]:
		var clip := "attack_cleave" if armed else "attack_hook"
		if not armed:
			_player.inventory.unequip_item("weapon", _player.stats)
		for lights_first in 3 if armed else 2:
			for _i in lights_first:
				await _press("attack_light")
				while _player._attack_timer > 0.0:
					await _frames(1)
			var blow: HitboxComponent = _player.hitbox if armed else _player.fist_hitbox
			Input.action_press("attack_light")
			for _i in 64:
				await _frames(1)
				assert_bool(blow.is_active()).is_false()
			assert_bool(_player.is_charging()).is_true()
			assert_str(_player._anim_player.current_animation).is_equal(clip)
			var full: Vector2 = _player.HEAVY_DAMAGE if armed else _player.HOOK_DAMAGE
			Input.action_release("attack_light")
			await _frames(2)
			assert_int(blow.damage).is_equal(roundi(_player.inventory.attack_with(_player.stats) * full.y))
			assert_bool(blow.is_heavy).is_true()
			while _player._swing_timer > 0.0:
				await _frames(1)
			await _frames(30)


# As long as the press, whichever button: a held click isn't slower to fill than the heavy's own key
func test_both_ways_are_full_a_second_after_the_press() -> void:
	for action: String in ["attack_light", "attack_heavy"]:
		Input.action_press(action)
		var waited := 0
		while not _player.charge_glint.is_shining() and waited < 90:
			await _frames(1)
			waited += 1
		assert_float(float(waited)).override_failure_message(action).is_equal_approx(HZ, 3.0)
		Input.action_release(action)
		await _frames(90)


func test_a_hit_or_a_dodge_ends_a_held_click() -> void:
	for dodges: bool in [false, true]:
		Input.action_press("attack_light")
		await _frames(30)
		assert_bool(_player.is_charging()).is_true()
		if dodges:
			await _press_dodge()
		else:
			await _strike(_player.position)
		for _i in 60:  # the button is still down
			assert_bool(_player.is_charging() or _player.hitbox.is_active()).is_false()
			await _frames(1)
		Input.action_release("attack_light")
		await _frames(30)


# The swing's sound starts on the press; a wind-up that turns into a charge mustn't leave it running
func test_a_charge_is_silent_until_the_blow() -> void:
	Input.action_press("attack_light")
	await _frames(20)
	assert_bool(_player._sfx_swing.playing).is_false()
	Input.action_release("attack_light")
