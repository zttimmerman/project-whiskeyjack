extends "res://tests/doubles/hit_case.gd"

# A blade lands when it's seen to (design bible §3, atk_hitbox_sync): its hitbox opens on its clip's contact mark, and
# the light combo is three different blows (player-attack-clips). The press starts the swing at once.

const SYNC_FRAMES := 2.0
const SLOWEST_LIGHT := 0.25  # press to contact, seconds
const HEAVY_WINDUP_MIN := 0.5  # §3
const HEAVY_WINDUP_MAX := 0.7
const LIGHTS := ["attack_cut_1", "attack_cut_2", "attack_cut_3"]


func before_test() -> void:
	await super()
	_equip("levy_blade")


func _contact(clip: String) -> float:
	return _player._anim_player.get_animation(clip).get_marker_time("contact")


# Frames from the press being read to the hitbox opening
func _frames_to_open(action: String) -> int:
	Input.action_press(action)
	await _frames(2)
	Input.action_release(action)
	var waited := 1
	while not _player.hitbox.is_active() and waited < 60:
		await _frames(1)
		waited += 1
	return waited


func _until_he_may_attack() -> void:
	while _player._attack_timer > 0.0:
		await _frames(1)


func test_atk_hitbox_sync_blade() -> void:
	for clip: String in LIGHTS:
		var opened := await _frames_to_open("attack_light")
		assert_float(float(opened)).override_failure_message(clip).is_equal_approx(_contact(clip) * HZ, SYNC_FRAMES)
		await _until_he_may_attack()
	while _player._swing_timer > 0.0:
		await _frames(1)
	var heavy := await _frames_to_open("attack_heavy")
	assert_float(float(heavy)).is_equal_approx(_contact("attack_cleave") * HZ, SYNC_FRAMES)


func test_the_combo_is_three_different_blows_and_begins_again() -> void:
	var played: Array[String] = []
	for _i in 4:
		await _press("attack_light")
		played.append(String(_player._anim_player.current_animation))
		await _until_he_may_attack()
	assert_array(played).is_equal(LIGHTS + ["attack_cut_1"])


func test_a_light_blow_is_quick_and_a_heavy_one_is_seen_coming() -> void:
	for clip: String in LIGHTS:
		assert_float(_contact(clip)).override_failure_message(clip).is_between(0.05, SLOWEST_LIGHT)
	assert_float(_contact("attack_cleave")).is_between(HEAVY_WINDUP_MIN, HEAVY_WINDUP_MAX)


# The whole lunge is behind him by the time the blow lands, so it adds to his reach
func test_he_has_lunged_when_the_blow_lands() -> void:
	_levy(_player.position + Vector3(0, 0, -5))
	await _frames(2)
	_player._toggle_lock_on()
	var from: Vector3 = _player.global_position
	await _frames_to_open("attack_light")
	assert_float(from.distance_to(_player.global_position)).is_between(0.3, 0.5)


# In reach of his target, which used to be safe: the blow landed as he pressed
func test_a_hit_cuts_a_blade_on_its_way_to_someone_in_reach() -> void:
	var levy := _levy(_player.position + Vector3(0, 0, -1.1))
	await _frames(3)
	var hp: int = levy.stats.current_hp
	await _press("attack_light")
	await _strike(_player.position)
	assert_float(_player._swing_timer).is_equal(0.0)
	await _frames(30)
	assert_int(levy.stats.current_hp).is_equal(hp)
