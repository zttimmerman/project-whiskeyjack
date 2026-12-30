extends GdUnitTestSuite

# The dialogue box (scenes/ui/DialogueUI.tscn) driven by real key events, through the real DialogueRunner
# autoload pointed at tests/fixtures/dialogue/ui_fixture.dialogue: a line, then three choices.

const UI_SCENE := "res://scenes/ui/DialogueUI.tscn"
const FIXTURES := "res://tests/fixtures/dialogue/"
const MAX_WAIT_FRAMES := 240

var ui: Control
var lines: Array[String] = []
var _dialogue_dir: String


func before_test() -> void:
	lines.clear()
	_dialogue_dir = DialogueRunner.dialogue_dir
	DialogueRunner.dialogue_dir = FIXTURES
	DialogueRunner.line_ready.connect(_on_line)
	ui = auto_free((load(UI_SCENE) as PackedScene).instantiate())
	add_child(ui)


func after_test() -> void:
	DialogueRunner.line_ready.disconnect(_on_line)
	if DialogueRunner.is_active():
		DialogueRunner._end()
	DialogueRunner.dialogue_dir = _dialogue_dir
	get_tree().paused = false
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func _on_line(_speaker: String, text: String, _choices: Array) -> void:
	lines.append(text)


func _frames(count: int) -> void:
	for _i in count:
		await get_tree().physics_frame


func _key(code: Key, pressed: bool) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = code
	event.keycode = code
	event.pressed = pressed
	Input.parse_input_event(event)
	Input.flush_buffered_events()


func _press(code: Key) -> void:
	_key(code, true)
	await _frames(2)
	_key(code, false)
	await _frames(2)


func _wait_for_line(text: String) -> void:
	for _i in MAX_WAIT_FRAMES:
		if not lines.is_empty() and lines.back() == text:
			return
		await get_tree().physics_frame


func _start() -> void:
	DialogueRunner.start("ui_fixture")
	await _wait_for_line("First line.")
	await _frames(2)


func test_the_box_shows_and_pauses_the_game_only_while_talking() -> void:
	assert_bool(ui.visible).is_false()
	await _start()
	assert_bool(ui.visible).is_true()
	assert_bool(get_tree().paused).is_true()
	DialogueRunner._end()
	assert_bool(ui.visible).is_false()
	assert_bool(get_tree().paused).is_false()


func test_interact_finishes_the_typing_then_moves_on() -> void:
	await _start()
	await _press(KEY_F)
	assert_str(lines.back()).is_equal("First line.")
	await _press(KEY_F)
	await _wait_for_line("Pick one.")
	assert_str(lines.back()).is_equal("Pick one.")
