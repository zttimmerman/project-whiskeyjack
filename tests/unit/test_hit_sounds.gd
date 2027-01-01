extends "res://tests/doubles/hit_case.gd"

# Which sound a blow makes (design bible §3, feedback on every hit): by what struck and what it struck, nothing for a
# blow dodged, no take twice running; and when the hero makes a noise himself.

const HitSounds := preload("res://scripts/combat/HitSounds.gd")
const HeroVoice := preload("res://scripts/combat/HeroVoice.gd")

const BLADE := HitboxComponent.Kind.BLADE
const FIST := HitboxComponent.Kind.FIST
const FLESH := HurtboxComponent.Body.FLESH
const BONE := HurtboxComponent.Body.BONE


# The sounds left in the world by blows, and not by him: his own players are his children
func _heard() -> Array[AudioStream]:
	var streams: Array[AudioStream] = []
	for player: AudioStreamPlayer3D in _world.find_children("*", "AudioStreamPlayer3D", true, false):
		streams.append(player.stream)
	return streams


func _strike_with(kind: HitboxComponent.Kind, at: Vector3, layer: int, damage: int = 5) -> void:
	# One frame ahead of the blow: _strike opens the hitbox before it hands it over
	child_entered_tree.connect(
		func(node: Node) -> void:
			if node is HitboxComponent:
				(node as HitboxComponent).kind = kind,
		CONNECT_ONE_SHOT
	)
	await _strike(at, layer, false, damage)


func _until_open(blow: HitboxComponent) -> void:
	for _i in 120:
		if blow.is_active():
			return
		await _frames(1)
	fail("the blow never came")


func test_each_blow_on_each_body_has_its_own_sound() -> void:
	var sounds: Array[AudioStream] = []
	for kind: HitboxComponent.Kind in [BLADE, FIST]:
		for body: HurtboxComponent.Body in [FLESH, BONE]:
			var sound := HitSounds.impact(kind, body)
			assert_object(sound).is_not_null()
			assert_array(sounds).not_contains([sound])
			sounds.append(sound)


func test_a_blade_and_a_fist_on_a_skeleton() -> void:
	for kind: HitboxComponent.Kind in [BLADE, FIST]:
		var levy := _levy(Vector3(5 + 3 * kind, BODY_Y, 0))
		await _strike_with(kind, levy.position, ENEMY_HURT_LAYER)
		assert_array(_heard()).contains([HitSounds.impact(kind, BONE)])
		assert_array(_heard()).not_contains([HitSounds.BONE_COLLAPSE])


func test_a_blade_on_the_hero_is_flesh() -> void:
	await _strike(_player.position)
	assert_array(_heard()).is_equal([HitSounds.impact(BLADE, FLESH)])


func test_his_fists_strike_as_fists() -> void:
	assert_int(_player.fist_hitbox.kind).is_equal(FIST)
	assert_int(_player.hitbox.kind).is_equal(BLADE)


func test_a_dodged_blow_is_silent() -> void:
	await _press_dodge()
	assert_bool(_player.hurtbox.invincible).is_true()
	await _strike(_player.position)
	assert_array(_heard()).is_empty()
	assert_bool(_player.voice.playing).is_false()


# It has no sound of its own yet, and it isn't steel in flesh
func test_a_blocked_blow_is_silent() -> void:
	Input.action_press("off_hand")
	await _frames(15)
	await _strike(_player.position + Vector3(0, 0, -0.6))
	Input.action_release("off_hand")
	assert_bool(_player.guard.is_recoiling()).is_true()
	assert_array(_heard()).is_empty()
	assert_bool(_player.voice.playing).is_false()


# Bones, and nobody's voice
func test_a_skeleton_falls_apart() -> void:
	var levy := _levy(Vector3(5, BODY_Y, 0))
	await _strike(levy.position, ENEMY_HURT_LAYER, false, 9999)
	assert_array(_heard()).contains_exactly_in_any_order([HitSounds.impact(BLADE, BONE), HitSounds.BONE_COLLAPSE])


