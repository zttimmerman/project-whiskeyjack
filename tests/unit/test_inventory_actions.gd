extends GdUnitTestSuite

# The rules behind the inventory menu (scripts/inventory/InventoryActions.gd): what the main action does to an item,
# what dropping does, and the preview, which must equal what then happens.

const Actions := preload("res://scripts/inventory/InventoryActions.gd")

var inventory: Inventory
var stats: CharacterStats
var sword: Item
var axe: Item
var mail: Item
var potion: Item
var key: Item


func before_test() -> void:
	inventory = Inventory.new()
	stats = CharacterStats.new()
	sword = _item("sword", Item.Type.WEAPON, {"attack": 5})
	axe = _item("axe", Item.Type.WEAPON, {"attack": 8, "defense": -1})
	mail = _item("mail", Item.Type.ARMOR, {"defense": 4, "max_hp": 20})
	potion = _item("potion", Item.Type.CONSUMABLE, {"heal": 30})
	key = _item("key", Item.Type.KEY, {})
	for item: Item in [sword, axe, mail, potion, key]:
		inventory.add_item(item)


func _item(id: String, type: Item.Type, modifier: Dictionary) -> Item:
	var item := Item.new()
	item.id = id
	item.name = id.capitalize()
	item.type = type
	item.stats_modifier = modifier
	return item


func _numbers(of: CharacterStats) -> Array:
	return [of.level, of.current_hp, of.max_hp, of.attack, of.defense, of.speed]


func test_the_main_action_fits_the_item() -> void:
	inventory.equip_item(sword, stats)
	stats.current_hp = 50
	assert_int(Actions.main_action(sword, inventory, stats)).is_equal(Actions.Kind.UNEQUIP)
	assert_int(Actions.main_action(axe, inventory, stats)).is_equal(Actions.Kind.EQUIP)
	assert_int(Actions.main_action(potion, inventory, stats)).is_equal(Actions.Kind.USE)
	assert_int(Actions.main_action(key, inventory, stats)).is_equal(Actions.Kind.NONE)


# A potion that would heal nothing isn't drunk for nothing
func test_a_potion_does_nothing_at_full_health() -> void:
	assert_int(Actions.main_action(potion, inventory, stats)).is_equal(Actions.Kind.NONE)
	assert_bool(Actions.act(potion, inventory, stats)).is_false()
	assert_bool(inventory.has_item("potion")).is_true()


func test_acting_equips_unequips_and_uses() -> void:
	assert_bool(Actions.act(sword, inventory, stats)).is_true()
	assert_int(stats.attack).is_equal(15)
	assert_object(inventory.equipment["weapon"]).is_same(sword)
	assert_bool(Actions.act(sword, inventory, stats)).is_true()
	assert_int(stats.attack).is_equal(10)
	assert_object(inventory.equipment["weapon"]).is_null()
	stats.current_hp = 50
	assert_bool(Actions.act(potion, inventory, stats)).is_true()
	assert_int(stats.current_hp).is_equal(80)
	assert_bool(inventory.has_item("potion")).is_false()


func test_a_preview_changes_nothing() -> void:
	inventory.equip_item(sword, stats)
	stats.current_hp = 50
	var numbers := _numbers(stats)
	var worn := inventory.equipment.duplicate()
	var carried := inventory.items.duplicate()
	var heard: Array[int] = []
	stats.health_changed.connect(func(hp: int, _max_hp: int) -> void: heard.append(hp))
	for item: Item in carried:
		Actions.preview(item, inventory, stats)
	assert_array(_numbers(stats)).is_equal(numbers)
	assert_dict(inventory.equipment).is_equal(worn)
	assert_array(inventory.items).is_equal(carried)
	assert_array(heard).is_empty()


func test_the_preview_for_an_empty_and_a_filled_slot() -> void:
	assert_int(Actions.preview(sword, inventory, stats).stats.attack).is_equal(15)
	inventory.equip_item(sword, stats)
	var swap: Dictionary = Actions.preview(axe, inventory, stats)
	assert_int(swap.stats.attack).is_equal(18)
	assert_int(swap.stats.defense).is_equal(4)
	assert_str(swap.slot).is_equal("weapon")
	assert_object(swap.replaces).is_same(sword)
	var off: Dictionary = Actions.preview(sword, inventory, stats)
	assert_int(off.stats.attack).is_equal(10)
	assert_str(off.slot).is_equal("weapon")
	assert_object(off.replaces).is_null()


func test_the_preview_is_what_then_happens() -> void:
	inventory.equip_item(sword, stats)
	stats.current_hp = 85
	for item: Item in [axe, mail, potion, mail, axe]:
		var expected := _numbers(Actions.preview(item, inventory, stats).stats)
		assert_bool(Actions.act(item, inventory, stats)).is_true()
		assert_array(_numbers(stats)).override_failure_message(item.id).is_equal(expected)


func test_dropping_takes_one_and_takes_it_off_first() -> void:
	inventory.equip_item(sword, stats)
	assert_bool(Actions.drop(sword, inventory, stats)).is_true()
	assert_int(stats.attack).is_equal(10)
	assert_object(inventory.equipment["weapon"]).is_null()
	assert_bool(inventory.has_item("sword")).is_false()


# load() gives every copy of an item as the same object
func test_dropping_a_spare_leaves_the_worn_one_on() -> void:
	inventory.add_item(sword)
	inventory.equip_item(sword, stats)
	assert_bool(Actions.drop(sword, inventory, stats)).is_true()
	assert_int(stats.attack).is_equal(15)
	assert_object(inventory.equipment["weapon"]).is_same(sword)
	assert_int(inventory.items.count(sword)).is_equal(1)


func test_key_items_are_never_dropped() -> void:
	assert_bool(Actions.drop(key, inventory, stats)).is_false()
	assert_bool(inventory.has_item("key")).is_true()
