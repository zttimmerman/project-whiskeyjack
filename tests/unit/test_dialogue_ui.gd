extends GdUnitTestSuite

# The dialogue box (scenes/ui/DialogueUI.tscn) driven by real key events, through the real DialogueRunner
# autoload pointed at tests/fixtures/dialogue/ui_fixture.dialogue: a line, then three choices.

const UI_SCENE := "res://scenes/ui/DialogueUI.tscn"
const FIXTURES := "res://tests/fixtures/dialogue/"
const MAX_WAIT_FRAMES := 240
const GUARD_FRAMES := 24  # longer than the box ignores a pick after showing its choices
const WINDOW := Vector2i(1152, 648)
# scripts/ui/UiTheme.gd lists them
const STYLES := [
	"Heading",
	"BodyText",
	"Hint",
	"KeyCap",
	"Option",
	"OptionCurrent",
	"Prompt",
	"PanelContainer",
	"Section",
	"Fact",
	"FactCurrent",
	"Better",
	"Worse",
	"Row",
	"RowCurrent",
	"KeyButton",
	"Well",
	"SmallText",
	"VScrollBar",
	"MenuPanel",
	"Plate",
	"Inset",
	"HeadingQuiet",
	"BetterBig",
	"WorseBig",
	"Chip",
	"ChipCurrent",
	"SlotCell",
	"SlotCurrent",
	"SlotTarget",
	"PlateTitle",
	"SmallFact",
	"KeyCapButton",
	"WellLit"
]
# Every 16:9 window lays the box out at the project's own size (window/stretch); the raw sizes are the harder case
const SIZES: Array[Vector2i] = [WINDOW, Vector2i(1280, 720), Vector2i(1920, 1080)]

var ui: Control
var lines: Array[String] = []
var _dialogue_dir: String
var _root_size: Vector2i


func before_test() -> void:
	lines.clear()
	_root_size = get_tree().root.size
	get_tree().root.size = WINDOW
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
	get_tree().root.size = _root_size
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func _on_line(_speaker: String, text: String, _options: Array) -> void:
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


# To the line with three choices, typed out and past the moment that ignores a pick
func _to_choices() -> void:
	await _start()
	await _press(KEY_F)
	await _press(KEY_F)
	await _wait_for_line("Pick one.")
	await _press(KEY_F)
	await _frames(GUARD_FRAMES)


func _click(at: Vector2) -> void:
	for pressed: bool in [true, false]:
		var event := InputEventMouseButton.new()
		event.button_index = MOUSE_BUTTON_LEFT
		event.position = at
		event.global_position = at
		event.pressed = pressed
		get_viewport().push_input(event)
		await _frames(2)


func _choices() -> Array[Button]:
	var found: Array[Button] = []
	for button: Button in ui.find_children("*", "Button", true, false):
		if not button.is_queued_for_deletion():
			found.append(button)
	return found


# ── Choosing by keys ──────────────────────────────────────────────────────────


func test_the_press_that_ends_a_line_never_picks() -> void:
	await _start()
	await _press(KEY_F)
	await _press(KEY_F)
	await _wait_for_line("Pick one.")
	await _press(KEY_F)  # ends the typing
	await _press(KEY_F)  # and a hasty second one
	await _frames(4)
	assert_str(lines.back()).is_equal("Pick one.")
	await _frames(GUARD_FRAMES)
	await _press(KEY_F)
	await _wait_for_line("You said alpha.")
	assert_str(lines.back()).is_equal("You said alpha.")


func test_up_and_down_move_the_current_choice_and_wrap() -> void:
	await _to_choices()
	assert_int(ui.get_current_choice()).is_equal(0)
	var expected := [[KEY_DOWN, 1], [KEY_S, 2], [KEY_DOWN, 0], [KEY_UP, 2], [KEY_W, 1]]
	for step: Array in expected:
		await _press(step[0])
		assert_int(ui.get_current_choice()).is_equal(step[1])
	await _press(KEY_F)
	await _wait_for_line("You said beta.")
	assert_str(lines.back()).is_equal("You said beta.")


func test_a_number_key_picks_its_choice() -> void:
	await _to_choices()
	await _press(KEY_7)
	await _frames(4)
	assert_str(lines.back()).is_equal("Pick one.")
	await _press(KEY_3)
	await _wait_for_line("You said gamma.")
	assert_str(lines.back()).is_equal("You said gamma.")


func test_enter_works_as_interact_does() -> void:
	await _to_choices()
	await _press(KEY_ENTER)
	await _wait_for_line("You said alpha.")
	assert_str(lines.back()).is_equal("You said alpha.")


func test_only_the_current_choice_is_marked() -> void:
	await _to_choices()
	await _press(KEY_DOWN)
	var marks := _choices().map(func(b: Button) -> bool: return b.theme_type_variation == &"OptionCurrent")
	assert_array(marks).is_equal([false, true, false])


func test_choice_keys_do_nothing_before_the_choices_show() -> void:
	await _start()
	await _press(KEY_DOWN)
	await _press(KEY_2)
	await _frames(4)
	assert_str(lines.back()).is_equal("First line.")


