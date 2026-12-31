extends "res://tests/doubles/inventory_ui_case.gd"

# Finding an item among many, the hero's slots, the pictures and the hints (docs/backlog/inventory-at-scale.md)

const PackList := preload("res://scripts/inventory/PackList.gd")
const ItemPictures := preload("res://scripts/ui/ItemPictures.gd")
## The most key presses from opening the menu to marking any item he's looking for, by how many different ones he has
const PRESSES_AMONG := {60: 6, 200: 12}
const ROWS_IN_VIEW := 15  # at least, without scrolling; the rough layout had 13

# ── Finding one among many ────────────────────────────────────────────────────

# Every item in turn, by real key presses along the shortest way: a filter, then pages and steps, from either end
@warning_ignore("unused_parameter")  # gdUnit4 reads it
func test_any_item_is_found_within_a_few_presses(count: int, test_parameters := [[60], [200]]) -> void:
	Engine.physics_ticks_per_second = 1200  # thousands of presses, and the menu counts frames
	_fill(count)
	var most := 0
	var sum := 0
	for wanted: Item in inventory.items:
		await _open()
		var route := _route_to(wanted)
		for code in route:
			await _press(code)
		var found: Item = ui.get_current_item()
		assert_object(found).override_failure_message("%s by %s" % [wanted.name, route]).is_same(wanted)
		most = maxi(most, route.size())
		sum += route.size()
		await _press(KEY_I)
	prints("PRESSES among", count, "at most", most, "on average", float(sum) / count)
	assert_int(most).is_less_equal(PRESSES_AMONG[count])


func test_the_list_shows_many_rows_at_once() -> void:
	_fill(60)
	await _open()
	await _press(KEY_E)
	var view := (ui.get_node("%Scroll") as Control).get_global_rect().grow(0.5)
	var seen: Array = ui.get_rows().filter(func(row: Control) -> bool: return view.encloses(row.get_global_rect()))
	assert_int(seen.size()).is_greater_equal(ROWS_IN_VIEW)


func test_the_page_keys_stop_at_the_ends_then_go_round() -> void:
	_fill(60)
	await _open()
	await _press(KEY_Q)
	var last: int = ui.get_rows().size() - 1  # six keys, fewer than a page
	for step: Array in [[KEY_V, last], [KEY_V, 0], [KEY_R, last], [KEY_PAGEUP, 0], [KEY_PAGEDOWN, last]]:
		await _press(step[0])
		assert_int(ui.get_rows().find(ui.get_marked_row())).is_equal(step[1])


func test_q_and_e_narrow_the_list_to_a_kind_and_go_round() -> void:
	_carry([sword, potion, relic])
	await _open()
	for step: Array in [[KEY_E, sword], [KEY_E, null], [KEY_E, potion], [KEY_E, relic], [KEY_E, sword], [KEY_Q, relic]]:
		await _press(step[0])
		assert_object(ui.get_current_item()).is_same(step[1])
	assert_int(ui.get_rows().size()).is_equal(1)
	await _press(KEY_I)
	await _open()
	assert_int(ui.get_rows().size()).is_equal(3)  # it opens on everything each time


# ── The man and his slots ─────────────────────────────────────────────────────


func test_a_and_d_go_between_the_pack_and_the_man() -> void:
	_carry([sword])
	await _open()
	assert_str(ui.get_marked_slot()).is_empty()
	await _press(KEY_D)
	var first: String = ui.get_marked_slot()
	assert_str(first).is_not_empty()
	await _press(KEY_S)
	assert_str(ui.get_marked_slot()).is_not_equal(first)
	await _press(KEY_W)
	await _press(KEY_RIGHT)
	assert_str(ui.get_marked_slot()).is_equal("weapon")
	# On the man, the item's own keys do nothing
	await _press(KEY_X)
	assert_array(inventory.items).contains_exactly([sword])
	await _press(KEY_LEFT)
	await _press(KEY_A)
	assert_str(ui.get_marked_slot()).is_empty()


