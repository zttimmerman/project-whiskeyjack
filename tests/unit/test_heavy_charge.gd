extends "res://tests/doubles/hit_case.gd"

# The heavy charges (design bible §3; user, 2026-12-31): a tap is a quick heavy that leaves a fresh levy standing, held
# it draws up to a full blow. A hit or a dodge ends a charge; once he lets go, nothing stops the blow.

const BaseEnemy := preload("res://scenes/enemies/BaseEnemy.gd")
const FULL_FRAMES := 60  # 1 s from the press
const LEVY_BLADE := "levy_blade"
const WAYS_TO_STRIKE := [LEVY_BLADE, ""]  # a blade, his fists


func _arm(weapon: String) -> void:
	if weapon:
		_equip(weapon)
	else:
		_player.inventory.unequip_item("weapon", _player.stats)


func _blow() -> HitboxComponent:
	return _player.hitbox if _player._is_armed() else _player.fist_hitbox


# Holds the heavy for `frames` and lets go; ends on the frame he sees it's let go
func _heavy(frames: int) -> void:
	Input.action_press("attack_heavy")
	await _frames(frames + 1)
	Input.action_release("attack_heavy")
	await _frames(1)


func _until_free() -> void:
	while _player._swing_timer > 0.0 or _player.is_flinching():
		await _frames(1)


# Frames from letting go to the hitbox opening
func _frames_to_open() -> int:
	var waited := 0
	while not _blow().is_active() and waited < 90:
		await _frames(1)
		waited += 1
	return waited


func test_a_tap_lands_as_a_quick_heavy() -> void:
	for weapon: String in WAYS_TO_STRIKE:
		_arm(weapon)
		var clip := "attack_cleave" if weapon else "attack_hook"
		var contact: float = _player._anim_player.get_animation(clip).get_marker_time("contact")
		await _heavy(1)
		assert_str(_player._anim_player.current_animation).is_equal(clip)
		assert_float(1.0 + await _frames_to_open()).is_equal_approx(contact * HZ, 2.0)
		assert_bool(_blow().is_heavy).is_true()
		await _until_free()


# At equal level, with either blade there is: more than a light blow, less than a levy's life
func test_a_tap_doesnt_kill_a_fresh_levy() -> void:
	var levy: CharacterStats = _levy(Vector3(9, BODY_Y, 9)).stats
	for weapon: String in [LEVY_BLADE, "sword_iron"]:
		_arm(weapon)
		await _heavy(1)
		var damage: int = _player.hitbox.damage
		assert_int(damage).is_greater(_player.stats.attack + _player.stats.attack / 2)
		assert_int(CharacterStats.mitigated_damage(damage, levy.defense)).is_less(levy.max_hp)
		await _until_free()


func test_the_longer_he_holds_the_harder_it_lands() -> void:
	for weapon: String in WAYS_TO_STRIKE:
		_arm(weapon)
		var dealt: Array[int] = []
		for held: int in [1, 45, FULL_FRAMES + 2, FULL_FRAMES * 2]:
			await _heavy(held)
			dealt.append(_blow().damage)
			await _until_free()
		assert_int(dealt[1]).is_greater(dealt[0])
		assert_int(dealt[2]).is_greater(dealt[1])
		assert_int(dealt[3]).is_equal(dealt[2])  # full is full
		if weapon:
			assert_int(dealt[2]).is_equal(_player.stats.attack * 3)


func test_he_holds_the_blow_until_he_lets_go() -> void:
	for weapon: String in WAYS_TO_STRIKE:
		_arm(weapon)
		Input.action_press("attack_heavy")
		for _i in FULL_FRAMES * 2:
			await _frames(1)
			assert_bool(_blow().is_active()).is_false()
		assert_bool(_player.is_charging()).is_true()
		Input.action_release("attack_heavy")
		await _frames(1)
		# From the raised pose there's only the blow itself left
		assert_int(await _frames_to_open()).is_between(3, 12)
		await _until_free()


