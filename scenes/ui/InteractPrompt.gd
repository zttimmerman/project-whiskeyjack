extends Control

## The interact prompt (design bible §6 The hub, §7): the key and what it would do, "F  Talk to Idrenna". Shown only
## while the player has something to use and the game is running. Instanced in the HUD.

const InteractFinder := preload("res://scripts/interaction/InteractFinder.gd")
const KeyNames := preload("res://scripts/ui/KeyNames.gd")
const UiTheme := preload("res://scripts/ui/UiTheme.gd")

var _player: Node = null

@onready var _key: Label = %Key
@onready var _action: Label = %Action


func _ready() -> void:
	theme = UiTheme.current()
	visible = false


func _process(_delta: float) -> void:
	if not is_instance_valid(_player):
		_player = get_tree().get_first_node_in_group("player")
	var thing: Node3D = null
	if not get_tree().paused and is_instance_valid(_player) and _player.has_method("get_interact_target"):
		thing = _player.call("get_interact_target")
	visible = thing != null
	if visible:
		_key.text = KeyNames.for_action("interact")
		_key.visible = not _key.text.is_empty()
		_action.text = InteractFinder.prompt_for(thing)
