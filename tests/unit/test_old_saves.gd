extends "res://tests/doubles/save_case.gd"

# Saves from before a slot or an item existed: nothing he had is lost, and he loads dressed and armed


# Saves from before there were trousers and belts hold three armour slots and stats that include his clothes' defence
func test_a_save_from_before_the_new_slots_loads_dressed() -> void:
	player.inventory.add_item(load(SWORD))
	player.inventory.add_item(load(SHIELD))
	saves.save_game()
	var old := _read_save()
	old.player.inventory.equipment = {"weapon": "sword_iron", "helmet": "", "chest": "", "boots": ""}
	old.player.stats.defense = 5
	_write_save(old)
	saves.load_game()
	assert_int(player.stats.defense).is_equal(5)
	assert_str(player.inventory.equipment["weapon"].id).is_equal("sword_iron")
	for slot: String in ["chest", "legs", "boots", "belt"]:
		assert_object(player.inventory.equipment[slot]).override_failure_message(slot).is_not_null()
		assert_bool(player.inventory.items.has(player.inventory.equipment[slot])).is_true()
	assert_object(player.inventory.equipment["helmet"]).is_null()
	# He had the blade in his hand whatever the slot said, so it's his: here in the pack, behind the sword
	assert_bool(player.inventory.has_item("levy_blade")).is_true()


# What he wore then stays on; the gambeson he'd have to take off for it goes in the pack, and its defence with it
func test_an_old_saves_chest_piece_stays_on() -> void:
	player.inventory.add_item(load(TUNIC))
	saves.save_game()
	var old := _read_save()
	old.player.inventory.equipment = {"weapon": "", "helmet": "", "chest": "tunic_wool", "boots": ""}
	old.player.stats.defense = 6
	_write_save(old)
	saves.load_game()
	assert_str(player.inventory.equipment["chest"].id).is_equal("tunic_wool")
	assert_bool(player.inventory.has_item("gambeson")).is_true()
	assert_int(player.stats.defense).is_equal(3)


# The blade used to be part of his model, so an empty slot still showed it: nobody loads with an empty hand
func test_a_save_from_before_the_blade_was_an_item_puts_it_in_his_hand() -> void:
	player.stats.attack = 10
	saves.save_game()
	var old := _read_save()
	old.player.inventory.equipment = _slots_before_the_off_hand({"chest": ""})
	_write_save(old)
	saves.load_game()
	assert_str(player.inventory.equipment["weapon"].id).is_equal("levy_blade")
	assert_bool(player.inventory.items.has(player.inventory.equipment["weapon"])).is_true()
	assert_int(player.stats.attack).is_equal(10)
	# Saving and loading again never gives him a second one
	saves.save_game()
	saves.load_game()
	assert_int(player.inventory.items.size()).is_equal(1)


# An empty hand in a save that knows the blade is his choice (test_a_new_save_keeps_empty_slots_empty). The shield was
# worn on the chest then, over nothing: it moves to his arm, and the gambeson it showed goes on for real
func test_an_old_saves_shield_moves_to_the_off_hand() -> void:
	for id: String in ["gambeson", "belt", "shield_wooden"]:
		player.inventory.add_item(load("res://data/items/%s.tres" % id))
	saves.save_game()
	var old := _read_save()
	old.player.inventory.equipment = _slots_before_the_off_hand({"chest": "shield_wooden", "belt": "belt"})
	old.player.stats.defense = 6
	_write_save(old)
	saves.load_game()
	assert_str(player.inventory.equipment["off_hand"].id).is_equal("shield_wooden")
	assert_str(player.inventory.equipment["chest"].id).is_equal("gambeson")
	assert_str(player.inventory.equipment["belt"].id).is_equal("belt")
	assert_int(player.stats.defense).is_equal(9)


func test_an_old_saves_shield_leaves_no_belt_over_a_bare_chest() -> void:
	for id: String in ["belt", "shield_wooden"]:
		player.inventory.add_item(load("res://data/items/%s.tres" % id))
	saves.save_game()
	var old := _read_save()
	old.player.inventory.equipment = _slots_before_the_off_hand({"chest": "shield_wooden", "belt": "belt"})
	_write_save(old)
	saves.load_game()
	assert_object(player.inventory.equipment["chest"]).is_null()
	assert_object(player.inventory.equipment["belt"]).is_null()
	assert_bool(player.inventory.has_item("belt")).is_true()


# Older still: no trousers or belts either
func test_the_oldest_saves_shield_moves_too_and_he_loads_dressed() -> void:
	player.inventory.add_item(load(SHIELD))
	saves.save_game()
	var old := _read_save()
	old.player.inventory.equipment = {"weapon": "", "helmet": "", "chest": "shield_wooden", "boots": ""}
	old.player.stats.defense = 9
	_write_save(old)
	saves.load_game()
	assert_str(player.inventory.equipment["off_hand"].id).is_equal("shield_wooden")
	assert_str(player.inventory.equipment["chest"].id).is_equal("gambeson")
	assert_str(player.inventory.equipment["weapon"].id).is_equal("levy_blade")
	assert_int(player.stats.defense).is_equal(9)


func _slots_before_the_off_hand(worn: Dictionary) -> Dictionary:
	var slots := {"weapon": "", "helmet": "", "chest": "", "legs": "", "boots": "", "belt": ""}
	slots.merge(worn, true)
	return slots


# Undressed is a choice in a save that knows the slots
func test_a_new_save_keeps_empty_slots_empty() -> void:
	saves.save_game()
	saves.load_game()
	for slot: String in player.inventory.equipment:
		assert_object(player.inventory.equipment[slot]).override_failure_message(slot).is_null()


func test_a_slot_the_game_no_longer_has_is_ignored() -> void:
	player.inventory.add_item(load(SWORD))
	saves.save_game()
	var odd := _read_save()
	odd.player.inventory.equipment["tail"] = "sword_iron"
	_write_save(odd)
	saves.load_game()
	assert_bool(player.inventory.equipment.has("tail")).is_false()
