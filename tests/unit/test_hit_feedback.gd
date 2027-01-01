extends "res://tests/doubles/hit_case.gd"

# Feedback on every hit (design bible §3): a flash of 0.08-0.12 s on whoever is hit and nobody else, a player flinch of
# 0.2 s at most once a second that cuts a light attack short but never a dodge, and nothing at all for a hit dodged
# through i-frames.
# The real player and levies on flat ground, hit by real hitboxes.

const HitFlash := preload("res://scripts/combat/HitFlash.gd")


# What a landed hit leaves in the world: its particles and its sound
func _effects() -> int:
	var sounds := get_tree().root.find_children("*", "AudioStreamPlayer3D", true, false).filter(
		func(p: AudioStreamPlayer3D) -> bool: return not _player.is_ancestor_of(p)
	)
	return sounds.size() + _world.find_children("*", "CPUParticles3D", true, false).size()


func test_flash_is_on_the_one_who_is_hit() -> void:
	var hit := _levy(Vector3(5, BODY_Y, 0))
	var other := _levy(Vector3(8, BODY_Y, 0))
	await _strike(hit.position, ENEMY_HURT_LAYER)
	assert_int(_landed.size()).is_equal(1)
	assert_array(_landed[0].flashing).contains([hit]).not_contains([other, _player])


func test_flash_covers_what_the_hero_wears() -> void:
	var worn := _player.find_children("Worn", "MeshInstance3D", true, false)[0] as MeshInstance3D
	var layers: Array[Material] = []
	_player.hurtbox.hurt.connect(
		func(_hitbox: HitboxComponent, _amount: int) -> void: layers.append(worn.material_overlay)
	)
	await _strike(_player.position)
	assert_int(layers.size()).is_equal(1)
	assert_float(layers[0].get_shader_parameter(&"strength")).is_greater(0.0)


# What he holds is made anew whenever his slots change
func test_flash_covers_a_new_weapon_and_the_shield() -> void:
	_equip("levy_blade")
	_equip("shield_wooden")
	var held := _player.find_children("Socket_*", "BoneAttachment3D", true, false)
	assert_int(held.size()).is_equal(2)
	var lit: Array[bool] = []
	_player.hurtbox.hurt.connect(
		func(_hitbox: HitboxComponent, _amount: int) -> void:
			for hook in held:
				lit.append(_flashing(hook))
	)
	await _strike(_player.position)
	assert_array(lit).is_equal([true, true])


# The menu opens on a pause, and the flash runs on through it: what he held may be gone when it ends
func test_changing_weapons_in_a_flash_leaves_nothing_lit() -> void:
	await _strike(_player.position)
	_equip("levy_blade")
	_equip("shield_wooden")
	await get_tree().create_timer(0.3, true, false, true).timeout
	for mesh: MeshInstance3D in _player.find_children("*", "MeshInstance3D", true, false):
		assert_object(mesh.material_overlay).is_null()


# A material made afresh for each hit compiles its shader each time, a 0.1 s freeze: all use one, first drawn at load
func test_every_flash_uses_the_one_shader_drawn_at_load() -> void:
	var player: Node = auto_free((load(PLAYER) as PackedScene).instantiate())
	add_child(player)
	var worn := player.find_children("Worn", "MeshInstance3D", true, false)[0] as MeshInstance3D
	var at_load := worn.material_overlay as ShaderMaterial
	assert_object(at_load).is_not_null()
	assert_bool(_flashing(player)).is_false()
	var levy := _levy(Vector3(5, BODY_Y, 0))
	var mesh := levy.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
	var shaders: Array[Shader] = []
	levy.get_node("HurtboxComponent").hurt.connect(
		func(_hitbox: HitboxComponent, _amount: int) -> void: shaders.append(mesh.material_overlay.shader)
	)
	await _strike(levy.position, ENEMY_HURT_LAYER)
	assert_array(shaders).is_equal([at_load.shader])


# On the clock, not game time, which the hit-stop freezes
func test_flash_lasts_a_tenth_of_a_second() -> void:
	for heavy: bool in [false, true]:
		var levy := _levy(Vector3(5, BODY_Y, 0))
		await _frames(5)  # past the long frame that loaded it
		_strike(levy.position, ENEMY_HURT_LAYER, heavy, 1)
		for _i in 60:
			if _flashing(levy):
				break
			await get_tree().process_frame
		var start := Time.get_ticks_usec()
		var longest := 1.0 / HZ
		var last := start
		while _flashing(levy):
			await get_tree().process_frame
			longest = maxf(longest, (Time.get_ticks_usec() - last) / 1e6)
			last = Time.get_ticks_usec()
		# A frame either side
		assert_float((last - start) / 1e6).is_between(0.08 - longest, 0.12 + longest)
		await _frames(10)
		levy.queue_free()
		await _frames(2)


