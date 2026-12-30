extends GdUnitTestSuite

# The inventory menu (scenes/ui/InventoryUI.tscn) by real key and mouse events, with a stand-in player. Its items are
# made here: the game has only three.

const UI_SCENE := "res://scenes/ui/InventoryUI.tscn"
const FakePlayer := preload("res://tests/doubles/fake_player.gd")
const GUARD_FRAMES := 24  # longer than the menu ignores a press after its mark moved by itself
const WINDOW := Vector2i(1152, 648)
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
		var event := InputEventMouseButton.new()
		event.button_index = MOUSE_BUTTON_LEFT
		event.position = at
		event.global_position = at
		event.pressed = pressed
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


# ── Opening and closing ───────────────────────────────────────────────────────


func test_it_opens_on_the_first_item_and_pauses() -> void:
	_carry([potion, sword])
	assert_bool(ui.visible).is_false()
	await _open()
	assert_bool(ui.visible).is_true()
	assert_bool(get_tree().paused).is_true()
	# Weapons are listed before supplies, whatever was picked up first
	assert_object(ui.get_current_item()).is_same(sword)
	assert_str(_text("%ItemName")).is_equal("Iron Sword")


func test_either_key_closes_it_and_the_game_goes_on() -> void:
	_carry([sword])
	for code: Key in [KEY_I, KEY_ESCAPE]:
		await _open()
		await _press(code)
		assert_bool(ui.visible).is_false()
		assert_bool(get_tree().paused).is_false()
		# The headless display has no mouse to capture
		if DisplayServer.get_name() != "headless":
			assert_int(Input.mouse_mode).is_equal(Input.MOUSE_MODE_CAPTURED)


func test_an_empty_inventory_opens_and_every_key_is_harmless() -> void:
	await _open()
	assert_object(ui.get_current_item()).is_null()
	for code: Key in [KEY_DOWN, KEY_UP, KEY_F, KEY_X]:
		await _press(code)
	assert_bool(ui.visible).is_true()
	await _press(KEY_I)
	assert_bool(ui.visible).is_false()


# ── Looking never acts ────────────────────────────────────────────────────────


func test_looking_at_every_item_changes_nothing() -> void:
	_carry([sword, axe, potion, relic])
	inventory.equip_item(sword, stats)
	stats.current_hp = 40
	var before := _state()
	await _open()
	var seen: Array[Item] = []
	for _i in 4:
		seen.append(ui.get_current_item())
		await _press(KEY_DOWN)
	assert_array(seen).contains_exactly([sword, axe, potion, relic])
	for row: Control in ui.get_rows():
		await _click(row)
	assert_array(_state()).is_equal(before)


func test_up_and_down_wrap() -> void:
	_carry([sword, axe, potion])
	await _open()
	for step: Array in [[KEY_W, potion], [KEY_S, sword], [KEY_S, axe], [KEY_UP, sword]]:
		await _press(step[0])
		assert_object(ui.get_current_item()).is_same(step[1])


func test_a_click_on_a_worn_slot_shows_its_item() -> void:
	_carry([sword, axe])
	inventory.equip_item(axe, stats)
	await _open()
	var before := _state()
	await _click(ui.get_slot_row("weapon"))
	assert_object(ui.get_current_item()).is_same(axe)
	await _click(ui.get_slot_row("boots"))
	assert_object(ui.get_current_item()).is_same(axe)
	assert_array(_state()).is_equal(before)


# ── Acting ────────────────────────────────────────────────────────────────────


func test_the_interact_key_equips_and_unequips() -> void:
	_carry([sword])
	await _open()
	assert_str(_caption("%MainAction")).contains("Equip")
	await _press(KEY_F)
	assert_int(stats.attack).is_equal(15)
	assert_object(ui.get_current_item()).is_same(sword)
	assert_str(_caption("%MainAction")).contains("Unequip")
	await _press(KEY_ENTER)
	assert_int(stats.attack).is_equal(10)


func test_the_mouse_does_what_the_keys_do() -> void:
	_carry([sword, axe])
	await _open()
	await _click(ui.get_rows()[1])
	await _click(ui.get_node("%MainAction"))
	assert_object(inventory.equipment["weapon"]).is_same(axe)
	await _click(ui.get_node("%DropAction"))
	assert_array(inventory.items).contains_exactly([sword])
	await _click(ui.get_node("%CloseAction"))
	assert_bool(ui.visible).is_false()


func test_a_potion_is_drunk_only_when_it_helps() -> void:
	_carry([potion])
	await _open()
	await _press(KEY_F)
	assert_int(inventory.items.size()).is_equal(1)
	assert_str(_text("%Note")).is_not_empty()
	await _press(KEY_I)
	stats.current_hp = 50
	await _open()
	await _press(KEY_F)
	assert_int(stats.current_hp).is_equal(80)
	assert_array(inventory.items).is_empty()


