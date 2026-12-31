extends GdUnitTestSuite

# The inventory and pause menus among each other and the real player, in Level 1: who gets which key depends on the
# order of the level's nodes, which a menu tested alone can't show.

const LEVEL := "res://scenes/world/Level1.tscn"

var level: Node3D
var player: CharacterBody3D
var inventory_ui: Control
var pause_menu: Control


func before_test() -> void:
	level = auto_free((load(LEVEL) as PackedScene).instantiate())
	level.process_mode = Node.PROCESS_MODE_PAUSABLE
	add_child(level)
	player = level.get_node("Player")
	inventory_ui = level.get_node("CanvasLayer/InventoryUI")
	pause_menu = level.get_node("CanvasLayer/PauseMenu")
	# Loading takes long enough to run many physics frames in one drawn frame, and the menus connect on a drawn one
	for _i in 3:
		await get_tree().process_frame
	await _frames(30)  # he settles on the floor


func after_test() -> void:
	AudioManager.stop_music()
	get_tree().paused = false
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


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


func test_one_press_opens_and_one_closes_the_inventory() -> void:
	for code: Key in [KEY_I, KEY_ESCAPE]:
		await _press(KEY_I)
		assert_bool(inventory_ui.visible).is_true()
		assert_bool(get_tree().paused).is_true()
		await _press(code)
		assert_bool(inventory_ui.visible).is_false()
		assert_bool(pause_menu.visible).is_false()
		assert_bool(get_tree().paused).is_false()


func test_keys_in_the_inventory_move_nothing_in_the_game() -> void:
	var from := player.global_position
	await _press(KEY_I)
	for code: Key in [KEY_S, KEY_W, KEY_SPACE]:
		await _press(code)
	assert_int(player.stats.attack).is_equal(15)  # Space is accept: it equipped the first sword
	await _press(KEY_F)
	assert_int(player.stats.attack).is_equal(10)
	await _press(KEY_I)
	assert_vector(player.global_position).is_equal_approx(from, Vector3.ONE * 0.05)


func test_a_dropped_potion_can_be_taken_back() -> void:
	await _press(KEY_I)
	await _press(KEY_W)  # up from the first item to the last: potions come after what's worn
	await _press(KEY_X)
	assert_bool(player.inventory.has_item("potion_health")).is_false()
	await _press(KEY_I)
	await _frames(3)
	await _press(KEY_F)
	assert_bool(player.inventory.has_item("potion_health")).is_true()


func test_the_pause_menu_works_by_keys() -> void:
	await _press(KEY_ESCAPE)
	assert_bool(pause_menu.visible).is_true()
	assert_bool(pause_menu.resume_btn.has_focus()).is_true()
	await _press(KEY_DOWN)
	assert_bool(pause_menu.save_btn.has_focus()).is_true()
	await _press(KEY_UP)
	await _press(KEY_ENTER)
	assert_bool(pause_menu.visible).is_false()
	assert_bool(get_tree().paused).is_false()
