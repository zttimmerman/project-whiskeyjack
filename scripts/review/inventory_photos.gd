extends Node

# Review photos of the inventory menu, the HUD and the pause menu in Level 1. Windowed, one launch per window size:
#   scripts/tools/quiet_godot.sh <godot> --path . --resolution 1280x720 \
#       res://scripts/review/inventory_photos.tscn -- --save-slot=photos <out dir> <720|1080>
# Writes <shot>_<size>.png: hud, start (his real first items), changed (the sword, the shield and other clothes put on
# in the menu), worn_sword, empty_handed (the sword taken off again), row_hovered (the mouse on another row), drag_fits,
# drag_refused and refused (the sword on its way to its slot, held over a wrong one, and let go there), drag_off (the
# chest piece over the pack), compare (one of 60 against what's worn), slot_chosen (the pack narrowed to weapons),
# slot_hovered, slot_marked (on the man by key), nothing_fits, long (long names and texts, every slot he may get), many
# (200 items), empty, dropped (three things on the floor) and pause. The extra items are made here, seeded, not game
# items. Prints the time to open the menu and the frame time with and without the hero's picture.

const LEVEL := "res://scenes/world/Level1.tscn"
const SETTLE := 60
const LATER_SLOTS: Array[String] = ["gloves", "cloak", "necklace", "ring"]
const BLADES := ["Shortsword", "Longsword", "Falchion", "Hand Axe", "Bearded Axe", "Mace", "Spear", "Levy Blade"]
const COATS := ["Gambeson", "Mail Shirt", "Brigandine", "Leather Coat", "Scale Coat", "Padded Jack"]
const DRAUGHTS := ["Health Potion", "Bitter Draught", "Marrow Broth", "Keeper's Tonic"]
const MARKS := ["Rusted", "Iron", "Notched", "Watchman's", "Old", "Barrow", "Fine"]
const WORN_TEXT := "It has seen more winters than its owner, and been mended after most of them."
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
	await _shoot("start", func() -> void: _menu._mark(0))
	_inventory.add_item(load("res://data/items/shield_wooden.tres"))
	await _shoot("changed", func() -> void: _put_on(["sword_iron", "shield_wooden", "tunic_wool", "low_boots"]))
	await _shoot("worn_sword", func() -> void: _menu._mark(0))
	await _shoot("empty_handed", func() -> void: _put_on(["sword_iron"]))
	await _by_mouse()
	_fill(60)
	await _shoot("compare", func() -> void: _menu._mark(2))
	await _shoot("slot_chosen", func() -> void: _menu._choose_slot("weapon"))
	await _shoot("slot_hovered", func() -> void: _menu._point_at_slot("chest"))
	await _shoot("slot_marked", func() -> void: _menu._mark_slot("weapon"))
	await _shoot("nothing_fits", func() -> void: _menu._choose_slot("helmet"))
	await _dropped()
	_fill(200)
	await _shoot("many", func() -> void: _menu._mark(40))
	_long()
	await _shoot("long", func() -> void: _menu._mark(_menu._shown.size() - 1))
	_inventory.items.clear()
	for slot: String in _inventory.equipment:
		_inventory.equipment[slot] = null
	await _shoot("empty", func() -> void: pass)
	var pause := level.get_node("CanvasLayer/PauseMenu")
	pause.call("_do_open")
	await get_tree().create_timer(0.3).timeout
	await _save("pause")
	get_tree().paused = false
	get_tree().quit()


func _shoot(shot: String, look: Callable) -> void:
	var from := Time.get_ticks_usec()
	_menu.call("_open")
	print("OPEN %s %.1f ms, %d items" % [shot, (Time.get_ticks_usec() - from) / 1000.0, _inventory.items.size()])
	await get_tree().create_timer(0.2).timeout
	look.call()
	await get_tree().create_timer(0.6).timeout
	await _save(shot)
	if shot == "start":
		await _time_the_hero()
	_menu.call("_close")
	await get_tree().process_frame


