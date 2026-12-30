extends Control

const UiTheme := preload("res://scripts/ui/UiTheme.gd")

@onready var panel: PanelContainer = $MainPanel
@onready var resume_btn: Button = $MainPanel/Margin/VBox/ResumeButton
@onready var save_btn: Button = $MainPanel/Margin/VBox/SaveButton
@onready var load_btn: Button = $MainPanel/Margin/VBox/LoadButton
@onready var quit_btn: Button = $MainPanel/Margin/VBox/QuitButton
@onready var saved_label: Label = $MainPanel/Margin/VBox/SavedLabel


func _ready() -> void:
	theme = UiTheme.current()
	hide()
	# One marked choice, by arrow keys or a moving mouse
	for button: Button in [resume_btn, save_btn, load_btn, quit_btn]:
		button.mouse_entered.connect(button.grab_focus)
	resume_btn.pressed.connect(_on_resume_pressed)
	save_btn.pressed.connect(_on_save_pressed)
	load_btn.pressed.connect(_on_load_pressed)
	quit_btn.pressed.connect(_on_quit_pressed)


func _input(event: InputEvent) -> void:
	if event.is_action_pressed("pause"):
		if visible:
			_do_resume()
		elif not get_tree().paused:
			_do_open()
		else:
			return
		get_viewport().set_input_as_handled()


func _do_open() -> void:
	saved_label.hide()
	show()
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	resume_btn.grab_focus()


func _do_resume() -> void:
	hide()
	get_tree().paused = false
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _on_resume_pressed() -> void:
	_do_resume()


func _on_save_pressed() -> void:
	SaveManager.save_game()
	saved_label.text = "Game Saved!"
	saved_label.show()
	# create_timer defaults to process_always=true so it ticks through pause
	await get_tree().create_timer(1.5).timeout
	if is_instance_valid(saved_label):
		saved_label.hide()


func _on_load_pressed() -> void:
	_do_resume()
	# Reload the scene before applying the save, so enemies killed since the save come back
	GameManager.reload_from_save()


func _on_quit_pressed() -> void:
	get_tree().paused = false
	get_tree().quit()
