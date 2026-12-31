extends RefCounted

## The names of the keys bound to an action, read from the Input Map, so what's on screen follows a rebinding.


## The action's first keyboard key as it's printed on this keyboard ("F"), else its mouse button, else "". With
## `not_on`, a key that action has too is passed over: menus share the camera's Q and E, but not its arrows
static func for_action(action: StringName, not_on: StringName = &"") -> String:
	var mouse := ""
	var taken := _keys(not_on) if not_on else PackedStringArray()
	for event in InputMap.action_get_events(action):
		if event is InputEventKey:
			var key := _key_name(event as InputEventKey)
			if key not in taken:
				return key
		if event is InputEventMouseButton and mouse.is_empty():
			mouse = event.as_text()
	return mouse


static func _keys(action: StringName) -> PackedStringArray:
	var keys := PackedStringArray()
	for event in InputMap.action_get_events(action):
		if event is InputEventKey:
			keys.append(_key_name(event as InputEventKey))
	return keys


static func _key_name(event: InputEventKey) -> String:
	if event.physical_keycode == KEY_NONE:
		return OS.get_keycode_string(event.keycode)
	var code := event.physical_keycode
	if DisplayServer.get_name() != "headless":  # the headless display knows no keyboard layout
		code = DisplayServer.keyboard_get_keycode_from_physical(code)
	return OS.get_keycode_string(code)
