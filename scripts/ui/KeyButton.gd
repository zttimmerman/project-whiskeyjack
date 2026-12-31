extends Button

## A button that shows the key doing the same thing: "[F] Equip". Set `caption`; the key follows the Input Map.

const KeyNames := preload("res://scripts/ui/KeyNames.gd")

@export var action: StringName = &""
## See KeyNames.for_action
@export var not_on: StringName = &""
@export var caption: String = "":
	set(value):
		caption = value
		_refresh()

@onready var _row := HBoxContainer.new()
@onready var _key := Label.new()
@onready var _caption := Label.new()


func _ready() -> void:
	focus_mode = Control.FOCUS_NONE  # keys are polled by the menu, so a focused button would act twice
	theme_type_variation = &"KeyButton"
	_row.add_theme_constant_override("separation", 10)
	_row.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_row.alignment = BoxContainer.ALIGNMENT_CENTER
	_key.theme_type_variation = &"KeyCap"
	_key.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_caption.theme_type_variation = &"Fact"
	for part: Control in [_row, _key, _caption]:
		part.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_row)
	_row.add_child(_key)
	_row.add_child(_caption)
	_row.minimum_size_changed.connect(_fit)
	_refresh()


## Reads the key again, in case it was rebound
func refresh_key() -> void:
	_refresh()


func _refresh() -> void:
	if not is_node_ready():
		return
	_key.text = KeyNames.for_action(action, not_on)
	_key.visible = not _key.text.is_empty()
	_caption.text = caption
	_fit()


# A Button doesn't grow with its children
func _fit() -> void:
	custom_minimum_size = _row.get_combined_minimum_size() + Vector2(24, 10)
