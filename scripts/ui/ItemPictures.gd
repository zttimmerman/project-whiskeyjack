extends RefCounted

## The picture a menu shows for an item or a gear slot: the item's own `icon` (scripts/tools/make_item_icons.gd), else
## the plain symbol of the slot it's worn in or of its kind (scripts/tools/ui_symbols.py).

const PackList := preload("res://scripts/inventory/PackList.gd")
const SYMBOLS := "res://assets/textures/ui/symbols/%s.png"
const KINDS := {Item.Type.CONSUMABLE: "supplies", Item.Type.KEY: "keys"}


static func of_item(item: Item) -> Texture2D:
	if item.icon:
		return item.icon
	return _symbol(KINDS[item.type]) if KINDS.has(item.type) else of_slot(PackList.slot_for(item))


## "ring_left" takes the ring's symbol; a slot nobody drew one for gets a plain mark
static func of_slot(slot: String) -> Texture2D:
	return _symbol(slot)


static func _symbol(symbol: String) -> Texture2D:
	for file: String in [symbol, symbol.get_slice("_", 0)]:
		if ResourceLoader.exists(SYMBOLS % file):
			return load(SYMBOLS % file)
	return load(SYMBOLS % "other")
