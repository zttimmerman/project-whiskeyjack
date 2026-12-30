extends Control

## The dialogue box: shows DialogueRunner's lines and choices, and pauses the game while it's open. Keys and
## mouse both do everything. Interact (or Enter, or a click) ends the typing, then moves on; with choices on
## screen, up and down move the marked one, interact picks it, and a number key or a click picks its own.
## Actions are polled, as the player's are: replays and automated playtests reach only Input polling.

const KeyNames := preload("res://scripts/ui/KeyNames.gd")
const UiTheme := preload("res://scripts/ui/UiTheme.gd")

const TYPEWRITER_SPEED: float = 45.0  # characters per second
## Choices ignore a pick for this long after they show, so a press meant to end the typing never answers for him
const CHOICE_GUARD_FRAMES := 18  # physics frames, 0.3 s
## Room for two lines, so a talk's short lines keep one box size; with choices the box hugs its text instead, to
## leave the speaker's face in view
const TEXT_MIN_HEIGHT := 62.0

var _chars_revealed: float = 0.0
var _full_char_count: int = 0
var _typing_done: bool = true
var _has_choices: bool = false
var _choice_buttons: Array[Button] = []
var _current: int = 0
# The physics frame the box opened on (its press belongs to the player) and the one its choices showed on
var _opened_frame: int = 0
var _choices_frame: int = 0

@onready var _speaker_label: Label = %Speaker
@onready var _dialogue_text: RichTextLabel = %Text
@onready var _choices_box: VBoxContainer = %Choices
@onready var _hint: Control = %Hint
@onready var _hint_key: Label = %HintKey
@onready var _hint_action: Label = %HintAction


func _ready() -> void:
	theme = UiTheme.current()
	hide()
	DialogueRunner.dialogue_started.connect(_on_dialogue_started)
	DialogueRunner.line_ready.connect(_on_line_ready)
	DialogueRunner.dialogue_ended.connect(_on_dialogue_ended)


func is_typing() -> bool:
	return not _typing_done


## The marked choice's index, or -1 while no choices are on screen
func get_current_choice() -> int:
	return _current if _typing_done and _has_choices else -1


func _process(delta: float) -> void:
	if _typing_done:
		return
	_chars_revealed += TYPEWRITER_SPEED * delta
	if int(_chars_revealed) >= _full_char_count:
		_finish_typing()
	else:
		_dialogue_text.visible_characters = int(_chars_revealed)


func _physics_process(_delta: float) -> void:
	if not visible or Engine.get_physics_frames() <= _opened_frame + 1:
		return
	if Input.is_action_just_pressed("interact") or Input.is_action_just_pressed("ui_accept"):
		if get_current_choice() >= 0:
			_pick(_current)
		else:
			_continue()
	elif Input.is_action_just_pressed("move_forward") or Input.is_action_just_pressed("ui_up"):
		_mark(_current - 1)
	elif Input.is_action_just_pressed("move_backward") or Input.is_action_just_pressed("ui_down"):
		_mark(_current + 1)


# Number keys have no action of their own
func _input(event: InputEvent) -> void:
	var key := event as InputEventKey
	if not visible or key == null or not key.pressed or key.echo:
		return
	var code := key.physical_keycode if key.physical_keycode != KEY_NONE else key.keycode
	var number := -1
	if code >= KEY_1 and code <= KEY_9:
		number = code - KEY_1
	elif code >= KEY_KP_1 and code <= KEY_KP_9:
		number = code - KEY_KP_1
	if number >= 0:
		_pick(number)
		get_viewport().set_input_as_handled()


# A click anywhere but on a choice
func _gui_input(event: InputEvent) -> void:
	var click := event as InputEventMouseButton
	if click and click.pressed and click.button_index == MOUSE_BUTTON_LEFT:
		_continue()
		accept_event()


# Ends the typing, or moves on from a line without choices
func _continue() -> void:
	if not _typing_done:
		_finish_typing()
	elif not _has_choices:
		DialogueRunner.advance()


func _pick(index: int) -> void:
	if get_current_choice() < 0 or index >= _choice_buttons.size():
		return
	if Engine.get_physics_frames() - _choices_frame < CHOICE_GUARD_FRAMES:
		return
	_mark(index)
	DialogueRunner.advance(index)


func _mark(index: int) -> void:
	if get_current_choice() < 0:
		return
	_current = posmod(index, _choice_buttons.size())
	for i in _choice_buttons.size():
		_choice_buttons[i].theme_type_variation = &"OptionCurrent" if i == _current else &"Option"


func _finish_typing() -> void:
	_typing_done = true
	_dialogue_text.visible_characters = -1
	_choices_frame = Engine.get_physics_frames()
	_choices_box.modulate.a = 1.0
	_hint_action.text = "Choose" if _has_choices else "Continue"
	_hint.modulate.a = 1.0
	_mark(0)


func _on_dialogue_started(_dialogue_id: String) -> void:
	_opened_frame = Engine.get_physics_frames()
	_hint_key.text = KeyNames.for_action("interact")
	_hint_key.visible = not _hint_key.text.is_empty()
	show()
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func _on_line_ready(speaker: String, text: String, choices: Array) -> void:
	_speaker_label.text = speaker
	_dialogue_text.text = text
	_dialogue_text.visible_characters = 0
	_chars_revealed = 0.0
	_typing_done = false
	_full_char_count = _dialogue_text.get_total_character_count()
	_has_choices = choices.size() > 0
	_dialogue_text.custom_minimum_size.y = 0.0 if _has_choices else TEXT_MIN_HEIGHT
	_build_choices(choices)
	# Laid out from the start but unseen until the line is typed, so the box never changes size mid-line
	_choices_box.visible = _has_choices
	_choices_box.modulate.a = 0.0
	_hint.modulate.a = 0.0


func _build_choices(choices: Array) -> void:
	for button in _choice_buttons:
		_choices_box.remove_child(button)
		button.queue_free()
	_choice_buttons.clear()
	for i in choices.size():
		var button := Button.new()
		button.text = "%d.  %s" % [i + 1, choices[i].get("text", "")]
		button.alignment = HORIZONTAL_ALIGNMENT_LEFT
		button.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		button.focus_mode = Control.FOCUS_NONE  # the box marks the current choice itself
		button.theme_type_variation = &"Option"
		button.pressed.connect(_pick.bind(i))
		button.gui_input.connect(_on_choice_gui_input.bind(i))
		_choices_box.add_child(button)
		_choice_buttons.append(button)


# Only a moving mouse marks a choice: one that was already lying there when the choices showed doesn't
func _on_choice_gui_input(event: InputEvent, index: int) -> void:
	if event is InputEventMouseMotion and index != _current:
		_mark(index)


func _on_dialogue_ended() -> void:
	get_tree().paused = false
	hide()
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
