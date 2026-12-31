extends "res://tests/doubles/inventory_ui_case.gd"

# The inventory by mouse alone (docs/backlog/inventory-mouse.md): double-click, drag, pointing and the wheel, by real
# mouse events in windows of both sizes the menu is made for

const SIZES := [[Vector2i(1280, 720)], [Vector2i(1920, 1080)]]

var coat: Item
var belt: Item
var helmet: Item


func before_test() -> void:
	await super()
	coat = _armour("coat", "Quilted Coat", "chest")
	belt = _armour("belt", "Broad Belt", "belt")
	helmet = _armour("helmet", "Kettle Hat", "helmet")


func _armour(id: String, item_name: String, slot: String) -> Item:
	var item := _item(id, item_name, Item.Type.ARMOR, {"defense": 2})
	item.slot = slot
	return item


func _open_at(window: Vector2i) -> void:
	get_tree().root.size = window
	await get_tree().process_frame
	assert_float(get_viewport().get_final_transform().get_scale().y).is_equal_approx(window.y / float(WINDOW.y), 0.01)
	await _open()


func _row(item: Item) -> Button:
	return ui.get_rows()[ui.get_shown().find(item)]


func _slot(slot: String) -> Vector2:
	return _middle(ui.get_slot_row(slot))


func _refusal() -> String:
	var label := ui.get_node("%Refusal") as Control
	return _text("%RefusalText") if label.is_visible_in_tree() else ""


# ── Double-click ──────────────────────────────────────────────────────────────

@warning_ignore("unused_parameter")
func test_one_click_looks_and_two_act(window: Vector2i, test_parameters := SIZES) -> void:
	_carry([sword, axe, potion])
	stats.current_hp = 40
	var state := _state()
	await _open_at(window)
	await _click(_row(sword))
	assert_object(ui.get_current_item()).is_same(sword)
	assert_array(_state()).is_equal(state)
	await _double_click(_middle(_row(sword)))
	assert_object(inventory.equipment["weapon"]).is_same(sword)
	assert_object(ui.get_current_item()).is_same(sword)
	await _double_click(_middle(_row(sword)))
	assert_object(inventory.equipment["weapon"]).is_null()
	await _double_click(_middle(_row(potion)))
	assert_int(stats.current_hp).is_equal(70)
	assert_array(inventory.items).contains_exactly([sword, axe])


@warning_ignore("unused_parameter")
func test_two_clicks_on_a_worn_slot_take_it_off(window: Vector2i, test_parameters := SIZES) -> void:
	_carry([sword, axe, potion])
	inventory.equip_item(axe, stats)
	await _open_at(window)
	await _click(_row(potion))
	await _double_click(_slot("weapon"))
	assert_object(inventory.equipment["weapon"]).is_null()
	assert_array(inventory.items).contains([axe])
	# The pack shows what it did before: only a single click narrows it
	assert_int(ui.get_rows().size()).is_equal(3)
	assert_object(ui.get_current_item()).is_same(potion)
	await _double_click(_slot("weapon"))  # empty now
	assert_object(inventory.equipment["weapon"]).is_null()
	assert_int(ui.get_rows().size()).is_equal(2)


# The first click must not move the list, or the second lands on another row
func test_two_clicks_on_a_row_half_out_of_view_mean_that_row() -> void:
	_fill_weapons(30)
	await _open()
	await _wheel(_middle(ui.get_node("%Scroll")), 1)
	var scroll := ui.get_node("%Scroll") as ScrollContainer
	scroll.scroll_vertical = 45  # cuts a row at the top edge
	await _frames(2)
	var top := scroll.get_global_rect().position.y
	var cut: Button = null
	for row: Button in ui.get_rows():
		var rect := row.get_global_rect()
		if rect.position.y < top - 4 and rect.end.y > top + 4:
			cut = row
	var wanted: Item = ui.get_shown()[ui.get_rows().find(cut)]
	await _double_click(Vector2(_middle(cut).x, top + 2))
	assert_object(inventory.equipment["weapon"]).is_same(wanted)


# ── Dragging ──────────────────────────────────────────────────────────────────

@warning_ignore("unused_parameter")
func test_dragging_to_its_slot_puts_it_on(window: Vector2i, test_parameters := SIZES) -> void:
	_carry([sword, coat, potion])
	var state := _state()
	await _open_at(window)
	await _drag(_middle(_row(coat)), _slot("chest"))
	# Held over it: his picture goes along, its slot is lit and the others dimmed, and nothing has happened yet
	assert_bool(get_viewport().gui_is_dragging()).is_true()
	assert_str((ui.get_slot_row("chest") as Button).theme_type_variation).is_equal("SlotCurrent")
	assert_float((ui.get_slot_row("chest") as Button).modulate.a).is_equal(1.0)
	for slot: String in ["weapon", "helmet", "belt", "boots"]:
		assert_float((ui.get_slot_row(slot) as Button).modulate.a).override_failure_message(slot).is_less(0.6)
	assert_array(_state()).is_equal(state)
	await _button(_slot("chest"), false)
	assert_object(inventory.equipment["chest"]).is_same(coat)
	assert_object(ui.get_current_item()).is_same(coat)
	assert_str(_refusal()).is_empty()
	for slot: String in inventory.equipment:
		assert_float((ui.get_slot_row(slot) as Button).modulate.a).override_failure_message(slot).is_equal(1.0)


@warning_ignore("unused_parameter")
func test_dragging_onto_him_puts_it_on(window: Vector2i, test_parameters := SIZES) -> void:
	_carry([sword, axe])
	inventory.equip_item(axe, stats)
	await _open_at(window)
	var hero := _middle(ui.get_node("%Hero"))
	await _drag(_middle(_row(sword)), hero)
	await _button(hero, false)
	assert_object(inventory.equipment["weapon"]).is_same(sword)


