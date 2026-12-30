extends RefCounted

## The names of the keys bound to an action, read from the Input Map, so what's on screen follows a rebinding.


## The action's first keyboard key as it's printed on this keyboard ("F"), else its mouse button, else ""
static func for_action(action: StringName) -> String:
	var mouse := ""
	for event in InputMap.action_get_events(action):
		if event is InputEventKey:
			return _key_name(event as InputEventKey)
		if event is InputEventMouseButton and mouse.is_empty():
			mouse = event.as_text()
	return mouse


static func _key_name(event: InputEventKey) -> String:
	if event.physical_keycode == KEY_NONE:
		return OS.get_keycode_string(event.keycode)
	var code := event.physical_keycode
	if DisplayServer.get_name() != "headless":  # the headless display knows no keyboard layout
		code = DisplayServer.keyboard_get_keycode_from_physical(code)
	return OS.get_keycode_string(code)
