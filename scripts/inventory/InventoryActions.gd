extends RefCounted

## What the player can do with an item he carries: the one main action that fits it, and dropping it. The preview runs
## the same action on copies, so what the menu promises is what then happens, whatever the rules become.

enum Kind { NONE, EQUIP, UNEQUIP, USE }


## The slot an item is worn in, or ""
static func slot_of(item: Item, inventory: Inventory) -> String:
	for slot: String in inventory.equipment:
		if inventory.equipment[slot] == item:
			return slot
	return ""


## NONE while acting would do nothing: a key item, a potion that wouldn't help now, or a belt with nothing under it
static func main_action(item: Item, inventory: Inventory, stats: CharacterStats) -> Kind:
	match item.type:
		Item.Type.WEAPON, Item.Type.ARMOR:
			if not slot_of(item, inventory).is_empty():
				return Kind.UNEQUIP
			var can_wear := not inventory.slot_for(item).is_empty() and inventory.slot_needed_first(item).is_empty()
			return Kind.EQUIP if can_wear else Kind.NONE
		Item.Type.CONSUMABLE:
			var after: CharacterStats = stats.duplicate()
			return Kind.USE if item.use(after) and _numbers(after) != _numbers(stats) else Kind.NONE
	return Kind.NONE


## Does the main action. False when there was nothing to do
static func act(item: Item, inventory: Inventory, stats: CharacterStats) -> bool:
	match main_action(item, inventory, stats):
		Kind.EQUIP:
			inventory.equip_item(item, stats)
		Kind.UNEQUIP:
			inventory.unequip_item(slot_of(item, inventory), stats)
		Kind.USE:
			item.use(stats)
			inventory.remove_item(item)
		_:
			return false
	return true


## Key items stay: a quest may need them
static func can_drop(item: Item) -> bool:
	return item.type != Item.Type.KEY


## Takes one out of the inventory, first off if it's worn and he has no spare. The caller puts it in the world
static func drop(item: Item, inventory: Inventory, stats: CharacterStats) -> bool:
	if not can_drop(item) or not inventory.items.has(item):
		return false
	var slot := slot_of(item, inventory)
	if not slot.is_empty() and inventory.items.count(item) == 1:
		inventory.unequip_item(slot, stats)
	return inventory.remove_item(item)


## What the main action would lead to, with nothing changed: {"stats": CharacterStats after it, "slot": the slot it
## fills or empties, or "", "replaces": the Item it would push out, or null, "attack": what he'd hit for}
static func preview(item: Item, inventory: Inventory, stats: CharacterStats) -> Dictionary:
	var stats_after: CharacterStats = stats.duplicate()  # a copy has no listeners
	var after: Inventory = inventory.duplicate()
	after.items = inventory.items.duplicate()
	after.equipment = inventory.equipment.duplicate()
	act(item, after, stats_after)
	var slot := slot_of(item, inventory)
	var replaces: Item = null
	if slot.is_empty():
		slot = slot_of(item, after)
		replaces = inventory.equipment.get(slot)
	return {"stats": stats_after, "slot": slot, "replaces": replaces, "attack": after.attack_with(stats_after)}


static func _numbers(stats: CharacterStats) -> Array:
	return [stats.max_hp, stats.current_hp, stats.attack, stats.defense, stats.speed, stats.level, stats.experience]
