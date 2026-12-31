extends GdUnitTestSuite

# The slots and what may be worn together (data/gear/slots.json, read by Inventory.gd): each piece goes in the slot it
# names, a belt needs something on the chest, and swapping keeps what still fits.

const Actions := preload("res://scripts/inventory/InventoryActions.gd")
const SLOTS := ["weapon", "helmet", "chest", "legs", "boots", "belt", "off_hand"]  # the user, 2026-12-30

var inventory: Inventory
var stats: CharacterStats


func before_test() -> void:
	inventory = Inventory.new()
	stats = CharacterStats.new()


func _armour(slot: String, defense := 1) -> Item:
	var item := Item.new()
	item.id = "%s_%d" % [slot, defense]
	item.type = Item.Type.ARMOR
	item.slot = slot
	item.stats_modifier = {"defense": defense}
	inventory.add_item(item)
	return item


func test_the_slots_are_the_ones_decided() -> void:
	assert_array(inventory.equipment.keys()).contains_exactly(SLOTS)


func test_each_piece_goes_in_the_slot_it_names() -> void:
	for slot: String in ["helmet", "chest", "legs", "boots", "belt", "off_hand"]:
		var item := _armour(slot)
		inventory.equip_item(item, stats)
		assert_object(inventory.equipment[slot]).override_failure_message(slot).is_same(item)
	assert_int(stats.defense).is_equal(11)


func test_armour_that_names_no_slot_goes_on_the_chest() -> void:
	inventory.equip_item(_armour(""), stats)
	assert_object(inventory.equipment["chest"]).is_not_null()


func test_an_unknown_slot_cant_be_worn() -> void:
	var item := _armour("tail")
	inventory.equip_item(item, stats)
	assert_bool(inventory.equipment.has("tail")).is_false()
	assert_int(stats.defense).is_equal(5)
	assert_int(Actions.main_action(item, inventory, stats)).is_equal(Actions.Kind.NONE)


func test_a_belt_needs_something_on_the_chest() -> void:
	var belt := _armour("belt")
	assert_str(inventory.slot_needed_first(belt)).is_equal("chest")
	assert_int(Actions.main_action(belt, inventory, stats)).is_equal(Actions.Kind.NONE)
	inventory.equip_item(belt, stats)
	assert_object(inventory.equipment["belt"]).is_null()
	assert_int(stats.defense).is_equal(5)
	inventory.equip_item(_armour("chest"), stats)
	assert_str(inventory.slot_needed_first(belt)).is_empty()
	inventory.equip_item(belt, stats)
	assert_object(inventory.equipment["belt"]).is_same(belt)


func test_taking_off_the_chest_takes_off_the_belt() -> void:
	inventory.equip_item(_armour("chest", 3), stats)
	inventory.equip_item(_armour("belt", 2), stats)
	inventory.unequip_item("chest", stats)
	assert_object(inventory.equipment["belt"]).is_null()
	assert_int(stats.defense).is_equal(5)


func test_changing_the_chest_keeps_the_belt() -> void:
	var belt := _armour("belt", 2)
	inventory.equip_item(_armour("chest", 3), stats)
	inventory.equip_item(belt, stats)
	inventory.equip_item(_armour("chest", 4), stats)
	assert_object(inventory.equipment["belt"]).is_same(belt)
	assert_int(stats.defense).is_equal(11)


# Every piece of armour in the game names its slot and shows a model made for that slot. What goes on the off hand is
# held, not worn (test_held_gear.gd)
func test_every_armour_item_shows_a_piece_of_its_slot() -> void:
	var pieces: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/gear/pieces.json"))
	for file in DirAccess.get_files_at("res://data/items"):
		var item := load("res://data/items/" + file.trim_suffix(".remap")) as Item
		if item.type != Item.Type.ARMOR or item.slot == "off_hand":
			continue
		(
			assert_bool(pieces.has(item.gear))
			. override_failure_message("%s: no piece '%s'" % [item.id, item.gear])
			. is_true()
		)
		assert_str(pieces[item.gear]["slot"]).override_failure_message(item.id).is_equal(item.slot)
		assert_bool(ResourceLoader.exists("res://assets/meshes/%s.glb" % item.gear)).is_true()