func test_choosing_a_slot_narrows_the_pack_and_says_so() -> void:
	_carry([sword, axe, potion])
	inventory.equip_item(sword, stats)
	var state := _state()
	await _open()
	var showing := ui.get_node("%Showing") as Control
	assert_bool(showing.visible).is_false()
	await _press(KEY_D)
	await _press(KEY_D)
	await _press(KEY_F)
	assert_str(ui.get_marked_slot()).is_empty()  # back in the pack, on the best that fits
	assert_object(ui.get_current_item()).is_same(axe)
	assert_int(ui.get_rows().size()).is_equal(2)
	assert_bool(showing.is_visible_in_tree()).is_true()
	assert_str(_text("%ShowingText")).is_equal("Showing: weapons")
	await _press(KEY_Q)
	assert_bool(showing.visible).is_false()
	assert_int(ui.get_rows().size()).is_equal(3)
	# The same by mouse
	await _click(ui.get_slot_row("weapon"))
	assert_int(ui.get_rows().size()).is_equal(2)
	await _click(ui.get_node("%ShowAll"))
	assert_int(ui.get_rows().size()).is_equal(3)
	assert_array(_state()).is_equal(state)


func test_a_slot_nothing_fits_says_so() -> void:
	_carry([sword])
	await _open()
	await _click(ui.get_slot_row("boots"))
	assert_object(ui.get_current_item()).is_null()
	assert_str(_text("%ItemName")).is_equal("Boots")
	assert_bool((ui.get_node("%MainAction") as Control).is_visible_in_tree()).is_false()
	await _press(KEY_F)
	await _press(KEY_X)
	assert_array(inventory.items).contains_exactly([sword])
	await _press(KEY_E)
	assert_object(ui.get_current_item()).is_same(sword)


func test_a_slot_tells_its_item_by_key_and_by_pointing() -> void:
	sword.name = LONG_NAME
	_carry([sword, potion])
	inventory.equip_item(sword, stats)
	await _open()
	var line := ui.get_node("%SlotItem") as Label
	await _press(KEY_D)
	await _press(KEY_D)
	assert_str(ui.get_marked_slot()).is_equal("weapon")
	assert_str(line.text).is_equal(LONG_NAME)
	assert_str(_text("%SlotName")).is_equal("Weapon")
	assert_int(line.get_visible_line_count()).is_equal(line.get_line_count())  # never cut short
	assert_int(line.text_overrun_behavior).is_equal(TextServer.OVERRUN_NO_TRIMMING)
	# Pointing at another slot shows that one's, for as long as he points
	var state := _state()
	await _point(ui.get_slot_row("boots"))
	assert_str(_text("%SlotName")).is_equal("Boots")
	assert_str(line.text).is_equal("Nothing worn")
	assert_str(ui.get_marked_slot()).is_equal("weapon")
	await _point(ui.get_node("%Hero"))
	assert_str(line.text).is_equal(LONG_NAME)
	assert_array(_state()).is_equal(state)


func test_slots_are_square_and_stand_clear_of_him() -> void:
	for slot: String in LATER_SLOTS:
		inventory.equipment[slot] = null
	_carry([sword])
	await _open()
	var hero := (ui.get_node("%Hero") as Control).get_global_rect()
	for slot: String in inventory.equipment:
		var cell: Rect2 = ui.get_slot_row(slot).get_global_rect()
		assert_float(cell.size.x).override_failure_message(slot).is_equal_approx(cell.size.y, 0.5)
		assert_bool(cell.intersects(hero)).override_failure_message(slot).is_false()


# ── Pictures ──────────────────────────────────────────────────────────────────


func test_every_slot_and_kind_has_a_picture() -> void:
	var slots: Array = inventory.equipment.keys() + LATER_SLOTS
	for slot: String in slots:
		assert_object(ItemPictures.of_slot(slot)).override_failure_message(slot).is_not_null()
		assert_object(ItemPictures.of_slot(slot)).is_not_same(ItemPictures.of_slot("unheard of"))
	for item: Item in [sword, potion, relic, _item("coat", "Coat", Item.Type.ARMOR, {})]:
		assert_object(ItemPictures.of_item(item)).override_failure_message(item.name).is_not_null()


