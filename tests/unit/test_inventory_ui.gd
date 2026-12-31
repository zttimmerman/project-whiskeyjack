extends "res://tests/doubles/inventory_ui_case.gd"

# The inventory menu by key and mouse: opening, looking, acting and what it shows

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
	var state := _state()
	await _open()
	var seen: Array[Item] = []
	for _i in 4:
		seen.append(ui.get_current_item())
		await _press(KEY_DOWN)
	assert_array(seen).contains_exactly([axe, sword, potion, relic])
	for row: Control in ui.get_rows():
		await _click(row)
	for code: Key in [KEY_V, KEY_R, KEY_E, KEY_Q, KEY_D, KEY_S, KEY_D, KEY_F, KEY_Q, KEY_A]:
		await _press(code)
	for slot: String in inventory.equipment:
		await _click(ui.get_slot_row(slot))
	assert_array(_state()).is_equal(state)


func test_up_and_down_wrap() -> void:
	_carry([sword, axe, potion])
	await _open()
	for step: Array in [[KEY_W, potion], [KEY_S, axe], [KEY_S, sword], [KEY_UP, axe]]:
		await _press(step[0])
		assert_object(ui.get_current_item()).is_same(step[1])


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
	await _click(ui.get_rows()[0])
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
	assert_array(inventory.items).contains_exactly([sword])
	var dropped := get_tree().get_nodes_in_group("dropped_item")
	assert_int(dropped.size()).is_equal(1)
	assert_object(dropped[0].item).is_same(axe)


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
	assert_array(inventory.items).contains_exactly([sword, relic])
	await _press(KEY_F)
	assert_object(inventory.equipment["weapon"]).is_null()
	await _frames(GUARD_FRAMES)
	await _press(KEY_F)
	assert_object(inventory.equipment["weapon"]).is_same(sword)


# ── What it shows ─────────────────────────────────────────────────────────────


func test_it_shows_what_the_item_would_change() -> void:
	_carry([sword, axe, potion])
	inventory.equip_item(sword, stats)
	stats.current_hp = 40
	await _open()
	assert_array(ui.get_changes()).contains_exactly(["Attack 15 → 18"])
	assert_str(_text("%WornName")).is_equal("Iron Sword")
	assert_bool((ui.get_node("%Worn") as Control).is_visible_in_tree()).is_true()
	await _press(KEY_DOWN)
	assert_array(ui.get_changes()).contains_exactly(["Attack 15 → 4"])  # his fists
	assert_bool((ui.get_node("%Worn") as Control).is_visible_in_tree()).is_false()
	await _press(KEY_DOWN)
	assert_array(ui.get_changes()).contains_exactly(["Health 40 → 70"])


# His own attack stays 10 underneath: only what an empty hand does with it changes
func test_attack_is_his_fists_when_his_hand_is_empty() -> void:
	_carry([sword])
	await _open()
	assert_array(ui.get_changes()).contains_exactly(["Attack 4 → 15"])
	assert_array(_shown_stats()).contains(["Attack 4"])
	await _press(KEY_F)
	assert_array(_shown_stats()).contains(["Attack 15"])
	assert_str(_text("%Note")).is_empty()
	await _press(KEY_F)
	assert_array(_shown_stats()).contains(["Attack 4"])
	assert_int(stats.attack).is_equal(10)


func _shown_stats() -> Array:
	return ui._stat_row.get_children().map(
		func(pair: Node) -> String: return "%s %s" % [pair.get_child(0).text, pair.get_child(1).text]
	)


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


# Twenty different items with long names and long text, and every slot the hero may get
func test_a_full_inventory_with_long_text_fits() -> void:
	for slot: String in LATER_SLOTS:
		inventory.equipment[slot] = null
	var i := 0
	while not inventory.is_full():
		var gear := _item(
			"gear%d" % i, LONG_NAME.left(NAME_LIMIT), Item.Type.WEAPON, {"attack": 5, "defense": 1, "max_hp": 10}
		)
		gear.description = LONG_TEXT.left(TEXT_LIMIT)
		inventory.add_item(gear)
		i += 1
	for slot: String in inventory.equipment:
		inventory.equipment[slot] = inventory.items[0]
	# The most a piece can say: every number changes, and it replaces one with the longest name
	inventory.items[-1].stats_modifier = {"attack": 1, "defense": -3, "max_hp": 40}
	await _open()
	await _press(KEY_UP)
	assert_object(ui.get_current_item()).is_same(inventory.items[-1])
	assert_array(ui.get_changes()).contains_exactly(["Max health 100 → 130", "Attack 10 → 6", "Defence 5 → 1"])
	var row: Control = ui.get_rows()[-1]
	var scroll := (ui.get_node("%Scroll") as Control).get_global_rect()
	(
		assert_bool(scroll.grow(0.5).encloses(row.get_global_rect()))
		. override_failure_message("last row off view")
		. is_true()
	)
	var words := ui.get_node("%Description") as RichTextLabel
	assert_int(words.get_content_height()).is_less_equal(ceili(words.size.y))
	for half: String in ["%Pack", "%Man"]:
		var panel := (ui.get_node(half) as Control).get_global_rect()
		assert_bool(Rect2(Vector2.ZERO, WINDOW).encloses(panel)).override_failure_message(str(panel)).is_true()
		for part: Control in ui.get_node(half).find_children("*", "Control", true, false):
			if part.is_visible_in_tree() and not ui.get_node("%Scroll").is_ancestor_of(part):
				var ok := panel.grow(0.5).encloses(part.get_global_rect())
				var where := "%s leaves its half: %s" % [part.name, part.get_global_rect()]
				assert_bool(ok).override_failure_message(where).is_true()
	assert_float((ui.get_node("%Hero") as Control).size.y).is_greater_equal(HERO_HEIGHT)


func test_the_games_items_keep_to_what_the_plate_holds() -> void:
	for file in DirAccess.get_files_at("res://data/items"):
		var item := load("res://data/items/" + file) as Item
		assert_int(item.name.length()).override_failure_message(file).is_less_equal(NAME_LIMIT)
		assert_int(item.description.length()).override_failure_message(file).is_less_equal(TEXT_LIMIT)
