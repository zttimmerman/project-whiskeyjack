extends Node
## Parks an agent's capture window past the screen's bottom-right corner, so it never covers the human's work.
## Does nothing unless scripts/tools/quiet_godot.sh sets WHISKEYJACK_PARK_WINDOW=<width>x<height>.

const ENV := "WHISKEYJACK_PARK_WINDOW"
## Pixels left on screen: with none, macOS stops drawing the window and captures go stale
const SLIVER := 4


func _enter_tree() -> void:
	var size := parse_size(OS.get_environment(ENV))
	if size == Vector2i.ZERO or DisplayServer.get_name() == "headless":
		return
	var window := get_window()
	window.borderless = true
	window.position = DisplayServer.screen_get_position() + DisplayServer.screen_get_size() - Vector2i.ONE * SLIVER
	window.size = size


static func parse_size(text: String) -> Vector2i:
	var parts := text.split("x")
	if parts.size() != 2 or not parts[0].is_valid_int() or not parts[1].is_valid_int():
		return Vector2i.ZERO
	var size := Vector2i(int(parts[0]), int(parts[1]))
	return size if size.x > 0 and size.y > 0 else Vector2i.ZERO