func test_a_hit_cuts_a_charge() -> void:
	for weapon: String in WAYS_TO_STRIKE:
		_arm(weapon)
		Input.action_press("attack_heavy")
		await _frames(30)
		await _strike(_player.position)
		assert_bool(_player.is_charging()).is_false()
		assert_float(_player._swing_timer).is_equal(0.0)
		for _i in 60:  # still holding the key: it doesn't start again by itself
			assert_bool(_blow().is_active() or _player.is_charging()).is_false()
			await _frames(1)
		Input.action_release("attack_heavy")
		await _frames(30)


# Even one that comes too soon after the last to make him flinch
func test_a_second_hit_within_the_second_cuts_a_charge_too() -> void:
	_arm(LEVY_BLADE)
	await _strike(_player.position)
	while _player.is_flinching():
		await _frames(1)
	Input.action_press("attack_heavy")
	await _frames(12)
	await _strike(_player.position)
	assert_bool(_player.is_charging()).is_false()
	assert_float(_player._swing_timer).is_equal(0.0)


func test_nothing_cuts_it_once_he_lets_go() -> void:
	for weapon: String in WAYS_TO_STRIKE:
		_arm(weapon)
		for held: int in [1, 45]:
			await _heavy(held)
			await _strike(_player.position)
			assert_float(_player._swing_timer).is_greater(0.0)
			assert_int(await _frames_to_open()).is_less(60)
			await _until_free()
			await _frames(70)


func test_he_dodges_out_of_a_charge() -> void:
	_arm(LEVY_BLADE)
	for held: int in [3, 30, 90]:
		Input.action_press("attack_heavy")
		await _frames(held)
		await _press_dodge()
		assert_bool(_player.is_charging()).is_false()
		Input.action_release("attack_heavy")
		for _i in 50:
			assert_bool(_blow().is_active()).is_false()
			await _frames(1)


# But not out of the blow itself, as before
func test_he_cant_dodge_a_blow_he_has_let_go() -> void:
	_arm(LEVY_BLADE)
	await _heavy(45)
	Input.action_press("dodge")
	await _frames(2)
	Input.action_release("dodge")
	assert_bool(_player._is_dodging).is_false()


func test_he_stands_and_turns_while_he_charges() -> void:
	_arm(LEVY_BLADE)
	var from: Vector3 = _player.position
	Input.action_press("attack_heavy")
	await _frames(2)
	Input.action_press("move_right")
	await _frames(40)
	assert_float(_player.position.distance_to(from)).is_less(0.05)
	assert_float(absf(angle_difference(_player.rotation.y, -PI / 2))).is_less(0.1)
	Input.action_release("move_right")


func test_he_lunges_as_he_strikes() -> void:
	_arm(LEVY_BLADE)
	_levy(_player.position + Vector3(0, 0, -5))
	await _frames(2)
	_player._toggle_lock_on()
	var from: Vector3 = _player.position
	Input.action_press("attack_heavy")
	await _frames(70)
	assert_float(_player.position.distance_to(from)).is_less(0.05)
	Input.action_release("attack_heavy")
	await _frames(1)
	await _frames_to_open()
	assert_float(_player.position.distance_to(from)).is_between(0.3, 0.5)


# One glint, when it's full: no bar
func test_a_full_charge_shows() -> void:
	for weapon: String in WAYS_TO_STRIKE:
		_arm(weapon)
		var glint: Node3D = _player.charge_glint
		Input.action_press("attack_heavy")
		await _frames(FULL_FRAMES - 4)
		assert_bool(glint.is_shining()).is_false()
		await _frames(8)
		assert_bool(glint.is_shining()).is_true()
		await _frames(40)
		assert_bool(glint.is_shining()).is_false()
		Input.action_release("attack_heavy")
		await _until_free()


