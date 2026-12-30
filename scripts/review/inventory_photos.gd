extends Node

# Review photos of the inventory menu, the HUD and the pause menu in Level 1. Windowed, one launch per window size:
#   scripts/tools/quiet_godot.sh <godot> --path . --resolution 1280x720 \
#       res://scripts/review/inventory_photos.tscn -- --save-slot=photos <out dir> <720|1080>
# Writes <shot>_<size>.png: hud, start (his real first items), replace (an axe over a worn sword), potion, key, full
# (twenty items, long names and texts, nine slots), full_end, long (its longest text), empty, dropped (three things on the floor) and pause.
# The extra items are made here, not game items. Prints the frame time with and without the hero's picture.

const LEVEL := "res://scenes/world/Level1.tscn"
const SETTLE := 60
const LONG_TEXT := (
	"A blade made for a taller man, kept oiled by nine keepers and left to rust by the tenth. The grip has been "
	+ "wrapped again and again, and the last strip is a scrap of teal cloth from an officer's cloak."
)

var _out := ""
var _size := ""
var _menu: Control
var _player: CharacterBody3D
var _inventory: Inventory
var _stats: CharacterStats


func _ready() -> void:
	var args: Array = Array(OS.get_cmdline_user_args()).filter(func(a: String) -> bool: return not a.begins_with("--"))
	_out = args[0]
	_size = args[1]
	process_mode = Node.PROCESS_MODE_ALWAYS
	DirAccess.make_dir_recursive_absolute(_out)
	var level := (load(LEVEL) as PackedScene).instantiate()
	level.process_mode = Node.PROCESS_MODE_PAUSABLE
	add_child(level)
	_player = level.get_node("Player")
	_player.set_process_input(false)
	for enemy in get_tree().get_nodes_in_group("enemy"):
		enemy.queue_free()
	_menu = level.get_node("CanvasLayer/InventoryUI")
	# Keys and clicks meant for another app must not work the menu; the script moves its mark itself
	_menu.set_physics_process(false)
	_menu.set_process_input(false)
	get_viewport().gui_disable_input = true
	for action in ["pause", "open_quest_log", "attack_light", "attack_heavy", "dodge", "lock_on"]:
		InputMap.action_erase_events(action)
	_inventory = _player.inventory
	_stats = _player.stats
	for i in SETTLE:
		await get_tree().physics_frame
	await _save("hud")
	await _shoot("start", 0)
	await _more_items()
	await _shoot("replace", 1)
	await _shoot("potion", 4)
	await _shoot("key", 5)
	await _full()
	await _shoot("full", 0)
	await _shoot("full_end", 99)
	await _shoot("long", 6)
	await _dropped()
	_inventory.items.clear()
	for slot: String in _inventory.equipment:
		_inventory.equipment[slot] = null
	await _shoot("empty", 0)
	var pause := level.get_node("CanvasLayer/PauseMenu")
	pause.call("_do_open")
	await get_tree().create_timer(0.3).timeout
	await _save("pause")
	get_tree().paused = false
	get_tree().quit()


func _shoot(shot: String, row: int) -> void:
	_menu.call("_open")
	await get_tree().create_timer(0.2).timeout
	_menu.call("_mark", row)
	await get_tree().create_timer(0.6).timeout
	await _save(shot)
	if shot == "start":
		await _time_the_hero()
	_menu.call("_close")
	await get_tree().process_frame


func _time_the_hero() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	for with_hero: bool in [true, false, true, false]:
		if not with_hero:
			_menu.get_node("%Hero").call("clear")
		else:
			_menu.get_node("%Hero").call("show_model", _player)
		var from := Time.get_ticks_usec()
		for i in 200:
			await get_tree().process_frame
		print("FRAME hero=%s %.3f ms" % [with_hero, (Time.get_ticks_usec() - from) / 200000.0])


func _item(item_name: String, type: Item.Type, modifier: Dictionary, text: String) -> Item:
	var item := Item.new()
	item.id = item_name.to_snake_case()
	item.name = item_name
	item.type = type
	item.stats_modifier = modifier
	item.description = text
	return item


func _more_items() -> void:
	var sword := _inventory.items[0]
	_inventory.equip_item(sword, _stats)
	_stats.current_hp = 55
	var axe := _item(
		"Bearded Axe", Item.Type.WEAPON, {"attack": 8, "defense": -1}, "Heavier than a sword, and it bites."
	)
	var coat := _item("Quilted Coat", Item.Type.ARMOR, {"defense": 3}, "Two layers of wool with straw between.")
	var watch := _item("Watchman's Mail", Item.Type.ARMOR, {"defense": 6, "max_hp": 10}, "Mended at the shoulder.")
	for item: Item in [axe, coat, watch, _inventory.items[1], _inventory.items[1]]:
		_inventory.add_item(item)
	_inventory.equip_item(coat, _stats)
	_inventory.add_item(_item("Barrow Key", Item.Type.KEY, {}, "Cold, even held in the hand."))


func _full() -> void:
	for slot: String in ["legs", "gloves", "belt", "cloak", "off_hand"]:
		_inventory.equipment[slot] = null
	var i := 0
	while not _inventory.is_full():
		var type := Item.Type.WEAPON if i % 2 == 0 else Item.Type.ARMOR
		var gear_name := (
			"Tarnished Greatsword of the Fourth Barrow Watch" if i % 2 == 0 else "Gravewarden's Riveted Coat"
		)
		var mods := {"attack": 6 + i, "defense": -1, "max_hp": 10}
		_inventory.add_item(_item(gear_name if i < 2 else "%s %d" % [gear_name, i], type, mods, LONG_TEXT))
		i += 1
	var slots := _inventory.equipment.keys()
	for s: int in slots.size():
		if _inventory.equipment[slots[s]] == null:
			_inventory.equipment[slots[s]] = _inventory.items[7 + s]


func _dropped() -> void:
	const DroppedItem := preload("res://scenes/items/DroppedItem.gd")
	var coat: Item = _inventory.items.filter(func(i: Item) -> bool: return i.type == Item.Type.ARMOR)[0]
	var potion: Item = _inventory.items.filter(func(i: Item) -> bool: return i.type == Item.Type.CONSUMABLE)[0]
	_inventory.items.resize(8)  # room to take one back, so the prompt shows
	for item: Item in [_inventory.items[0], coat, potion]:
		DroppedItem.drop(item, _player)
	_player.call(
		"apply_view_state", {"facing": _player.rotation.y, "camera_yaw": _player.rotation.y, "camera_pitch": -0.35}
	)
	for i in SETTLE:
		await get_tree().physics_frame
	await _save("dropped")
	for item in get_tree().get_nodes_in_group("dropped_item"):
		item.queue_free()


func _save(shot: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(_out.path_join("%s_%s.png" % [shot, _size]))
	print("SAVED ", shot)
