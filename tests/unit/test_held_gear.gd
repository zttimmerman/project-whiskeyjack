extends GdUnitTestSuite

# What the hero holds is what his weapon and off-hand slots say (Item.held, data/gear/slots.json), in the game and in
# the menu's picture. He starts with the blade he always held, and an empty hand can't attack.

const PLAYER := "res://scenes/player/Player.tscn"
const HeroView := preload("res://scenes/ui/HeroView.gd")
const STARTING_ATTACK := 10  # what he hit for while the blade was part of his model

var player: CharacterBody3D
var model: Node3D


func before_test() -> void:
	# Its own stats and pack: every Player.tscn shares the scene's, which another suite's player may have changed
	player = (ResourceLoader.load(PLAYER, "", ResourceLoader.CACHE_MODE_IGNORE) as PackedScene).instantiate()
	player.stats = player.stats.duplicate()
	player.inventory = Inventory.new()
	auto_free(player)
	add_child(player)
	model = player.get_node("PlayerModel")
	await get_tree().process_frame


func after_test() -> void:
	for action: String in ["attack_light", "attack_heavy"]:
		Input.action_release(action)
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func _item(id: String) -> Item:
	for item: Item in player.inventory.items:
		if item.id == id:
			return item
	return null


func _take(id: String) -> Item:
	var item := load("res://data/items/%s.tres" % id) as Item
	player.inventory.add_item(item)
	return item


# The scenes on his bones, by the socket they hang on
func _held(of: Node) -> Dictionary:
	var held := {}
	for hook: BoneAttachment3D in of.find_children("Socket_*", "BoneAttachment3D", true, false):
		assert_int(hook.get_child_count()).is_equal(1)
		held[String(hook.name).trim_prefix("Socket_")] = hook.get_child(0).scene_file_path
	return held


func test_he_starts_with_the_blade_in_his_hand_and_in_its_slot() -> void:
	assert_object(player.inventory.equipment["weapon"]).is_same(_item("levy_blade"))
	assert_dict(_held(model)).is_equal({"hand_r": "res://scenes/props/HeldLevyBlade.tscn"})
	assert_int(player.stats.attack).is_equal(STARTING_ATTACK)


func test_the_iron_sword_waits_in_the_pack_as_an_upgrade() -> void:
	var before: int = player.stats.attack
	player.inventory.equip_item(_item("sword_iron"), player.stats)
	assert_int(player.stats.attack).is_greater(before)
	assert_dict(_held(model)).is_equal({"hand_r": "res://scenes/props/HeldArmingSword.tscn"})


func test_unequipping_empties_the_hand() -> void:
	player.inventory.unequip_item("weapon", player.stats)
	assert_dict(_held(model)).is_empty()


func test_the_shield_goes_on_his_other_arm_and_comes_off() -> void:
	player.inventory.equip_item(_take("shield_wooden"), player.stats)
	assert_str(player.inventory.equipment["chest"].id).is_equal("gambeson")
	var held := _held(model)
	assert_array(held.keys()).contains_exactly_in_any_order(["hand_r", "forearm_l"])
	assert_str(held["forearm_l"]).is_equal("res://scenes/props/HeldRoundShield.tscn")
	player.inventory.unequip_item("off_hand", player.stats)
	assert_array(_held(model).keys()).contains_exactly(["hand_r"])


# A loaded save fills the slots without a signal, then asks for this
func test_showing_his_gear_puts_the_right_thing_in_his_hand() -> void:
	player.inventory.equipment["weapon"] = _item("sword_iron")
	player.show_gear()
	assert_dict(_held(model)).is_equal({"hand_r": "res://scenes/props/HeldArmingSword.tscn"})


func test_the_fill_light_reaches_what_he_holds() -> void:
	player.inventory.equip_item(_item("sword_iron"), player.stats)
	player.inventory.equip_item(_take("shield_wooden"), player.stats)
	for hook: Node in model.find_children("Socket_*", "BoneAttachment3D", true, false):
		for mesh: MeshInstance3D in hook.find_children("*", "MeshInstance3D", true, false):
			assert_int(mesh.layers).override_failure_message(str(hook.name)).is_equal(3)


func test_the_menus_picture_holds_the_same() -> void:
	var view: TextureRect = auto_free(HeroView.new())
	add_child(view)
	for id: String in ["levy_blade", "sword_iron", ""]:
		if id:
			player.inventory.equip_item(_item(id), player.stats)
		else:
			player.inventory.unequip_item("weapon", player.stats)
		view.show_model(player)
		assert_dict(_held(view)).override_failure_message(id).is_equal(_held(model))


func test_an_empty_hand_cant_attack() -> void:
	for action: String in ["attack_light", "attack_heavy"]:
		player.inventory.unequip_item("weapon", player.stats)
		await _press(action)
		assert_float(player.get("_swing_timer")).override_failure_message(action).is_equal(0.0)
		player.inventory.equip_item(_item("levy_blade"), player.stats)
		await _press(action)
		assert_float(player.get("_swing_timer")).override_failure_message(action).is_greater(0.0)
		player.set("_swing_timer", 0.0)
		player.set("_attack_timer", 0.0)


func _press(action: String) -> void:
	Input.action_press(action)
	await get_tree().physics_frame
	await get_tree().physics_frame
	Input.action_release(action)
	await get_tree().physics_frame


# Every weapon and everything for the off hand names a model to hold
func test_every_item_for_a_hand_has_a_model() -> void:
	for file in DirAccess.get_files_at("res://data/items"):
		var item := load("res://data/items/" + file.trim_suffix(".remap")) as Item
		if player.inventory.slot_for(item) in ["weapon", "off_hand"]:
			assert_object(item.held).override_failure_message(item.id).is_not_null()
