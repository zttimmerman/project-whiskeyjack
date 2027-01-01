class_name Inventory
extends Resource

signal item_added(item: Item)
signal item_removed(item: Item)
signal equipment_changed(slot: String, item)  # item is Item or null

## The slots, which slot needs another filled first, and which of his sockets (data/rigs/player_sockets.tres) holds
## what's in a slot. The one place they're listed
const RULES := "res://data/gear/slots.json"
## What the hero has on at the start, in the order it goes on
const STARTING_CLOTHES: Array[String] = ["gambeson", "trousers", "greaves", "belt"]
## The blade in his hand at the start. It was part of his model once, so it adds nothing to his own attack
const STARTING_WEAPON := "levy_blade"
## What's left of his attack with nothing in his weapon slot. A share, so his own attack and every save stay as they are
const UNARMED_SHARE := 0.4
## The share of a blow his bare arms stop
const UNARMED_BLOCK := 0.25

static var _rules := {}

@export var capacity: int = 20

var items: Array[Item] = []

# Slot -> the Item worn there, or null
var equipment: Dictionary = _empty_slots()


func add_item(item: Item) -> bool:
	if is_full():
		return false
	items.append(item)
	emit_signal("item_added", item)
	return true


func remove_item(item: Item) -> bool:
	var idx := items.find(item)
	if idx == -1:
		return false
	items.remove_at(idx)
	emit_signal("item_removed", item)
	return true


# Equip an item, applying its stats_modifier to stats.
# Automatically unequips anything already in the target slot. Does nothing when it can't be worn (see slot_for).
func equip_item(item: Item, stats: CharacterStats) -> void:
	var slot := slot_for(item)
	if slot.is_empty() or not slot_needed_first(item).is_empty():
		return
	_take_off(slot, stats)
	equipment[slot] = item
	_apply_modifier(item.stats_modifier, stats, 1)
	emit_signal("equipment_changed", slot, item)


# Unequip the item in slot, reversing its stats_modifier. What needs that slot comes off with it: a belt with the chest.
func unequip_item(slot: String, stats: CharacterStats) -> void:
	var needs: Dictionary = _slot_rules()["needs"]
	for other: String in needs:
		if needs[other] == slot:
			unequip_item(other, stats)
	_take_off(slot, stats)


## The slot an item would be worn in, or "" when it can't be
func slot_for(item: Item) -> String:
	var slot := item.slot if item.type == Item.Type.ARMOR and item.slot else _slot_for_type(item.type)
	return slot if equipment.has(slot) else ""


## The empty slot that has to be filled before this can be worn, or ""
func slot_needed_first(item: Item) -> String:
	var need: String = _slot_rules()["needs"].get(slot_for(item), "")
	return need if need and equipment[need] == null else ""


## The pieces of gear his worn items show, for his model
func get_gear() -> Array[String]:
	var gear: Array[String] = []
	for slot: String in equipment:
		var item: Item = equipment[slot]
		if item and item.gear:
			gear.append(item.gear)
	return gear


## What his slots put in his hands, for his model: socket -> scene
func get_held() -> Dictionary:
	var held := {}
	var sockets: Dictionary = _slot_rules()["sockets"]
	for slot: String in sockets:
		var item: Item = equipment[slot]
		if item and item.held:
			held[sockets[slot]] = item.held
	return held


## What his light attack hits for: his whole attack with a weapon, UNARMED_SHARE of it with his fists
func attack_with(stats: CharacterStats) -> int:
	return stats.attack if equipment["weapon"] else roundi(stats.attack * UNARMED_SHARE)


## Whether the off hand's button blocks: with a shield there, or nothing. Anything else will have its own use
func off_hand_blocks() -> bool:
	return equipment["off_hand"] == null or has_shield()


func has_shield() -> bool:
	return equipment["off_hand"] != null and equipment["off_hand"].block > 0.0


## The share of a blow he stops: with his shield, else his weapon, else his arms
func block_share() -> float:
	if has_shield():
		return equipment["off_hand"].block
	return equipment["weapon"].block if equipment["weapon"] else UNARMED_BLOCK


## Puts the blade he starts with in his pack and in his hand. `counted` as in dress(): a hand that's taken keeps what it
## has
func arm(stats: CharacterStats, counted := false) -> void:
	var blade := _load_item(STARTING_WEAPON)
	items.append(blade)
	if not counted:
		equip_item(blade, stats)
	elif equipment["weapon"] == null:
		equipment["weapon"] = blade


## Puts the clothes he starts with in his pack and on him. With `counted`, the stats have their modifiers already, as an
## old save's do: a piece whose slot is taken stays in the pack, and its modifiers are taken back out
func dress(stats: CharacterStats, counted := false) -> void:
	for id in STARTING_CLOTHES:
		var item := _load_item(id)
		items.append(item)
		if not counted:
			equip_item(item, stats)
		elif equipment[item.slot] == null:
			equipment[item.slot] = item
		else:
			_apply_modifier(item.stats_modifier, stats, -1)


func _load_item(id: String) -> Item:
	return load("res://data/items/%s.tres" % id) as Item


func _take_off(slot: String, stats: CharacterStats) -> void:
	var item: Item = equipment.get(slot, null)
	if item == null:
		return
	_apply_modifier(item.stats_modifier, stats, -1)
	equipment[slot] = null
	emit_signal("equipment_changed", slot, null)


func has_item(item_id: String) -> bool:
	for item in items:
		if item.id == item_id:
			return true
	return false


func is_full() -> bool:
	return items.size() >= capacity


static func _slot_rules() -> Dictionary:
	if _rules.is_empty():
		_rules = JSON.parse_string(FileAccess.get_file_as_string(RULES))
	return _rules


static func _empty_slots() -> Dictionary:
	var slots := {}
	for slot: String in _slot_rules()["slots"]:
		slots[slot] = null
	return slots


# Returns the slot name for a given item type, or "" if not equippable.
func _slot_for_type(t: Item.Type) -> String:
	match t:
		Item.Type.WEAPON:
			return "weapon"
		Item.Type.ARMOR:
			return "chest"
	return ""


func _apply_modifier(mod: Dictionary, stats: CharacterStats, sign: int) -> void:
	if mod.has("attack"):
		stats.attack += int(mod["attack"]) * sign
	if mod.has("defense"):
		stats.defense += int(mod["defense"]) * sign
	if mod.has("speed"):
		stats.speed += float(mod["speed"]) * float(sign)
	if mod.has("max_hp"):
		var delta: int = int(mod["max_hp"]) * sign
		stats.max_hp += delta
		if sign > 0:
			stats.current_hp = mini(stats.current_hp + delta, stats.max_hp)
		stats.emit_signal("health_changed", stats.current_hp, stats.max_hp)