@warning_ignore("unused_parameter")
func test_a_wrong_drop_changes_nothing_and_says_why(window: Vector2i, test_parameters := SIZES) -> void:
	_carry([sword, belt, potion])
	stats.current_hp = 40
	var state := _state()
	await _open_at(window)
	for wrong: Array in [
		[sword, "boots", "weapon slot"],
		[belt, "belt", "chest first"],
		[potion, "chest", "can't wear"],
	]:
		var to := _slot(wrong[1])
		await _drag(_middle(_row(wrong[0])), to)
		assert_str(_refusal()).contains(wrong[2])
		await _button(to, false)
		assert_str(_refusal()).contains(wrong[2])  # still there to read
		assert_array(_state()).is_equal(state)
		(
			assert_bool(Rect2(Vector2.ZERO, WINDOW).encloses((ui.get_node("%Refusal") as Control).get_global_rect()))
			. is_true()
		)
	# Back where it came from, or on the plate: nothing to explain
	for place: String in ["%Scroll", "%Card"]:
		await _drag(_middle(_row(sword)), _middle(ui.get_node(place)))
		await _button(_middle(ui.get_node(place)), false)
		assert_str(_refusal()).is_empty()
	assert_array(_state()).is_equal(state)


@warning_ignore("unused_parameter")
func test_dragging_a_worn_thing_to_the_pack_takes_it_off(window: Vector2i, test_parameters := SIZES) -> void:
	_carry([coat, belt, helmet])
	for item: Item in [coat, belt, helmet]:
		inventory.equip_item(item, stats)
	await _open_at(window)
	var list := _middle(ui.get_node("%Scroll"))
	await _drag(_slot("helmet"), _slot("weapon"))
	await _button(_slot("weapon"), false)
	assert_object(inventory.equipment["helmet"]).is_same(helmet)
	await _drag(_slot("chest"), list)
	assert_str((ui.get_node("%Carried") as Control).theme_type_variation).is_equal("WellLit")
	await _button(list, false)
	assert_str((ui.get_node("%Carried") as Control).theme_type_variation).is_equal("Well")
	assert_object(inventory.equipment["chest"]).is_null()
	assert_object(inventory.equipment["belt"]).is_null()  # Inventory's rule: it needs the chest
	assert_object(inventory.equipment["helmet"]).is_same(helmet)
	assert_int(inventory.items.size()).is_equal(3)


func test_an_empty_slot_cant_be_dragged() -> void:
	_carry([sword])
	await _open()
	await _drag(_slot("boots"), _middle(ui.get_node("%Scroll")))
	assert_bool(get_viewport().gui_is_dragging()).is_false()
	await _button(_middle(ui.get_node("%Scroll")), false)


func test_keys_wait_while_he_drags_and_escape_lets_go() -> void:
	_carry([sword, axe])
	var state := _state()
	await _open()
	await _drag(_middle(_row(sword)), _slot("weapon"))
	for code: Key in [KEY_F, KEY_X, KEY_W, KEY_E]:
		await _press(code)
	assert_array(_state()).is_equal(state)
	assert_object(ui.get_current_item()).is_same(sword)
	await _press(KEY_ESCAPE)
	assert_bool(get_viewport().gui_is_dragging()).is_false()
	assert_bool(ui.visible).is_true()
	await _button(_slot("weapon"), false)
	assert_array(_state()).is_equal(state)
	# The inventory key closes it, whatever he holds
	await _drag(_middle(_row(sword)), _slot("weapon"))
	await _press(KEY_I)
	assert_bool(ui.visible).is_false()
	assert_bool(get_viewport().gui_is_dragging()).is_false()
	await _button(_slot("weapon"), false)
	assert_array(_state()).is_equal(state)


# ── Pointing, the wheel and the caps ──────────────────────────────────────────

@warning_ignore("unused_parameter")
func test_pointing_at_a_row_lights_it_and_leaves_the_mark(window: Vector2i, test_parameters := SIZES) -> void:
	_carry([sword, axe])
	await _open_at(window)
	await _point(_row(sword))
	assert_bool(_row(sword).is_hovered()).is_true()
	assert_object(ui.get_current_item()).is_same(axe)
	assert_str(_text("%ItemName")).is_equal("Bearded Axe")


@warning_ignore("unused_parameter")
func test_the_wheel_scrolls_and_leaves_the_mark(window: Vector2i, test_parameters := SIZES) -> void:
	_fill_weapons(40)
	await _open_at(window)
	var marked: Item = ui.get_current_item()
	await _wheel(_middle(ui.get_rows()[4]), 3)
	assert_int((ui.get_node("%Scroll") as ScrollContainer).scroll_vertical).is_greater(20)
	assert_object(ui.get_current_item()).is_same(marked)


func test_the_caps_beside_the_kinds_are_buttons() -> void:
	_carry([sword, potion, relic])
	await _open()
	var filters := ui.get_node("%Filters")
	await _click(filters.get_child(-1))
	assert_object(ui.get_current_item()).is_same(sword)
	assert_int(ui.get_rows().size()).is_equal(1)
	await _click(filters.get_child(0))
	await _click(filters.get_child(0))
	assert_object(ui.get_current_item()).is_same(relic)


func _fill_weapons(count: int) -> void:
	inventory.capacity = count
	for i in count:
		inventory.add_item(_item("sword%d" % i, "Sword %d" % i, Item.Type.WEAPON, {"attack": count - i}))


func _wheel(at: Vector2, notches: int) -> void:
	for _i in notches:
		for pressed: bool in [true, false]:
			await _button(at, pressed, false, MOUSE_BUTTON_WHEEL_DOWN)