func test_no_take_comes_twice_running() -> void:
	var sets: Array[AudioStream] = [HitSounds.FIST_SWING, HitSounds.BLADE_SWING, HeroVoice.EFFORT, HeroVoice.HURT]
	for kind: HitboxComponent.Kind in [BLADE, FIST]:
		for body: HurtboxComponent.Body in [FLESH, BONE]:
			sets.append(HitSounds.impact(kind, body))
	sets.append(_player.get_node("SFXFootstep").stream)
	for stream in sets:
		var takes := stream as AudioStreamRandomizer
		assert_object(takes).is_not_null()
		assert_int(takes.streams_count).override_failure_message(takes.resource_path).is_greater_equal(3)
		assert_int(takes.playback_mode).is_equal(AudioStreamRandomizer.PLAYBACK_RANDOM_NO_REPEATS)
		assert_float(takes.random_pitch).is_between(1.01, 1.12)
		for i in takes.streams_count:
			assert_object(takes.get_stream(i)).is_not_null()


func test_a_fist_and_a_blade_cut_the_air_differently() -> void:
	_player.inventory.unequip_item("weapon", _player.stats)
	await _press("attack_light")
	await _until_open(_player.fist_hitbox)
	assert_object(_player._sfx_swing.stream).is_same(HitSounds.FIST_SWING)
	assert_bool(_player._sfx_swing.playing).is_true()
	await _frames(60)
	_equip("levy_blade")
	await _press("attack_light")
	await _until_open(_player.hitbox)
	assert_object(_player._sfx_swing.stream).is_same(HitSounds.BLADE_SWING)


# Every heavy, and one light in three
func test_he_grunts_at_heavies_and_some_lights() -> void:
	var voice: HeroVoice = _player.voice
	var grunts: Array[bool] = []
	for heavy: bool in [false, false, false, true, false, false, false, true, true]:
		voice.stop()
		voice.effort(heavy)
		grunts.append(voice.playing)
	assert_array(grunts).is_equal([false, false, true, true, false, false, true, true, true])
	assert_object(voice.stream).is_same(HeroVoice.EFFORT)


func test_a_heavy_grunt_comes_with_the_blow_not_the_charge() -> void:
	Input.action_press("attack_heavy")
	await _frames(40)
	assert_bool(_player.is_charging()).is_true()
	assert_bool(_player.voice.playing).is_false()
	Input.action_release("attack_heavy")
	await _until_open(_player.hitbox)
	assert_bool(_player.voice.playing).is_true()


func test_a_hit_makes_him_cry_out() -> void:
	await _strike(_player.position)
	assert_object(_player.voice.stream).is_same(HeroVoice.HURT)
	assert_bool(_player.voice.playing).is_true()


func test_he_cries_out_at_most_once_in_a_while() -> void:
	var voice: HeroVoice = _player.voice
	voice.set_physics_process(false)
	voice.hurt()
	voice.stop()
	voice._physics_process(HeroVoice.HURT_GAP - 0.1)
	voice.hurt()
	assert_bool(voice.playing).override_failure_message("again inside the gap").is_false()
	voice._physics_process(0.2)
	voice.hurt()
	assert_bool(voice.playing).is_true()


# One mouth: pain cuts effort short, effort waits for pain, and death has the last word
func test_pain_over_effort_and_death_over_all() -> void:
	var voice: HeroVoice = _player.voice
	voice.effort(true)
	voice.hurt()
	assert_object(voice.stream).is_same(HeroVoice.HURT)
	voice.effort(true)
	assert_object(voice.stream).is_same(HeroVoice.HURT)
	voice.die()
	voice.hurt()
	voice.effort(true)
	assert_object(voice.stream).is_same(HeroVoice.DEATH)


func test_a_killing_blow_is_a_death_cry() -> void:
	await _strike(_player.position, PLAYER_HURT_LAYER, false, 9999)
	assert_object(_player.voice.stream).is_same(HeroVoice.DEATH)


# A hit that did nothing, such as one he blocked whole, doesn't hurt
func test_a_blow_that_takes_nothing_is_no_cry() -> void:
	_player.hurtbox.hurt.emit(_player.hitbox, 0)
	assert_bool(_player.voice.playing).is_false()