# Nobody should win by heavies alone: blow after blow, the light combo does more, tapped or charged
func test_light_blows_do_more_in_the_same_time() -> void:
	_arm(LEVY_BLADE)
	var lights := 0.0
	var seconds := 0.0
	for _i in 3:
		await _press("attack_light")
		lights += _player.hitbox.damage
		seconds += _player._contact_time + _player.attack_active_time + 0.06  # its hit-stop
		while _player._attack_timer > 0.0:
			await _frames(1)
	await _until_free()
	for held: int in [1, FULL_FRAMES]:
		var from := Engine.get_physics_frames()
		await _heavy(held)
		while _player._attack_timer > 0.0:
			await _frames(1)
		var took := (Engine.get_physics_frames() - from) / HZ + 0.12
		assert_float(_player.hitbox.damage / took).is_less(0.9 * lights / seconds)
		await _until_free()


# Strikes, and says who was hurt
func _struck_by(action: String) -> Array:
	_landed.clear()
	await _press(action)
	await _until_free()
	await _frames(20)
	return _landed.map(func(blow: Dictionary) -> Node: return blow["who"])


# An overhead blow comes down on one enemy; a light one sweeps through both. With the iron sword one full charge killed
# two levies at once, and nothing else was worth doing (scripts/review/fight_sim.gd)
func test_a_heavy_lands_on_the_nearest_enemy_only() -> void:
	_arm(LEVY_BLADE)
	var far := _levy(_player.position + Vector3(0.45, 0, -1.25))
	var near := _levy(_player.position + Vector3(-0.35, 0, -1.0))
	await _frames(3)
	assert_array(await _struck_by("attack_light")).contains_exactly_in_any_order([near, far])
	for levy: CharacterBody3D in [near, far]:
		levy._change_state(BaseEnemy.State.IDLE)
	assert_array(await _struck_by("attack_heavy")).contains_exactly([near])
	assert_int(near.state).is_equal(BaseEnemy.State.STAGGER)
	assert_int(far.state).override_failure_message("the levy he missed staggers").is_equal(BaseEnemy.State.IDLE)


func test_a_heavy_lands_on_the_enemy_he_is_locked_on_to() -> void:
	_arm(LEVY_BLADE)
	var far := _levy(_player.position + Vector3(0, 0, -1.7))
	var near := _levy(_player.position + Vector3(-0.5, 0, -1.05))
	_player._lock_on_target = far
	await _frames(30)
	assert_array(await _struck_by("attack_light")).contains_exactly_in_any_order([near, far])
	_player.position = Vector3(0, BODY_Y, 0)  # he stepped in with the light blow
	assert_array(await _struck_by("attack_heavy")).contains_exactly([far])
	var blade: Vector3 = _player.hitbox.global_position
	assert_float(blade.distance_to(near.global_position)).is_less(blade.distance_to(far.global_position))


# Locked on to someone the blade can't touch, he hits the one it does
func test_a_locked_enemy_out_of_reach_doesnt_waste_a_heavy() -> void:
	_arm(LEVY_BLADE)
	var away := _levy(_player.position + Vector3(0, 0, -4.0))
	var near := _levy(_player.position + Vector3(0.2, 0, -1.0))
	_player._lock_on_target = away
	await _frames(30)
	assert_array(await _struck_by("attack_heavy")).contains_exactly([near])


# Something small stands closer to the blade than the levy does, but the blade passes over it
func test_a_nearer_enemy_the_blade_misses_doesnt_stop_a_heavy() -> void:
	_arm(LEVY_BLADE)
	var levy := _levy(_player.position + Vector3(0.55, 0, -1.1))
	var small := _levy(_player.position + Vector3(-0.45, 0, -0.95))
	var low := SphereShape3D.new()
	low.radius = 0.2
	(small.get_node("HurtboxComponent/CollisionShape3D") as CollisionShape3D).shape = low
	await _frames(3)
	assert_array(await _struck_by("attack_light")).contains_exactly([levy])
	var blade: Vector3 = _player.hitbox.global_position
	assert_float(blade.distance_to(small.global_position)).is_less(blade.distance_to(levy.global_position))
	assert_array(await _struck_by("attack_heavy")).contains_exactly([levy])
