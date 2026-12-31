extends GdUnitTestSuite

# What the inventory's list shows (scripts/inventory/PackList.gd): narrowed by kind or by slot, in which order, and how
# each item compares with what's worn.

const PackList := preload("res://scripts/inventory/PackList.gd")

var inventory: Inventory
var stats: CharacterStats
var sword: Item
var axe: Item
var club: Item
var mail: Item
var potion: Item
var key: Item


func before_test() -> void:
	inventory = Inventory.new()
	stats = CharacterStats.new()
	sword = _item("sword", Item.Type.WEAPON, {"attack": 5})
	axe = _item("axe", Item.Type.WEAPON, {"attack": 8, "defense": -1})
	club = _item("club", Item.Type.WEAPON, {"attack": 2})
	mail = _item("mail", Item.Type.ARMOR, {"defense": 4})
	potion = _item("potion", Item.Type.CONSUMABLE, {"heal": 30})
	key = _item("key", Item.Type.KEY, {})
	for item: Item in [key, potion, club, mail, sword, potion, axe]:
		inventory.add_item(item)
	inventory.equip_item(sword, stats)


func _item(id: String, type: Item.Type, modifier: Dictionary) -> Item:
	var item := Item.new()
	item.id = id
	item.name = id.capitalize()
	item.type = type
	item.stats_modifier = modifier
	return item


func test_everything_is_listed_once_by_kind_and_best_first() -> void:
	assert_array(PackList.of_kind(PackList.ALL, inventory)).contains_exactly([axe, sword, club, mail, potion, key])


func test_a_kind_shows_only_its_own() -> void:
	assert_array(PackList.of_kind(Item.Type.WEAPON, inventory)).contains_exactly([axe, sword, club])
	assert_array(PackList.of_kind(Item.Type.CONSUMABLE, inventory)).contains_exactly([potion])


func test_a_slot_shows_what_fits_it_best_first() -> void:
	assert_array(PackList.for_slot("weapon", inventory)).contains_exactly([axe, sword, club])
	assert_array(PackList.for_slot("chest", inventory)).contains_exactly([mail])
	assert_array(PackList.for_slot("boots", inventory)).is_empty()


func test_items_as_good_as_each_other_go_by_name() -> void:
	var blade := _item("blade", Item.Type.WEAPON, {"attack": 5})
	inventory.add_item(blade)
	assert_array(PackList.for_slot("weapon", inventory)).contains_exactly([axe, blade, sword, club])


func test_a_row_compares_with_what_is_worn() -> void:
	# By its kind's own number only: a row has no room to say which number is which
	assert_int(PackList.compare(axe, inventory)).is_equal(3)
	assert_int(PackList.compare(club, inventory)).is_equal(-3)
	assert_int(PackList.compare(mail, inventory)).is_equal(4)
	# Nothing to compare: worn already, or not something he wears
	assert_int(PackList.compare(sword, inventory)).is_equal(0)
	assert_int(PackList.compare(potion, inventory)).is_equal(0)


func test_looking_changes_nothing() -> void:
	var worn := inventory.equipment.duplicate()
	PackList.for_slot("weapon", inventory)
	PackList.compare(axe, inventory)
	assert_dict(inventory.equipment).is_equal(worn)
	assert_int(stats.attack).is_equal(15)