func test_the_games_pictures_are_square_and_one_size() -> void:
	for file in DirAccess.get_files_at("res://data/items"):
		var item := load("res://data/items/" + file) as Item
		if item.icon:
			assert_vector(item.icon.get_size()).override_failure_message(file).is_equal(Vector2(192, 192))
	assert_object((load("res://data/items/sword_iron.tres") as Item).icon).is_not_null()
	assert_object((load("res://data/items/potion_health.tres") as Item).icon).is_not_null()


# ── Marks and hints ───────────────────────────────────────────────────────────


func test_what_he_picked_up_is_marked_new_until_he_has_looked() -> void:
	_carry([sword])
	await _open()
	await _press(KEY_I)
	inventory.add_item(axe)
	await _open()
	assert_bool(ui.is_new(axe)).is_true()
	await _press(KEY_I)
	await _open()
	assert_bool(ui.is_new(axe)).is_false()


func test_the_hints_follow_the_keys() -> void:
	_carry([sword])
	await _open()
	# Q shares its action with the left arrow, which goes to the pack instead
	assert_array(_hints()).contains(["Q", "E", "D", "W", "S", "R", "V"])
	assert_array(_hints()).not_contains(["Left", "Right", "A"])
	await _press(KEY_D)
	assert_array(_hints()).contains(["A"])
	assert_array(_hints()).not_contains(["D"])
	await _press(KEY_I)
	for change: Array in [["camera_left", KEY_Z], ["move_right", KEY_G], ["list_page_down", KEY_B]]:
		InputMap.action_erase_events(change[0])
		var event := InputEventKey.new()
		event.physical_keycode = change[1]
		InputMap.action_add_event(change[0], event)
	await _open()
	assert_array(_hints()).contains(["Z", "G", "B"])
	assert_array(_hints()).not_contains(["Q", "D", "V"])


# The key names on screen
func _hints() -> Array:
	var caps := ui.find_children("*", "Control", true, false).filter(
		func(c: Control) -> bool:
			return c.theme_type_variation in [&"KeyCap", &"KeyCapButton"] and c.is_visible_in_tree()
	)
	return caps.map(func(c: Control) -> String: return c.get("text"))


# `count` different items much like one another, four weapons to three of armour, two draughts and a key
func _fill(count: int) -> void:
	inventory.capacity = count
	for i in count:
		var kind: Array = [
			[Item.Type.WEAPON, "Iron Sword", "attack"],
			[Item.Type.ARMOR, "Mail Shirt", "defense"],
			[Item.Type.CONSUMABLE, "Bitter Draught", "heal"],
			[Item.Type.KEY, "Barrow Key", "none"],
		][[0, 0, 0, 0, 1, 1, 1, 2, 2, 3][i % 10]]
		inventory.add_item(_item("item%d" % i, "%s %d" % [kind[1], i], kind[0], {kind[2]: i % 9}))


# The fewest keys to `wanted` once the menu is open: to its kind either way round, then down from the first row or up
# from the last, by pages and single steps
func _route_to(wanted: Item) -> Array[Key]:
	var pack := PackList.of_kind(wanted.type, inventory)
	var filters: Array[Array] = [[KEY_E], [KEY_E, KEY_E], [KEY_Q, KEY_Q], [KEY_Q]]
	var page: int = ui.PAGE
	var at := pack.find(wanted)
	var best: Array[Key] = []
	for from_end: bool in [false, true]:
		var way := pack.size() - 1 - at if from_end else at
		var keys: Array = [KEY_R, KEY_W, KEY_S] if from_end else [KEY_V, KEY_S, KEY_W]
		for pages in range(floori(float(way) / page), floori(float(way) / page) + 2):
			if pages * page >= pack.size():
				continue
			var route: Array[Key] = []
			route.assign(filters[PackList.KINDS.find(wanted.type)])
			if from_end:
				route.append(KEY_W)
			for _i in pages:
				route.append(keys[0])
			for _i in absi(way - pages * page):
				route.append(keys[1] if way > pages * page else keys[2])
			if best.is_empty() or route.size() < best.size():
				best = route
	return best
