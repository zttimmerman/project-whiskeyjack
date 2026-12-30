extends Node

# Rough photos of the inventory's two candidate layouts in Level 1, with 60 made-up items and with his first two:
#   scripts/tools/quiet_godot.sh <godot> --path . --resolution 1280x720 \
#       res://scripts/review/inventory_layouts.tscn -- --save-slot=photos <out dir> <720|1080>
# Writes <layout>_<shot>_<size>.png: start, open, replace, slot (the helmet slot marked), fits (what fits the weapon
# slot).

const LEVEL := "res://scenes/world/Level1.tscn"
const COUNT := 60
const BLADES := ["Shortsword", "Longsword", "Falchion", "Hand Axe", "Bearded Axe", "Mace", "Spear", "Levy Blade"]
const COATS := ["Gambeson", "Mail Shirt", "Brigandine", "Leather Coat", "Scale Coat", "Padded Jack"]
const DRAUGHTS := ["Health Potion", "Bitter Draught", "Marrow Broth", "Keeper's Tonic"]
const MARKS := ["Rusted", "Iron", "Notched", "Watchman's", "Old", "Barrow", "Fine"]

var _menu: Control
var _player: CharacterBody3D
var _out := ""
var _size := ""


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
	# Keys and clicks meant for another app must not work the menu
	_menu.set_physics_process(false)
	_menu.set_process_input(false)
	get_viewport().gui_disable_input = true
	for i in 60:
		await get_tree().physics_frame
	for beneath: bool in [true, false]:
		await _shoot(beneath, "start", func() -> void: pass)
	_fill()
	_menu._new_items = {}
	for beneath: bool in [true, false]:
		for item: Item in _player.inventory.items.slice(20, 25):
			_menu._new_items[item] = true
		await _shoot(beneath, "open", func() -> void: _menu._mark(0))
		await _shoot(beneath, "replace", func() -> void: _menu._mark(9))
		await _shoot(beneath, "slot", func() -> void: _menu._mark_slot("helmet"))
		await _shoot(beneath, "fits", func() -> void: _menu._choose_slot("weapon"))
	get_tree().paused = false
	get_tree().quit()


func _fill() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 3
	var pack: Inventory = _player.inventory
	pack.capacity = COUNT
	for slot: String in ["legs", "gloves", "belt", "cloak", "off_hand"]:
		pack.equipment[slot] = null
	while pack.items.size() < COUNT:
		var roll := pack.items.size() % 10
		var mark: String = MARKS[rng.randi() % MARKS.size()]
		if roll < 4:
			var blade: String = BLADES[rng.randi() % BLADES.size()]
			_add("%s %s" % [mark, blade], Item.Type.WEAPON, {"attack": rng.randi_range(1, 12)})
		elif roll < 7:
			var coat: String = COATS[rng.randi() % COATS.size()]
			var mods := {"defense": rng.randi_range(1, 9), "attack": -(rng.randi() % 2)}
			_add("%s %s" % [mark, coat], Item.Type.ARMOR, mods)
		elif roll < 9:
			_add(DRAUGHTS[rng.randi() % DRAUGHTS.size()], Item.Type.CONSUMABLE, {"heal": rng.randi_range(2, 8) * 5})
		else:
			_add("%s Key" % mark, Item.Type.KEY, {})
	var blades := pack.items.filter(func(i: Item) -> bool: return i.name.ends_with("sword"))
	pack.equip_item(blades[2], _player.stats)
	pack.equip_item(pack.items.filter(func(i: Item) -> bool: return i.type == Item.Type.ARMOR)[3], _player.stats)


func _add(item_name: String, type: Item.Type, modifier: Dictionary) -> void:
	var item := Item.new()
	item.name = item_name
	item.type = type
	item.stats_modifier = modifier
	item.description = "It has seen more winters than its owner, and been mended after most of them."
	_player.inventory.add_item(item)


func _shoot(beneath: bool, shot: String, look: Callable) -> void:
	_menu.card_beneath = beneath
	_menu._open()
	await get_tree().create_timer(0.2).timeout
	look.call()
	await get_tree().create_timer(0.6).timeout
	await RenderingServer.frame_post_draw
	var layout := "A_beneath" if beneath else "B_beside"
	get_viewport().get_texture().get_image().save_png(_out.path_join("%s_%s_%s.png" % [layout, shot, _size]))
	var fresh: Dictionary = _menu._new_items.duplicate()
	_menu._close()
	_menu._new_items = fresh
	await get_tree().process_frame
