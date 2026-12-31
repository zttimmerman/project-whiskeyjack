extends GdUnitTestSuite

# What the inventory menu's suites share: the menu (scenes/ui/InventoryUI.tscn) with a stand-in player, worked by real
# key and mouse events. The items are made here, since the game has only a few.

const UI_SCENE := "res://scenes/ui/InventoryUI.tscn"
const FakePlayer := preload("res://tests/doubles/fake_player.gd")
const GUARD_FRAMES := 24  # longer than the menu ignores a press after its mark moved by itself
const WINDOW := Vector2i(1152, 648)
const HERO_HEIGHT := 450.0  # of the picture, as in the rough layout the user chose
const LATER_SLOTS: Array[String] = ["legs", "belt", "gloves", "cloak", "necklace", "ring", "off_hand"]
const NAME_LIMIT := 30  # characters of an item's name and description: what the plate holds with everything else on it
const TEXT_LIMIT := 120
const LONG_NAME := "Tarnished Greatsword of the Fourth Barrow Watch"
const LONG_TEXT := (
	"A blade made for a taller man, kept oiled by nine keepers and left to rust by the tenth. The grip has been "
	+ "wrapped again and again, and the last strip is a scrap of teal cloth from an officer's cloak."
)

var ui: Control
var player: CharacterBody3D
var inventory: Inventory
var stats: CharacterStats
var sword: Item
var axe: Item
var potion: Item
var relic: Item
var _root_size: Vector2i


func before_test() -> void:
	_root_size = get_tree().root.size
	get_tree().root.size = WINDOW
	sword = _item("sword", "Iron Sword", Item.Type.WEAPON, {"attack": 5})
	axe = _item("axe", "Bearded Axe", Item.Type.WEAPON, {"attack": 8})
	potion = _item("potion", "Health Potion", Item.Type.CONSUMABLE, {"heal": 30})
	relic = _item("relic", "Barrow Key", Item.Type.KEY, {})
	player = auto_free(FakePlayer.new())
	player.add_user_signal("inventory_toggled")
	stats = CharacterStats.new()
	inventory = Inventory.new()
	player.stats = stats
	player.inventory = inventory
	add_child(player)
	ui = auto_free((load(UI_SCENE) as PackedScene).instantiate())
	add_child(ui)
	# Drawn frames, since the menu connects on one: a slow start runs many physics frames in each
	for _i in 2:
		await get_tree().process_frame


func after_test() -> void:
	for dropped in get_tree().get_nodes_in_group("dropped_item"):
		dropped.free()
	get_tree().paused = false
	get_tree().root.size = _root_size
	Engine.physics_ticks_per_second = 60
	InputMap.load_from_project_settings()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func _item(id: String, item_name: String, type: Item.Type, modifier: Dictionary) -> Item:
	var item := Item.new()
	item.id = id
	item.name = item_name
	item.description = "Something about %s." % item_name
	item.type = type
	item.stats_modifier = modifier
	return item


func _carry(items: Array) -> void:
	for item: Item in items:
		inventory.add_item(item)


func _frames(count: int) -> void:
	for _i in count:
		await get_tree().physics_frame


func _press(code: Key) -> void:
	for pressed: bool in [true, false]:
		var event := InputEventKey.new()
		event.physical_keycode = code
		event.keycode = code
		event.pressed = pressed
		Input.parse_input_event(event)
		Input.flush_buffered_events()
		await _frames(2)


func _click(target: Control) -> void:
	var at := target.get_global_rect().get_center()
	for pressed: bool in [true, false]:
		await _button(at, pressed)


func _double_click(at: Vector2) -> void:
	for step: Array in [[true, false], [false, false], [true, true], [false, false]]:
		await _button(at, step[0], step[1])


# `at` in the menu's own coordinates; the window's are larger at 1080p
func _button(at: Vector2, pressed: bool, double := false, index := MOUSE_BUTTON_LEFT) -> void:
	var event := InputEventMouseButton.new()
	event.button_index = index
	event.button_mask = MOUSE_BUTTON_MASK_LEFT if pressed and index == MOUSE_BUTTON_LEFT else 0
	event.position = get_viewport().get_final_transform() * at
	event.global_position = event.position
	event.pressed = pressed
	event.double_click = double
	get_viewport().push_input(event)
	await _frames(2)


# Takes hold at one point and moves to another in steps, as a hand does; let go with _button(to, false)
func _drag(from: Vector2, to: Vector2) -> void:
	await _move(from, from, 0)
	await _button(from, true)
	for step in 4:
		await _move(from.lerp(to, step / 4.0), from.lerp(to, (step + 1) / 4.0), MOUSE_BUTTON_MASK_LEFT)


func _move(from: Vector2, to: Vector2, held: int) -> void:
	var event := InputEventMouseMotion.new()
	var stretch := get_viewport().get_final_transform()
	event.position = stretch * to
	event.global_position = event.position
	event.relative = event.position - stretch * from
	event.button_mask = held
	get_viewport().push_input(event)
	await _frames(2)


func _open() -> void:
	player.emit_signal("inventory_toggled")
	await _frames(3)


# Everything looking must leave alone
func _state() -> Array:
	return [
		stats.current_hp,
		stats.max_hp,
		stats.attack,
		stats.defense,
		inventory.items.duplicate(),
		inventory.equipment.duplicate()
	]


func _text(node: String) -> String:
	return (ui.get_node(node) as Control).get("text")


func _caption(node: String) -> String:
	return ui.get_node(node).get("caption")


func _point(target: Control) -> void:
	var at := _middle(target)
	await _move(at, at, 0)


func _middle(target: Control) -> Vector2:
	return target.get_global_rect().get_center()