func test_a_landed_hit_stops_time_and_shows() -> void:
	var effects_before := _effects()
	var hp: int = _player.stats.current_hp
	await _strike(_player.position)
	assert_int(_player.stats.current_hp).is_less(hp)
	assert_bool(_landed[0].stopped).is_true()
	assert_int(_effects()).is_greater(effects_before)


func test_a_dodged_hit_does_nothing() -> void:
	var effects_before := _effects()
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
	assert_int(_effects()).override_failure_message("a dodged hit makes particles or a sound").is_equal(effects_before)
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
	var effects_before := _effects()
	await _strike(levy.position, ENEMY_HURT_LAYER)
	assert_bool(_flashing(levy)).is_false()
	assert_float(Engine.time_scale).is_equal(1.0)
	assert_int(_effects()).is_equal(effects_before)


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
	var slowest := INF
	while _player.is_flinching() and ran < 60:
		slowest = minf(slowest, Vector2(_player.velocity.x, _player.velocity.z).length())
		await _frames(1)
		ran += 1
	assert_float(ran / HZ).is_between(0.2 - 2.0 / HZ, 0.2 + 2.0 / HZ)
	# His feet stopped, and go again
	assert_float(slowest).is_less(0.5)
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
		# His own steps: Engine.time_scale is already 0 after the step a blow lands in, which would go uncounted
		game_time += _player.get_physics_process_delta_time()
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


# The hit holds his answer back; it doesn't swallow the press
func test_an_attack_pressed_in_a_flinch_comes_as_it_ends() -> void:
	await _strike(_player.position)
	while Engine.time_scale == 0.0:
		await _frames(1)
	Input.action_press("attack_light")
	await _frames(2)
	Input.action_release("attack_light")
	assert_bool(_player.is_flinching()).is_true()
	assert_bool(_player.hitbox.is_active()).is_false()
	while _player.is_flinching():
		await _frames(1)
	await _frames(1)
	assert_float(_player._attack_timer).override_failure_message("the press was lost").is_greater(0.0)


# The flinch lays over the clip that plays: a committed heavy goes on, and his head and chest jolt
func test_flinch_moves_the_body_and_leaves_the_clip_alone() -> void:
	var skeleton := _player.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	var chest := skeleton.find_bone("UpperChest")
	await _press("attack_heavy")
	await _frames(COMMIT_FRAMES)
	await _strike(_player.position)
	assert_bool(_player.is_flinching()).is_true()
	assert_str(_player._anim_player.current_animation).is_equal("attack_cleave")
	var most := 0.0
	var drawn: Array[Quaternion] = [skeleton.get_bone_pose_rotation(chest)]
	skeleton.skeleton_updated.connect(func() -> void: drawn[0] = skeleton.get_bone_pose_rotation(chest))
	while _player.is_flinching():
		await get_tree().process_frame
		# Between frames the skeleton holds the clip's own pose again
		most = maxf(most, rad_to_deg(drawn[0].angle_to(skeleton.get_bone_pose_rotation(chest))))
	assert_float(most).override_failure_message("his chest moved %.1f degrees" % most).is_greater(4.0)


# The enemies' pale flash made a ghost of him: his is a dark warm red, thinner, so his clothes and face show through
func test_the_heros_flash_is_red_and_weaker() -> void:
	var levy := _levy(Vector3(5, BODY_Y, 0))
	var seen: Array[ShaderMaterial] = []
	for who: Node in [_player, levy]:
		var mesh := who.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
		who.get_node("HurtboxComponent").hurt.connect(
			func(_hitbox: HitboxComponent, _amount: int) -> void: seen.append(mesh.material_overlay)
		)
	await _strike(_player.position)
	await _strike(levy.position, ENEMY_HURT_LAYER)
	assert_int(seen.size()).is_equal(2)
	var his: Color = seen[0].get_shader_parameter(&"color")
	var theirs: Color = seen[1].get_shader_parameter(&"color")
	assert_float(his.r).is_greater(2.0 * maxf(his.g, his.b))
	assert_float(his.get_luminance()).is_less(0.5 * theirs.get_luminance())
	assert_float(HitFlash.HERO_STRENGTH).is_less(HitFlash.STRENGTH)


func test_a_killing_blow_is_no_flinch() -> void:
	await _strike(_player.position, PLAYER_HURT_LAYER, false, 9999)
	assert_bool(_player.is_flinching()).is_false()
	assert_str(_player._anim_player.current_animation).is_equal("death")
