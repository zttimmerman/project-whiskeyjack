extends StaticBody3D

## A world pickup: an item lying in the level, taken with interact (design bible §4: a payoff in
## sight after a fight). Player.interact() takes the nearest such thing he
## faces (scripts/interaction/InteractFinder.gd). Taking it adds the item to the player's
## inventory and records it with SaveManager (a loaded save removes it again); a full inventory
## leaves it where it is. Placed outside the level's NavigationRegion3D, so the navmesh never
## depends on it.

signal picked_up(item: Item)

@export var item: Item

var _taken: bool = false


func interact_prompt() -> String:
	return "Take %s" % item.name


# Not with a full inventory: taking it would do nothing
func can_interact() -> bool:
	if _taken or item == null:
		return false
	var player := get_tree().get_first_node_in_group("player")
	var inventory: Inventory = player.get("inventory") if player else null
	return inventory != null and not inventory.is_full()


func interact() -> void:
	if _taken or item == null:
		return
	var player := get_tree().get_first_node_in_group("player")
	if player == null:
		return
	var inventory: Inventory = player.get("inventory")
	if inventory == null or not inventory.add_item(item):
		return
	_taken = true
	EventLog.log_event("item_picked_up", {"actor": EventLog.label(player), "item": item.id})
	SaveManager.record_pickup_taken(self)
	picked_up.emit(item)
	remove_from_group("pickup")
	queue_free()
