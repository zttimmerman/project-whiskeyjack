extends GdUnitTestSuite

# Feedback on every hit (design bible §3): a flash of 0.08-0.12 s on whoever is hit and nobody else, a player flinch of
# 0.2 s at most once a second that never cancels a dodge, and nothing at all for a hit dodged through i-frames.
# The real player and levies on flat ground, hit by real hitboxes.

const PLAYER := "res://scenes/player/Player.tscn"
const LEVY := "res://scenes/enemies/BaseEnemy.tscn"
const BODY_Y := 0.9
const HZ := 60.0
const PLAYER_HURT_LAYER := 1
const ENEMY_HURT_LAYER := 4

var _player: CharacterBody3D


func before_test() -> void:
	var ground := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(80, 1, 80)
	shape.shape = box
	ground.add_child(shape)
	ground.position.y = -0.5
	add_child(auto_free(ground))
	_player = (load(PLAYER) as PackedScene).instantiate()
	_player.stats = _player.stats.duplicate()
	_player.inventory = Inventory.new()
	_player.get_node("HurtboxComponent").stats = _player.stats
	_player.position = Vector3(0, BODY_Y, 0)
	add_child(auto_free(_player))
	_player.apply_view_state({"facing": 0.0, "camera_yaw": 0.0, "camera_pitch": -0.2})
	await _frames(3)


func after_test() -> void:
	for action: String in ["move_forward", "attack_light", "dodge"]:
		Input.action_release(action)
	# A hit-stop still running would freeze the next test's first frames
	await get_tree().create_timer(0.2, true, false, true).timeout


func _frames(count: int) -> void:
	for _i in count:
		await get_tree().physics_frame


func _levy(at: Vector3) -> CharacterBody3D:
	var levy: CharacterBody3D = auto_free((load(LEVY) as PackedScene).instantiate())
	levy.position = at
	add_child(levy)
	levy.set_physics_process(false)
	return levy


# One blow on whoever stands at `at`: a hitbox opened there and closed two physics frames later
func _strike(at: Vector3, layer: int = PLAYER_HURT_LAYER, heavy: bool = false, damage: int = 5) -> HitboxComponent:
	var hitbox := HitboxComponent.new()
	var shape := CollisionShape3D.new()
	var sphere := SphereShape3D.new()
	sphere.radius = 0.3
	shape.shape = sphere
	hitbox.add_child(shape)
	hitbox.collision_layer = 16 if layer == PLAYER_HURT_LAYER else 8
	hitbox.collision_mask = layer
	hitbox.damage = damage
	hitbox.is_heavy = heavy
	hitbox.knockback_force = 0.0
	hitbox.position = at
	add_child(auto_free(hitbox))
	hitbox.activate()
	await _frames(3)
	hitbox.deactivate()
	return hitbox


func _flashing(who: Node) -> bool:
	return who.find_children("*", "MeshInstance3D", true, false).any(
		func(mesh: MeshInstance3D) -> bool: return mesh.material_overlay != null
	)


# What a landed hit leaves in the world: its particles and its sound
func _effects() -> int:
	var sounds := get_tree().root.find_children("*", "AudioStreamPlayer3D", true, false).filter(
		func(p: AudioStreamPlayer3D) -> bool: return p.stream == _player.get_node("HurtboxComponent").impact_sfx
	)
	return sounds.size() + get_tree().root.find_children("*", "CPUParticles3D", true, false).size()


func _press_dodge() -> void:
	Input.action_press("dodge")
	await _frames(2)
	Input.action_release("dodge")
	assert_bool(_player._is_dodging).override_failure_message("the dodge didn't start").is_true()


func test_flash_is_on_the_one_who_is_hit() -> void:
	var hit := _levy(Vector3(5, BODY_Y, 0))
	var other := _levy(Vector3(8, BODY_Y, 0))
	await _strike(hit.position, ENEMY_HURT_LAYER)
	assert_bool(_flashing(hit)).override_failure_message("the levy that was hit doesn't flash").is_true()
	assert_bool(_flashing(other)).override_failure_message("a levy sharing its material flashes too").is_false()
	assert_bool(_flashing(_player)).is_false()


func test_flash_covers_what_the_hero_wears() -> void:
	await _strike(_player.position)
	var worn := _player.find_children("Worn", "MeshInstance3D", true, false)[0] as MeshInstance3D
	assert_object(worn.material_overlay).is_not_null()


# On the clock, not game time, which the hit-stop freezes
func test_flash_lasts_a_tenth_of_a_second() -> void:
	for heavy: bool in [false, true]:
		var levy := _levy(Vector3(5, BODY_Y, 0))
		_strike(levy.position, ENEMY_HURT_LAYER, heavy, 1)
		for _i in 60:
			if _flashing(levy):
				break
			await get_tree().process_frame
		var start := Time.get_ticks_usec()
		while _flashing(levy):
			await get_tree().process_frame
		# A frame either side
		assert_float((Time.get_ticks_usec() - start) / 1e6).is_between(0.08 - 1.0 / HZ, 0.12 + 1.0 / HZ)
		await _frames(10)
		levy.queue_free()
		await _frames(2)


func test_a_landed_hit_stops_time_and_shows() -> void:
	var before := _effects()
	var hp: int = _player.stats.current_hp
	await _strike(_player.position)
	assert_int(_player.stats.current_hp).is_less(hp)
	assert_float(Engine.time_scale).is_equal(0.0)
	assert_int(_effects()).is_greater(before)


