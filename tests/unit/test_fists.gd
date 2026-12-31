extends GdUnitTestSuite

# With an empty weapon slot he fights with his fists (user, 2026-12-30): jab, cross, and a heavy hook. Weaker than any
# blade and shorter, each blow on the fist at its clip's contact mark (atk_hitbox_sync), a shield on his arm or not.

const PLAYER := "res://scenes/player/Player.tscn"
const BODY_Y := 0.9
const HZ := 60.0
const SYNC_FRAMES := 2  # atk_hitbox_sync
const BLOWS := {
	"jab": [["attack_light"], "attack_jab", "LeftHand"],
	"cross": [["attack_light", "attack_light"], "attack_cross", "RightHand"],
	"hook": [["attack_heavy"], "attack_hook", "RightHand"],
}

var player: CharacterBody3D
var fist: HitboxComponent


func before_test() -> void:
	var ground := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(80, 1, 80)
	shape.shape = box
	ground.add_child(shape)
	ground.position.y = -0.5
	add_child(auto_free(ground))
	player = (ResourceLoader.load(PLAYER, "", ResourceLoader.CACHE_MODE_IGNORE) as PackedScene).instantiate()
	player.stats = player.stats.duplicate()
	player.inventory = Inventory.new()
	player.position.y = BODY_Y
	add_child(auto_free(player))
	player.inventory.unequip_item("weapon", player.stats)
	fist = player.get_node("FistHitbox")
	await _frames(3)


func after_test() -> void:
	for action: String in ["attack_light", "attack_heavy"]:
		Input.action_release(action)
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func _frames(count: int) -> void:
	for _i in count:
		await get_tree().physics_frame


# Presses it and comes back on the first frame of the attack
func _press(action: String) -> void:
	Input.action_press(action)
	await _frames(2)
	Input.action_release(action)


# Attacks one after the other, each as soon as the last lets him. Ends as the last one starts
func _blow(actions: Array) -> void:
	for i in actions.size():
		await _press(actions[i])
		if i < actions.size() - 1:
			while player._attack_timer > 0.0:
				await _frames(1)


func _until_open() -> int:
	for frame in 60:
		if fist.is_active():
			return frame
		await _frames(1)
	return -1


func _take(id: String) -> void:
	var item := load("res://data/items/%s.tres" % id) as Item
	player.inventory.add_item(item)
	player.inventory.equip_item(item, player.stats)


func _reach(hitbox: HitboxComponent) -> float:
	var shape := hitbox.find_children("*", "CollisionShape3D", true, false)[0] as CollisionShape3D
	return -player.to_local(shape.global_position).z + (shape.shape as SphereShape3D).radius


func test_each_blow_plays_its_own_clip() -> void:
	for blow: String in BLOWS:
		await _blow(BLOWS[blow][0])
		assert_str(player._anim_player.current_animation).is_equal(BLOWS[blow][1])
		while player._swing_timer > 0.0 or player._combo_timer > 0.0:
			await _frames(1)


func test_atk_hitbox_sync_fists() -> void:
	for blow: String in BLOWS:
		await _blow(BLOWS[blow][0])
		var clip: Animation = player._anim_player.get_animation(BLOWS[blow][1])
		var opened := await _until_open()
		assert_float(float(opened)).override_failure_message(blow).is_equal_approx(
			clip.get_marker_time("contact") * HZ, SYNC_FRAMES
		)
		assert_bool(player.hitbox.is_active()).override_failure_message("the blade's hitbox opened").is_false()
		while player._swing_timer > 0.0 or player._combo_timer > 0.0:
			await _frames(1)


func test_the_blow_is_where_his_fist_is() -> void:
	var skeleton := player.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	for blow: String in BLOWS:
		await _blow(BLOWS[blow][0])
		await _until_open()
		await _frames(2)  # the drawn arm is up to a frame behind the clip's time
		var bone := skeleton.find_bone(BLOWS[blow][2])
		var hand := skeleton.global_transform * skeleton.get_bone_global_pose(bone).origin
		var off := hand.distance_to(fist.global_position)
		assert_float(off).override_failure_message("%s: %.2f m off his hand" % [blow, off]).is_less(0.2)
		(
			assert_float(_reach(fist))
			. override_failure_message("%s reaches %.2f m, a blade %.2f" % [blow, _reach(fist), _reach(player.hitbox)])
			. is_less(_reach(player.hitbox) - 0.05)
		)
		while player._swing_timer > 0.0 or player._combo_timer > 0.0:
			await _frames(1)


func test_a_fist_hits_whoever_is_in_front_of_him() -> void:
	var levy: CharacterBody3D = (load("res://scenes/enemies/BaseEnemy.tscn") as PackedScene).instantiate()
	levy.position = Vector3(0, BODY_Y, -1.1)
	add_child(auto_free(levy))
	levy.set_physics_process(false)
	await _frames(3)
	var taken: Array[int] = []
	levy.get_node("HurtboxComponent").hurt.connect(
		func(_by: HitboxComponent, amount: int) -> void: taken.append(amount)
	)
	await _blow(["attack_light"])
	while player._swing_timer > 0.0:
		await _frames(1)
	assert_int(taken.size()).is_equal(1)


# Even the hook does less than the light swing of the worst weapon there is
func test_fists_are_weaker_than_any_blade() -> void:
	var most := 0
	for blow: String in BLOWS:
		await _blow(BLOWS[blow][0])
		most = maxi(most, fist.damage)
		assert_bool(fist.is_heavy).is_equal(blow == "hook")
		while player._swing_timer > 0.0 or player._combo_timer > 0.0:
			await _frames(1)
	assert_int(most).is_greater(0)
	for file in DirAccess.get_files_at("res://data/items"):
		var item := load("res://data/items/" + file.trim_suffix(".remap")) as Item
		if item.type == Item.Type.WEAPON:
			player.inventory.equip_item(item, player.stats)
			assert_int(player.inventory.attack_with(player.stats)).override_failure_message(item.id).is_greater(most)


func test_what_he_hits_for_is_what_the_menu_says() -> void:
	await _press("attack_light")
	assert_int(fist.damage).is_equal(player.inventory.attack_with(player.stats))
	# His own attack is untouched, so blades and old saves keep their numbers
	assert_int(player.stats.attack).is_equal(10)
	_take("levy_blade")
	assert_int(player.inventory.attack_with(player.stats)).is_equal(10)


# The jab-to-roll handover is measured from the first moment he can roll
func test_he_cant_roll_before_the_handover_is_measured() -> void:
	var measured: Dictionary = preload("res://scripts/review/game_path.gd").NO_ROLL_BEFORE
	await _press("attack_light")
	assert_float(player._attack_timer).is_greater_equal(measured["attack_jab"] - 2.0 / HZ)


func test_a_fist_makes_no_sword_sound() -> void:
	await _press("attack_light")
	assert_bool(player._sfx_swing.playing).is_false()
	_take("levy_blade")
	while player._swing_timer > 0.0:
		await _frames(1)
	await _press("attack_light")
	assert_bool(player._sfx_swing.playing).is_true()


func test_he_punches_with_a_shield_on_his_arm() -> void:
	_take("shield_wooden")
	for blow: String in BLOWS:
		await _blow(BLOWS[blow][0])
		assert_str(player._anim_player.current_animation).is_equal(BLOWS[blow][1])
		assert_int(await _until_open()).override_failure_message(blow).is_greater(0)
		assert_int(player.find_children("Socket_forearm_l", "BoneAttachment3D", true, false).size()).is_equal(1)
		while player._swing_timer > 0.0 or player._combo_timer > 0.0:
			await _frames(1)
