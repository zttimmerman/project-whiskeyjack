extends "res://tests/doubles/hit_case.gd"

# What flies off a blow (design bible §3, feedback on every hit): blood from the living, bone chips and dust from the
# dead, and from a block what stopped it. Nothing for a blow dodged.

const HitBurst := preload("res://scripts/combat/HitBurst.gd")

var _seen: Array[CPUParticles3D] = []


func before_test() -> void:
	await super()
	await _frames(8)  # the unseen ones of the warm-up are gone
	_world.child_entered_tree.connect(
		func(node: Node) -> void:
			if node is CPUParticles3D:
				_seen.append(node)
	)


func after_test() -> void:
	_seen.clear()
	Input.action_release("off_hand")
	await super()


func _parts() -> Array[String]:
	var parts: Array[String] = []
	for burst in _seen:
		parts.append(String(burst.get_meta(HitBurst.PART)))
	return parts


func _pieces() -> int:
	return _seen.reduce(func(sum: int, burst: CPUParticles3D) -> int: return sum + burst.amount, 0)


func _block_with(items: Array) -> void:
	_player.inventory.unequip_item("weapon", _player.stats)
	for id: String in items:
		_equip(id)
	Input.action_press("off_hand")
	await _frames(15)
	await _strike(_player.position + Vector3(0, 0, -0.6))
	assert_bool(_player.guard.is_recoiling()).override_failure_message("he didn't block it").is_true()


func test_the_hero_bleeds() -> void:
	await _strike(_player.position)
	assert_array(_parts()).contains_exactly(["blood"])


func test_a_skeleton_chips_and_never_bleeds() -> void:
	var levy := _levy(Vector3(5, BODY_Y, 0))
	for heavy: bool in [false, true]:
		_seen.clear()
		await _strike(levy.position, ENEMY_HURT_LAYER, heavy)
		assert_array(_parts()).contains_exactly_in_any_order(["chips", "dust"])


func test_a_fist_breaks_off_less_than_a_blade() -> void:
	for body: HurtboxComponent.Body in [HurtboxComponent.Body.FLESH, HurtboxComponent.Body.BONE]:
		for part: StringName in HitBurst.parts(body):
			if part != HitBurst.DUST:
				assert_int(HitBurst.amount(part, HitboxComponent.Kind.FIST, false)).is_less(
					HitBurst.amount(part, HitboxComponent.Kind.BLADE, false)
				)


func test_a_heavy_throws_more_than_a_light() -> void:
	await _strike(_player.position)
	var light := _pieces()
	_seen.clear()
	await _strike(_player.position, PLAYER_HURT_LAYER, true)
	assert_int(_pieces()).is_greater(light)


func test_it_flies_away_from_the_blow() -> void:
	for from: Vector3 in [Vector3(0, 0, -0.5), Vector3(0.5, 0, 0), Vector3(0, 0, 0.5)]:
		_seen.clear()
		await _strike(_player.position + from)
		assert_int(_seen.size()).is_equal(1)
		var away := Vector3(-from.x, 0, -from.z).normalized()
		assert_float(_seen[0].direction.normalized().dot(away)).is_greater(0.4)
		# It leaves him where he was struck, not from his middle
		assert_float((_seen[0].global_position - _player.global_position).dot(away)).is_less(-0.1)


func test_a_block_throws_what_stopped_it() -> void:
	await _block_with(["levy_blade"])
	assert_array(_parts()).contains_exactly(["sparks"])


func test_a_shield_splinters() -> void:
	await _block_with(["levy_blade", "shield_wooden"])
	assert_array(_parts()).contains_exactly(["splinters"])


func test_bare_arms_throw_nothing() -> void:
	await _block_with([])
	assert_array(_parts()).is_empty()


func test_a_dodged_blow_throws_nothing() -> void:
	await _press_dodge()
	await _strike(_player.position)
	assert_array(_parts()).is_empty()


# No pools, no stains: it's over well before his next blow, and leaves nothing behind
func test_it_is_short() -> void:
	await _strike(_player.position, PLAYER_HURT_LAYER, true)
	await _strike(_levy(Vector3(5, BODY_Y, 0)).position, ENEMY_HURT_LAYER, true)
	for burst in _seen:
		assert_float(burst.lifetime).is_less_equal(0.6)
	await get_tree().create_timer(1.2, true, false, true).timeout
	assert_array(_world.find_children("*", "CPUParticles3D", true, false)).is_empty()
