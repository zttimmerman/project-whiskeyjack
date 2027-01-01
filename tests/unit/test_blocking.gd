extends "res://tests/doubles/hit_case.gd"

# Right click, held, blocks (design bible §3; user, 2026-12-31: as in Skyrim). What's in his off hand decides what the
# button does: a shield there, or nothing, blocks.

const ARROW := "res://scenes/enemies/Projectile.tscn"
const RAW := 40
const UP_FRAMES := 15  # the guard is up, and he looks it
## How much of a blow each stops
const STOPS := {"shield_wooden": 0.8, "levy_blade": 0.5, "sword_iron": 0.5, "": 0.25}


func after_test() -> void:
	Input.action_release("off_hand")
	Input.action_release("move_backward")
	await super()


# He blocks with a shield in his off hand, else with his weapon, else with his fists
func _take_up(what: String) -> void:
	_player.inventory.unequip_item("off_hand", _player.stats)
	_player.inventory.unequip_item("weapon", _player.stats)
	if what:
		_equip(what)


func _raise() -> void:
	Input.action_press("off_hand")
	await _frames(UP_FRAMES)


func _lower() -> void:
	Input.action_release("off_hand")
	await _frames(UP_FRAMES)


# What one blow from this side costs him; 0 degrees is straight ahead, and his left is positive
func _cost_from(degrees: float, heavy: bool = false) -> int:
	_player.stats.current_hp = _player.stats.max_hp
	var ahead: Vector3 = -_player.global_basis.z
	await _frames(10)  # the last blow's hit-stop and push are over
	await _strike(_player.position + ahead.rotated(Vector3.UP, deg_to_rad(degrees)) * 0.6, 1, heavy, RAW)
	return _player.stats.max_hp - _player.stats.current_hp


func _expected(stopped: float) -> int:
	return CharacterStats.mitigated_damage(roundi(RAW * (1.0 - stopped)), _player.stats.defense)


func test_a_shield_stops_most_a_blade_less_and_fists_least() -> void:
	for what: String in STOPS:
		_take_up(what)
		assert_int(await _cost_from(0)).override_failure_message(what + ", not blocking").is_equal(_expected(0.0))
		await _raise()
		assert_int(await _cost_from(0)).override_failure_message(what).is_equal(_expected(STOPS[what]))
		await _lower()
		assert_int(await _cost_from(0)).override_failure_message(what + ", lowered").is_equal(_expected(0.0))


func test_a_shield_counts_before_the_weapon_in_his_other_hand() -> void:
	_take_up("shield_wooden")
	_equip("sword_iron")
	await _raise()
	assert_int(await _cost_from(0)).is_equal(_expected(STOPS["shield_wooden"]))


# 120 degrees in all
func test_only_what_comes_from_in_front_is_blocked() -> void:
	_take_up("shield_wooden")
	await _raise()
	for degrees: float in [-50.0, 0.0, 50.0]:
		assert_int(await _cost_from(degrees)).override_failure_message(str(degrees)).is_equal(_expected(0.8))
	for degrees: float in [-70.0, 70.0, 120.0, 180.0]:
		var cost := await _cost_from(degrees)
		assert_int(cost).override_failure_message("%s: %d" % [degrees, cost]).is_equal(_expected(0.0))


func test_only_a_shield_stops_arrows() -> void:
	for what: String in STOPS:
		_take_up(what)
		await _raise()
		_player.stats.current_hp = _player.stats.max_hp
		var arrow: Node3D = (load(ARROW) as PackedScene).instantiate()
		arrow.direction = Vector3.BACK
		arrow.position = _player.position + Vector3(0, 0.2, -2.5)
		add_child(arrow)
		var raw: int = arrow.get_node("HitboxComponent").damage
		await _frames(20)
		assert_bool(is_instance_valid(arrow)).override_failure_message("the arrow flew on").is_false()
		var through := roundi(raw * (0.2 if what == "shield_wooden" else 1.0))
		assert_int(_player.stats.max_hp - _player.stats.current_hp).override_failure_message(what).is_equal(
			CharacterStats.mitigated_damage(through, _player.stats.defense)
		)
		await _lower()


# No red, no flinch, and it's reported in one place, for its sound and whatever else comes
func test_a_blocked_hit_reads_apart_from_a_clean_one() -> void:
	_take_up("shield_wooden")
	var blocked: Array[int] = []
	_player.hurtbox.blocked.connect(func(_by: HitboxComponent, amount: int) -> void: blocked.append(amount))
	await _raise()
	_player.stats.current_hp = _player.stats.max_hp
	await _strike(_player.position + Vector3(0, 0, -0.6), PLAYER_HURT_LAYER, false, RAW)
	assert_array(blocked).contains_exactly([_expected(0.8)])
	assert_array(_landed).override_failure_message("it was also reported as a clean hit").is_empty()
	assert_bool(_flashing(_player)).is_false()
	assert_bool(_player.is_flinching()).is_false()
	assert_bool(_player.guard.is_recoiling()).is_true()
	await _strike(_player.position + Vector3(0, 0, 0.6), PLAYER_HURT_LAYER, false, RAW)
	assert_int(blocked.size()).is_equal(1)
	assert_int(_landed.size()).is_equal(1)
	assert_bool(_player.is_flinching()).is_true()


func test_he_cant_strike_while_he_blocks() -> void:
	_equip("levy_blade")
	await _raise()
	for action: String in ["attack_light", "attack_heavy"]:
		await _press(action)
		await _frames(3)
		assert_float(_player._swing_timer).override_failure_message(action).is_equal(0.0)
		assert_bool(_player.is_charging()).is_false()
	await _lower()
	await _press("attack_light")
	assert_float(_player._swing_timer).is_greater(0.0)