func test_the_drop_key_lays_the_item_in_the_world() -> void:
	_carry([sword, axe])
	await _open()
	await _press(KEY_X)
	assert_array(inventory.items).contains_exactly([axe])
	var dropped := get_tree().get_nodes_in_group("dropped_item")
	assert_int(dropped.size()).is_equal(1)
	assert_object(dropped[0].item).is_same(sword)


func test_a_key_item_stays() -> void:
	_carry([relic])
	await _open()
	await _press(KEY_F)
	await _press(KEY_X)
	assert_array(inventory.items).contains_exactly([relic])


# The last potion's row goes and the mark lands on the next item: a hasty second press must not act on that one
func test_a_hasty_press_never_hits_the_next_item() -> void:
	_carry([sword, axe, relic])
	await _open()
	await _press(KEY_X)
	await _press(KEY_X)
	assert_array(inventory.items).contains_exactly([axe, relic])
	await _press(KEY_F)
	assert_object(inventory.equipment["weapon"]).is_null()
	await _frames(GUARD_FRAMES)
	await _press(KEY_F)
	assert_object(inventory.equipment["weapon"]).is_same(axe)


# ── What it shows ─────────────────────────────────────────────────────────────


func test_it_shows_what_the_item_would_change() -> void:
	_carry([sword, axe, potion])
	inventory.equip_item(sword, stats)
	stats.current_hp = 40
	await _open()
	assert_array(ui.get_changes()).contains_exactly(["Attack 15 → 10"])
	await _press(KEY_DOWN)
	assert_array(ui.get_changes()).contains_exactly(["Attack 15 → 18"])
	assert_str(_text("%Note")).contains("Iron Sword")
	await _press(KEY_DOWN)
	assert_array(ui.get_changes()).contains_exactly(["Health 40 → 70"])


func test_copies_share_a_row() -> void:
	_carry([potion, sword, potion, potion])
	await _open()
	assert_int(ui.get_rows().size()).is_equal(2)
	assert_str(ui.get_row_tag(potion)).contains("3")


func test_every_slot_of_the_inventory_is_shown() -> void:
	inventory.equipment["cloak"] = null
	_carry([sword])
	await _open()
	for slot: String in inventory.equipment:
		assert_object(ui.get_slot_row(slot)).override_failure_message(slot).is_not_null()


# Twenty different items with long names, long text and the nine slots spike-swappable-gear proposes
func test_a_full_inventory_with_long_text_fits() -> void:
	for slot: String in ["legs", "gloves", "belt", "cloak", "off_hand"]:
		inventory.equipment[slot] = null
	var i := 0
	while not inventory.is_full():
		var gear := _item("gear%d" % i, LONG_NAME, Item.Type.WEAPON, {"attack": 5, "defense": 1, "max_hp": 10})
		gear.description = LONG_TEXT
		inventory.add_item(gear)
		i += 1
	for slot: String in inventory.equipment:
		inventory.equipment[slot] = inventory.items[0]
	# The most a piece can say: every number changes, and it replaces one with the longest name
	inventory.items[-1].stats_modifier = {"attack": 12, "defense": -3, "max_hp": 40}
	await _open()
	for _i in inventory.capacity - 1:
		await _press(KEY_DOWN)
	assert_array(ui.get_changes()).contains_exactly(["Health 100/100 → 130/130", "Attack 10 → 17", "Defence 5 → 1"])
	var row: Control = ui.get_rows()[-1]
	var scroll := (ui.get_node("%Scroll") as Control).get_global_rect()
	(
		assert_bool(scroll.grow(0.5).encloses(row.get_global_rect()))
		. override_failure_message("last row off view")
		. is_true()
	)
	var words := ui.get_node("%Description") as RichTextLabel
	assert_int(words.get_content_height()).is_less_equal(ceili(words.size.y))
	var panel := (ui.get_node("Panel") as Control).get_global_rect()
	assert_bool(Rect2(Vector2.ZERO, WINDOW).encloses(panel)).override_failure_message(str(panel)).is_true()
	for part: Control in ui.get_node("Panel").find_children("*", "Control", true, false):
		if part.is_visible_in_tree() and not ui.get_node("%Scroll").is_ancestor_of(part):
			var ok := panel.grow(0.5).encloses(part.get_global_rect())
			(
				assert_bool(ok)
				. override_failure_message("%s leaves the panel: %s" % [part.name, part.get_global_rect()])
				. is_true()
			)