func test_a_dodged_hit_does_nothing() -> void:
	var before := _effects()
	var hp: int = _player.stats.current_hp
	await _press_dodge()
	var landed: Array[Node] = []
	var hitbox := HitboxComponent.new()
	var shape := CollisionShape3D.new()
	shape.shape = SphereShape3D.new()
	hitbox.add_child(shape)
	hitbox.collision_layer = 16
	hitbox.collision_mask = PLAYER_HURT_LAYER
	hitbox.is_heavy = true
	hitbox.hit.connect(func(target: Node, _damage: int) -> void: landed.append(target))
	hitbox.position = _player.position + Vector3(0, 0, -0.5)
	add_child(auto_free(hitbox))
	hitbox.activate()
	for _i in 8:
		await _frames(1)
		assert_float(Engine.time_scale).override_failure_message("a dodged hit stops time").is_equal(1.0)
		assert_bool(_flashing(_player)).override_failure_message("a dodged hit flashes").is_false()
	assert_bool(hitbox.overlaps_area(_player.hurtbox)).override_failure_message("the blow missed him").is_true()
	assert_int(_player.stats.current_hp).is_equal(hp)
	assert_int(_effects()).override_failure_message("a dodged hit makes particles or a sound").is_equal(before)
	(
		assert_array(landed)
		. override_failure_message("a dodged hit reports itself landed (it shakes the camera)")
		. is_empty()
	)
	assert_bool(_player.is_flinching()).is_false()


# A body takes 2.4 s to go; blows on it aren't hits
func test_a_blow_on_a_corpse_does_nothing() -> void:
	var levy := _levy(Vector3(5, BODY_Y, 0))
	levy.die()
	levy.stats.current_hp = 0
	var before := _effects()
	await _strike(levy.position, ENEMY_HURT_LAYER)
	assert_bool(_flashing(levy)).is_false()
	assert_float(Engine.time_scale).is_equal(1.0)
	assert_int(_effects()).is_equal(before)


func test_player_flinch_lasts_a_fifth_of_a_second() -> void:
	Input.action_press("move_forward")
	await _frames(10)
	_strike(_player.position + Vector3(0, 0, -0.4))
	for _i in 10:
		if _player.is_flinching():
			break
		await _frames(1)
	while Engine.time_scale == 0.0:
		await _frames(1)
	var ran := 0
	while _player.is_flinching() and ran < 60:
		await _frames(1)
		ran += 1
	assert_float(ran / HZ).is_between(0.2 - 2.0 / HZ, 0.2 + 2.0 / HZ)
	# His feet stopped, and go again
	assert_float(Vector2(_player.velocity.x, _player.velocity.z).length()).is_less(0.5)
	await _frames(3)
	assert_float(Vector2(_player.velocity.x, _player.velocity.z).length()).is_greater(4.0)


func test_player_flinches_at_most_once_a_second() -> void:
	var flinches := 0
	var was := false
	var game_time := 0.0
	var starts: Array[float] = []
	var next_blow := 0.0
	while game_time < 2.5:
		if game_time >= next_blow:
			_strike(_player.position, PLAYER_HURT_LAYER, false, 1)
			next_blow += 0.3
		await _frames(1)
		game_time += Engine.time_scale / HZ
		if _player.is_flinching() and not was:
			flinches += 1
			starts.append(game_time)
		was = _player.is_flinching()
	assert_int(flinches).is_between(2, 3)
	for i in range(1, starts.size()):
		assert_float(starts[i] - starts[i - 1]).is_greater_equal(1.0 - 1.5 / HZ)


func test_flinch_never_cancels_a_dodge() -> void:
	await _press_dodge()
	while _player.hurtbox.invincible:
		await _frames(1)
	var hp: int = _player.stats.current_hp
	await _strike(_player.position + Vector3(0, 0, -0.4))
	assert_int(_player.stats.current_hp).override_failure_message("the late hit missed").is_less(hp)
	assert_bool(_player._is_dodging).override_failure_message("the hit ended the roll").is_true()
	assert_bool(_player.is_flinching()).is_false()
	assert_str(_player._anim_player.current_animation).is_equal("dodge_roll")


func test_he_can_dodge_out_of_a_flinch() -> void:
	await _strike(_player.position)
	while Engine.time_scale == 0.0:
		await _frames(1)
	assert_bool(_player.is_flinching()).is_true()
	await _press_dodge()
	assert_bool(_player.is_flinching()).is_false()


# The flinch lays over the clip that plays: a swing goes on, and his head and chest jolt
func test_flinch_moves_the_body_and_leaves_the_clip_alone() -> void:
	var skeleton := _player.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	var chest := skeleton.find_bone("UpperChest")
	Input.action_press("attack_light")
	await _frames(2)
	Input.action_release("attack_light")
	await _strike(_player.position)
	assert_bool(_player.is_flinching()).is_true()
	assert_str(_player._anim_player.current_animation).is_equal("attack_light")
	var most := [0.0]
	skeleton.skeleton_updated.connect(
		func() -> void:
			var clip := skeleton.get_bone_pose_rotation(chest)
			var parent := skeleton.get_bone_global_pose(skeleton.get_bone_parent(chest)).basis
			var drawn := (parent.inverse() * skeleton.get_bone_global_pose(chest).basis).get_rotation_quaternion()
			most[0] = maxf(most[0], rad_to_deg(clip.angle_to(drawn)))
	)
	while _player.is_flinching():
		await get_tree().process_frame
	assert_float(most[0]).override_failure_message("his chest moved %.1f degrees" % most[0]).is_greater(4.0)


func test_a_killing_blow_is_no_flinch() -> void:
	await _strike(_player.position, PLAYER_HURT_LAYER, false, 9999)
	assert_bool(_player.is_flinching()).is_false()
	assert_str(_player._anim_player.current_animation).is_equal("death")
