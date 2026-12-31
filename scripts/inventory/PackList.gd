extends RefCounted

## What the inventory's list shows and in what order: the pack narrowed to one kind, or to what fits a slot. Copies of
## an item are the same object and share a place.

const ALL := -1
const KINDS: Array[Item.Type] = [Item.Type.WEAPON, Item.Type.ARMOR, Item.Type.CONSUMABLE, Item.Type.KEY]
## What makes one of its kind better than another, the first that differs deciding
const WORTH := {
	Item.Type.WEAPON: ["attack", "defense", "max_hp"],
	Item.Type.ARMOR: ["defense", "max_hp", "attack"],
	Item.Type.CONSUMABLE: ["heal"],
	Item.Type.KEY: [],
}


## One of `kind` (an Item.Type), or everything kind by kind; the best of each first
static func of_kind(kind: int, inventory: Inventory) -> Array[Item]:
	return _sorted(inventory, func(item: Item) -> bool: return kind == ALL or item.type == kind)


## What could be worn in `slot`, best first
static func for_slot(slot: String, inventory: Inventory) -> Array[Item]:
	return _sorted(inventory, func(item: Item) -> bool: return slot_for(item) == slot)


## The slot an item would go in, or "". Asked of an Inventory by equipping it on an empty one, so the rule stays there
static func slot_for(item: Item) -> String:
	var trial := Inventory.new()
	# gear-to-ship gives Inventory this question itself: a belt can't be equipped on an empty one. Then only this stays
	if trial.has_method(&"slot_for"):
		return trial.call(&"slot_for", item)
	trial.equip_item(item, CharacterStats.new())
	for slot: String in trial.equipment:
		if trial.equipment[slot] == item:
			return slot
	return ""


## What wearing it instead would add to its kind's own number, a weapon's attack or armour's defence. 0 for what's worn
## already, or can't be
static func compare(item: Item, inventory: Inventory) -> int:
	var slot := slot_for(item)
	var worn: Item = inventory.equipment.get(slot)
	if slot.is_empty() or worn == item:
		return 0
	var stat: String = WORTH[item.type][0]
	return _number(item, stat) - (_number(worn, stat) if worn else 0)


static func _number(item: Item, stat: String) -> int:
	return int(item.stats_modifier.get(stat, 0))


static func _sorted(inventory: Inventory, wanted: Callable) -> Array[Item]:
	var seen := {}
	var list: Array[Item] = []
	for item in inventory.items:
		if not seen.has(item) and wanted.call(item):
			seen[item] = true
			list.append(item)
	list.sort_custom(_goes_before)
	return list


static func _goes_before(a: Item, b: Item) -> bool:
	if a.type != b.type:
		return KINDS.find(a.type) < KINDS.find(b.type)
	for stat: String in WORTH[a.type]:
		if _number(a, stat) != _number(b, stat):
			return _number(a, stat) > _number(b, stat)
	return a.name.naturalnocasecmp_to(b.name) < 0