# Equips them the way the player does, so the picture of him has to follow
func _put_on(ids: Array[String]) -> void:
	for id in ids:
		for i: int in _menu._shown.size():
			if _menu._shown[i].id == id:
				_menu._mark(i)
				_menu._act()
				break


# Real mouse events, so the photos show what the hand would do. The window is parked where no real mouse goes
func _by_mouse() -> void:
	get_viewport().gui_disable_input = false
	await _shoot("row_hovered", func() -> void: _move(_middle(_row_of("gambeson")), 0))
	var sword := func() -> Vector2: return _middle(_row_of("sword_iron"))
	var to := func(slot: String) -> Vector2: return _middle(_menu.get_slot_row(slot))
	await _shoot("drag_fits", func() -> void: _drag(sword.call(), to.call("weapon") + Vector2(-130, 60)))
	await _shoot("drag_refused", func() -> void: _drag(sword.call(), to.call("helmet")))
	await _shoot("refused", func() -> void: _drag(sword.call(), to.call("helmet"), true))
	await _shoot("drag_off", func() -> void: _drag(to.call("chest"), _middle(_menu.get_node("%Scroll"))))
	_move(Vector2.ZERO, 0)
	get_viewport().gui_disable_input = true


func _middle(control: Control) -> Vector2:
	return control.get_global_rect().get_center()


func _row_of(id: String) -> Button:
	for i: int in _menu._shown.size():
		if _menu._shown[i].id == id:
			return _menu._rows[i]
	return null


func _drag(from: Vector2, to: Vector2, let_go := false) -> void:
	_move(from, 0)
	_button(from, true)
	for step in 5:
		_move(from.lerp(to, step / 4.0), MOUSE_BUTTON_MASK_LEFT, (to - from) / 4.0)
	if let_go:
		_button(to, false)


func _button(at: Vector2, pressed: bool) -> void:
	var event := InputEventMouseButton.new()
	event.button_index = MOUSE_BUTTON_LEFT
	event.button_mask = MOUSE_BUTTON_MASK_LEFT if pressed else 0
	event.pressed = pressed
	event.position = get_viewport().get_final_transform() * at
	get_viewport().push_input(event)


func _move(at: Vector2, held: int, by := Vector2.ZERO) -> void:
	var event := InputEventMouseMotion.new()
	event.position = get_viewport().get_final_transform() * at
	event.relative = by
	event.button_mask = held
	get_viewport().push_input(event)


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


# Adds made-up items until he carries `count`, a few of them new, and gives him the sword
func _fill(count: int) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 3
	_inventory.capacity = count
	var first := _inventory.items.size() < 20
	while _inventory.items.size() < count:
		var roll := _inventory.items.size() % 10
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
	if first:
		_menu._new_items.clear()
		for item: Item in _inventory.items.slice(20, 26):
			_menu._new_items[item] = true
		_inventory.equip_item(_inventory.items[0], _stats)


func _add(item_name: String, type: Item.Type, modifier: Dictionary, text: String = WORN_TEXT) -> void:
	var item := Item.new()
	item.id = item_name.to_snake_case()
	item.name = item_name
	item.type = type
	item.stats_modifier = modifier
	item.description = text
	_inventory.add_item(item)


func _of_type(type: Item.Type) -> Array:
	return _inventory.items.filter(func(item: Item) -> bool: return item.type == type)


func _long() -> void:
	_inventory.items.clear()
	for slot in LATER_SLOTS:
		_inventory.equipment[slot] = null
	for i in 20:
		var mods := {"attack": 25 - i, "defense": -1 - i % 3, "max_hp": 10 + i}
		_add("Tarnished Fourth-Watch Longsword".left(30), Item.Type.WEAPON, mods, LONG_TEXT.left(120))
	for slot: String in _inventory.equipment:
		_inventory.equipment[slot] = _inventory.items[0]


func _dropped() -> void:
	const DroppedItem := preload("res://scenes/items/DroppedItem.gd")
	var coat: Item = _of_type(Item.Type.ARMOR)[0]
	var potion: Item = _of_type(Item.Type.CONSUMABLE)[0]
	_inventory.capacity += 1  # room to take one back, so the prompt shows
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