func test_he_walks_slowly_while_he_blocks() -> void:
	await _raise()
	Input.action_press("move_forward")
	await _frames(20)
	var speed := Vector2(_player.velocity.x, _player.velocity.z).length()
	assert_float(speed).is_between(1.0, 0.5 * _player.move_speed)
	assert_str(_player._anim_player.current_animation).is_equal("walk")


# Backing away keeps the guard towards them: without a lock he faces where the camera looks
func test_he_keeps_his_guard_up_backing_away() -> void:
	await _raise()
	Input.action_press("move_backward")
	await _frames(40)
	assert_float(_player.velocity.z).is_greater(1.0)
	assert_float(absf(wrapf(_player.rotation.y, -PI, PI))).is_less(0.1)


# A swing already begun lands first, and doesn't turn into a charge though its button is still down
func test_a_light_blow_already_swinging_finishes_first() -> void:
	_equip("levy_blade")
	var levy := _levy(_player.position + Vector3(0, 0, -1.1))
	await _frames(3)
	Input.action_press("attack_light")
	await _frames(4)
	Input.action_press("off_hand")
	await _frames(14)
	assert_bool(_player.is_charging()).is_false()
	assert_bool(_landed.any(func(blow: Dictionary) -> bool: return blow["who"] == levy)).is_true()
	assert_bool(_player.guard.is_up()).is_false()
	await _frames(40)
	assert_bool(_player.guard.is_up()).is_true()
	Input.action_release("attack_light")


func test_blocking_lets_go_of_a_charge() -> void:
	for weapon: String in ["levy_blade", ""]:
		_take_up(weapon)
		Input.action_press("attack_heavy")
		await _frames(30)
		assert_bool(_player.is_charging()).is_true()
		await _raise()
		assert_bool(_player.is_charging()).is_false()
		assert_bool(_player.guard.is_up()).is_true()
		Input.action_release("attack_heavy")
		await _frames(40)
		assert_bool(_player.hitbox.is_active() or _player.fist_hitbox.is_active()).is_false()
		assert_float(_player._swing_timer).override_failure_message("the blow came anyway").is_equal(0.0)
		await _lower()


func test_a_dodge_leaves_the_block() -> void:
	await _raise()
	await _press_dodge()
	assert_bool(_player.guard.is_up()).is_false()
	await _frames(50)
	assert_bool(_player.guard.is_up()).override_failure_message("the button is still down").is_true()


# Nobody swings one at him yet. It goes through whole, and he has to raise the guard again
func test_a_heavy_blow_breaks_the_guard() -> void:
	_take_up("shield_wooden")
	await _raise()
	assert_int(await _cost_from(0, true)).is_equal(_expected(0.0))
	await _frames(40)
	assert_bool(_player.guard.is_up()).is_false()
	await _lower()
	await _raise()
	assert_bool(_player.guard.is_up()).is_true()


# A second blade or a spell will answer the button itself
func test_something_that_cant_block_leaves_the_button_alone() -> void:
	_equip("levy_blade")
	var torch := Item.new()
	torch.type = Item.Type.ARMOR
	torch.slot = "off_hand"
	_player.inventory.add_item(torch)
	_player.inventory.equip_item(torch, _player.stats)
	await _raise()
	assert_bool(_player.guard.is_up()).is_false()


func test_every_weapon_and_shield_can_block() -> void:
	for file in DirAccess.get_files_at("res://data/items"):
		var item := load("res://data/items/" + file.trim_suffix(".remap")) as Item
		if item.type == Item.Type.WEAPON or item.slot == "off_hand":
			assert_float(item.block).override_failure_message(file).is_between(0.05, 0.9)


# The Line Shield hangs turned on his arm, clear of his legs; raised, its painted face turns to the enemy
func test_the_shield_faces_the_enemy_while_he_blocks() -> void:
	_take_up("shield_wooden")
	var prop: Node3D = _player.find_children("HeldLineShield", "", true, false)[0].get_child(0)
	for action: String in ["", "move_forward", "move_backward"]:
		if action:
			Input.action_press(action)
		await _raise()
		await _frames(10)
		var face := prop.global_basis.z.normalized()
		assert_float(face.dot(-_player.global_basis.z)).override_failure_message("%s %s" % [action, face]).is_greater(
			0.9
		)
		await _lower()
		Input.action_release("move_forward")
		Input.action_release("move_backward")


# Standing or walking, back or on: his hips turn with the clip, his guard doesn't. Nor does the push of a blow make him
# take a step
func test_his_guard_points_the_same_way_whatever_his_legs_do() -> void:
	var chest := BoneAttachment3D.new()
	chest.bone_name = "UpperChest"
	_player.find_children("*", "Skeleton3D", true, false)[0].add_child(chest)
	_take_up("levy_blade")
	await _raise()
	await _frames(20)
	var still := chest.global_basis.z
	_player.velocity = Vector3(0, 0, 3)
	await _frames(2)
	assert_str(_player._anim_player.current_animation).is_equal("idle_guard")
	for action: String in ["move_forward", "move_backward"]:
		Input.action_press(action)
		await _frames(40)
		var turned := rad_to_deg(still.angle_to(chest.global_basis.z))
		assert_float(turned).override_failure_message("%s: %.0f degrees" % [action, turned]).is_less(8.0)
		Input.action_release(action)