func test_the_last_press_ends_the_talk() -> void:
	await _to_choices()
	await _press(KEY_F)
	await _wait_for_line("You said alpha.")
	await _press(KEY_F)
	await _press(KEY_F)
	await _frames(4)
	assert_bool(ui.visible).is_false()
	assert_bool(DialogueRunner.is_active()).is_false()


# Player.interact() opens the box on the frame of the press, and the box polls the same press in the same frame
func test_the_press_that_starts_a_talk_does_not_skip_its_first_line() -> void:
	_key(KEY_F, true)
	await get_tree().physics_frame
	DialogueRunner.start("ui_fixture")
	await _wait_for_line("First line.")
	await _frames(2)
	assert_bool(ui.is_typing()).is_true()
	_key(KEY_F, false)


# ── Choosing by mouse ─────────────────────────────────────────────────────────


func test_a_click_moves_on_and_a_click_on_a_choice_picks_it() -> void:
	await _start()
	var middle := (ui.get_node("%Text") as Control).get_global_rect().get_center()
	await _click(middle)
	await _click(middle)
	await _wait_for_line("Pick one.")
	await _frames(2)
	middle = (ui.get_node("%Text") as Control).get_global_rect().get_center()
	await _click(middle)
	await _frames(GUARD_FRAMES)
	await _click(middle)
	assert_str(lines.back()).override_failure_message("a click beside the choices picked one").is_equal("Pick one.")
	await _click(_choices()[1].get_global_rect().get_center())
	await _wait_for_line("You said beta.")
	assert_str(lines.back()).is_equal("You said beta.")


# ── The box ───────────────────────────────────────────────────────────────────


func test_the_hint_names_the_interact_key() -> void:
	await _start()
	await _press(KEY_F)
	var key := ui.get_node("%HintKey") as Label
	assert_bool(key.is_visible_in_tree()).is_true()
	assert_str(key.text).is_equal("F")


# The longest line and the most choices in data/dialogues, together, in every look
func test_the_longest_text_fits_the_box() -> void:
	var longest := ""
	var most: Array = []
	for file in ResourceLoader.list_directory("res://data/dialogues/"):
		if not file.ends_with(".dialogue"):
			continue
		var resource := load("res://data/dialogues/" + file) as DialogueResource
		for id: String in resource.lines:
			var line: Dictionary = resource.lines[id]
			if line.get("type", "") == "dialogue" and String(line.get("text", "")).length() > longest.length():
				longest = line.text
			var responses: Array = line.get("responses", [])
			if responses.size() > most.size():
				most = responses.map(func(r: String) -> Dictionary: return {"text": resource.lines[r].text})
	assert_int(longest.length()).is_greater(60)
	assert_int(most.size()).is_greater_equal(2)
	var looks := Array(ResourceLoader.list_directory("res://scenes/ui/themes/")).filter(
		func(f: String) -> bool: return f.ends_with(".tres")
	)
	assert_array(looks).is_not_empty()
	for look: String in looks:
		for window in SIZES:
			await _check_fit(load("res://scenes/ui/themes/" + look), window, longest, most)


func test_every_look_defines_every_named_style() -> void:
	for file in ResourceLoader.list_directory("res://scenes/ui/themes/"):
		if file.ends_with(".tres"):
			var look: Theme = load("res://scenes/ui/themes/" + file)
			assert_array(Array(look.get_type_list())).override_failure_message(file).contains(STYLES)


func _check_fit(look: Theme, window: Vector2i, text: String, choices: Array) -> void:
	var at := "%s at %s" % [look.resource_path.get_file(), window]
	var view := SubViewport.new()
	view.size = window
	add_child(view)
	var box: Control = (load(UI_SCENE) as PackedScene).instantiate()
	view.add_child(box)
	box.theme = look
	box.show()
	box._on_line_ready("Idrenna", text, choices)
	await _frames(3)
	var panel := (box.get_node("DialoguePanel") as Control).get_global_rect()
	assert_bool(Rect2(Vector2.ZERO, window).encloses(panel)).override_failure_message("%s: %s" % [at, panel]).is_true()
	var words := box.get_node("%Text") as RichTextLabel
	assert_int(words.get_content_height()).override_failure_message(at).is_less_equal(ceili(words.size.y))
	for part: Control in box.get_node("DialoguePanel").find_children("*", "Control", true, false):
		if part.is_visible_in_tree():
			var ok := panel.grow(0.5).encloses(part.get_global_rect())
			assert_bool(ok).override_failure_message("%s: %s leaves the box" % [at, part.name]).is_true()
	view.free()


# ── Other menus ───────────────────────────────────────────────────────────────


func test_the_quest_log_key_does_nothing_during_a_talk() -> void:
	var log_ui: Control = auto_free((load("res://scenes/ui/QuestLogUI.tscn") as PackedScene).instantiate())
	add_child(log_ui)
	await _start()
	await _press(KEY_L)
	assert_bool(log_ui.visible).is_false()
	assert_bool(get_tree().paused).is_true()


func test_the_hud_panel_makes_way_for_the_box() -> void:
	var hud: Control = auto_free((load("res://scenes/ui/HUD.tscn") as PackedScene).instantiate())
	add_child(hud)
	await _start()
	assert_bool(hud.hp_panel.visible).is_false()
	DialogueRunner._end()
	assert_bool(hud.hp_panel.visible).is_true()
