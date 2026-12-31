class_name Item
extends Resource

enum Type { WEAPON, ARMOR, CONSUMABLE, KEY }

@export var id: String = ""
@export var name: String = ""
@export var description: String = ""
@export var icon: Texture2D
@export var type: Type = Type.CONSUMABLE
@export var stats_modifier: Dictionary = {}
## Where armour is worn, one of data/gear/slots.json's slots; without one it goes on the chest
@export var slot: String = ""
## The piece the hero shows while it's worn, one of data/gear/pieces.json's (scenes/player/GearModel.gd)
@export var gear: String = ""


# Returns true if the item was consumed (only for CONSUMABLE type).
func use(stats: CharacterStats) -> bool:
	if type != Type.CONSUMABLE:
		return false
	if stats_modifier.has("heal"):
		stats.heal(int(stats_modifier["heal"]))
	return true
