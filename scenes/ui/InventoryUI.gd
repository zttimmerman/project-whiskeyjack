extends Control

## The inventory: what he carries by kind, the marked item and what it would change, the slots and his stats. Looking
## and acting are separate: up and down or a click mark an item, and only a named key or its button equips, uses or
## drops it. Keys are polled, as in DialogueUI: replays and automated playtests reach only Input polling.
## Slots come from Inventory.equipment; about nine fit.

const Actions := preload("res://scripts/inventory/InventoryActions.gd")
const DroppedItem := preload("res://scenes/items/DroppedItem.gd")
const KeyNames := preload("res://scripts/ui/KeyNames.gd")
const UiTheme := preload("res://scripts/ui/UiTheme.gd")

const KINDS := {
	Item.Type.WEAPON: ["Weapons", "Weapon"],
	Item.Type.ARMOR: ["Armour", "Armour"],
	Item.Type.CONSUMABLE: ["Supplies", "Consumable"],
	Item.Type.KEY: ["Keys", "Key item"],
}
const ACTION_NAMES := {
	Actions.Kind.EQUIP: "Equip", Actions.Kind.UNEQUIP: "Unequip", Actions.Kind.USE: "Use", Actions.Kind.NONE: ""
}
## The stats that can change, by CharacterStats property. Not speed: the player's movement doesn't read it yet
const STATS := {&"attack": "Attack", &"defense": "Defence"}  # and health, which has two numbers
## After the mark moves by itself (the item it was on is gone), acting is ignored for this long, so a hasty second
## press never lands on the next item
const GUARD_FRAMES := 18  # physics frames, 0.3 s
const REPEAT_DELAY := 24  # a held up or down key starts to repeat after these physics frames
const REPEAT_EVERY := 5

var _player: Node = null
var _inventory: Inventory = null
var _stats: CharacterStats = null
# One entry per row: copies of an item are the same object, so they share a row
var _shown: Array[Item] = []
var _rows: Array[Button] = []
var _slot_rows := {}  # slot name -> Button
var _current := -1
var _moved_itself_frame := -GUARD_FRAMES
var _held_frames := 0

@onready var _count: Label = %Count
@onready var _scroll: ScrollContainer = %Scroll
@onready var _list: VBoxContainer = %Rows
@onready var _detail: Control = %Detail
@onready var _name: Label = %ItemName
@onready var _kind: Label = %ItemKind
@onready var _description: RichTextLabel = %Description
@onready var _changes: HFlowContainer = %Changes
@onready var _note: Label = %Note
@onready var _main_action: Button = %MainAction
@onready var _drop_action: Button = %DropAction
@onready var _slots: VBoxContainer = %Slots
@onready var _stat_grid: GridContainer = %Stats
@onready var _hero: TextureRect = %Hero


func _ready() -> void:
	theme = UiTheme.current()
	visible = false
	_main_action.pressed.connect(_act)
	_drop_action.pressed.connect(_drop)
	(%CloseAction as Button).pressed.connect(_close)
	# Wait one frame so Player has finished _ready() and populated starting items
	await get_tree().process_frame
	_connect_player()


func _connect_player() -> void:
	_player = get_tree().get_first_node_in_group("player")
	if not _player:
		push_warning("InventoryUI: no node in group 'player' found")
		return
	_inventory = _player.get("inventory") as Inventory
	_stats = _player.get("stats") as CharacterStats
	if _player.has_signal(&"inventory_toggled"):
		_player.connect(&"inventory_toggled", _on_toggle)


## The marked item, or null with nothing to mark
func get_current_item() -> Item:
	return _shown[_current] if _current >= 0 else null


## The item rows, top to bottom
func get_rows() -> Array[Button]:
	return _rows


## A slot's row, or null for a slot the inventory doesn't have
func get_slot_row(slot: String) -> Button:
	return _slot_rows.get(slot)


## The text at the right of an item's row: how many, and whether it's worn
func get_row_tag(item: Item) -> String:
	return _tag_for(item)


## The lines saying what the marked item's action would change
func get_changes() -> Array[String]:
	var lines: Array[String] = []
	for line: Label in _changes.get_children():
		lines.append(line.text)
	return lines


# ── Open and close ────────────────────────────────────────────────────────────


func _on_toggle() -> void:
	if visible:
		_close()
	elif not get_tree().paused:  # another menu or a conversation is open
		_open()


func _open() -> void:
	if not _inventory or not _stats:
		return
	visible = true
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_held_frames = 0
	for hint: Array in [[%UpKey, "move_forward"], [%DownKey, "move_backward"]]:
		hint[0].text = KeyNames.for_action(hint[1])
	_refresh()
	# After a frame, since the picture takes the size its column was laid out at
	await get_tree().process_frame
	if visible:
		_hero.call("show_model", _player)


func _close() -> void:
	visible = false
	_hero.call("clear")
	get_tree().paused = false
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


# Closing keys come as events (PROCESS_MODE_ALWAYS, so they arrive while paused)
func _input(event: InputEvent) -> void:
	if visible and (event.is_action_pressed("open_inventory") or event.is_action_pressed("pause")):
		_close()
		get_viewport().set_input_as_handled()


func _physics_process(_delta: float) -> void:
	if not visible:
		return
	if Input.is_action_just_pressed("interact") or Input.is_action_just_pressed("ui_accept"):
		_act()
	elif Input.is_action_just_pressed("drop_item"):
		_drop()
	_poll_steps()


# A press moves the mark one row and wraps round; a held key goes on moving it, and stops at the ends
func _poll_steps() -> void:
	for step: Array in [[-1, "move_forward", "ui_up"], [1, "move_backward", "ui_down"]]:
		if Input.is_action_just_pressed(step[1]) or Input.is_action_just_pressed(step[2]):
			_held_frames = 0
			if not _shown.is_empty():
				_mark(posmod(_current + int(step[0]), _shown.size()))
			return
		if Input.is_action_pressed(step[1]) or Input.is_action_pressed(step[2]):
			_held_frames += 1
			var next := _current + int(step[0])
			var due := _held_frames >= REPEAT_DELAY and (_held_frames - REPEAT_DELAY) % REPEAT_EVERY == 0
			if due and next >= 0 and next < _shown.size():
				_mark(next)
			return


# ── Acting ────────────────────────────────────────────────────────────────────


func _act() -> void:
	var item := get_current_item()
	if item == null or _is_guarded():
		return
	if Actions.act(item, _inventory, _stats):
		_after_action(item)


func _drop() -> void:
	var item := get_current_item()
	if item == null or _is_guarded():
		return
	if Actions.drop(item, _inventory, _stats):
		DroppedItem.drop(item, _player as Node3D)
		_after_action(item)


func _after_action(item: Item) -> void:
	_refresh()
	if get_current_item() != item:
		_moved_itself_frame = Engine.get_physics_frames()
	_hero.call("show_model", _player)


func _is_guarded() -> bool:
	return Engine.get_physics_frames() - _moved_itself_frame < GUARD_FRAMES


# ── The list ──────────────────────────────────────────────────────────────────


# Rebuilds everything from the inventory. The mark stays on its item, or on the row that takes its place
func _refresh() -> void:
	var before := get_current_item()
	_clear(_list)
	_shown.clear()
	_rows.clear()
	for kind: Item.Type in KINDS:
		var of_kind := _inventory.items.filter(func(i: Item) -> bool: return i.type == kind)
		if of_kind.is_empty():
			continue
		_list.add_child(_label(KINDS[kind][0], &"Section"))
		for item: Item in of_kind:
			if not _shown.has(item):
				_add_item_row(item)
	if _shown.is_empty():
		_list.add_child(_label("You carry nothing.", &"Hint"))
	_count.text = "%d of %d carried" % [_inventory.items.size(), _inventory.capacity]
	_build_slots()
	_build_stats()
	var index := _shown.find(before) if before else 0
	_mark(index if index >= 0 else _current)


func _add_item_row(item: Item) -> void:
	var row := _row()
	var index := _rows.size()
	row.pressed.connect(func() -> void: _mark(index))
	row.get_child(0).add_child(_name_label(item.name))
	row.get_child(0).add_child(_label(_tag_for(item), &"Hint"))
	_list.add_child(row)
	_shown.append(item)
	_rows.append(row)


func _tag_for(item: Item) -> String:
	var count := _inventory.items.count(item)
	var parts := PackedStringArray()
	if count > 1:
		parts.append("×%d" % count)
	if not Actions.slot_of(item, _inventory).is_empty():
		parts.append("Equipped")
	return "  ".join(parts)


func _mark(index: int) -> void:
	_current = clampi(index, 0, _shown.size() - 1) if not _shown.is_empty() else -1
	for i in _rows.size():
		_set_marked(_rows[i], i == _current)
	_show_detail()
	_scroll_to_current()


# After the layout: a row has no place before it
func _scroll_to_current() -> void:
	await get_tree().process_frame
	if _current < 0 or _current >= _rows.size():
		return
	if _current == 0:
		_scroll.scroll_vertical = 0  # its heading too
	else:
		_scroll.ensure_control_visible(_rows[_current])


# ── The marked item ───────────────────────────────────────────────────────────


func _show_detail() -> void:
	var item := get_current_item()
	_detail.visible = item != null
	_clear(_changes)
	for slot: String in _slot_rows:
		_set_marked(_slot_rows[slot], false)
	if item == null:
		return
	var after := Actions.preview(item, _inventory, _stats)
	var action := Actions.main_action(item, _inventory, _stats)
	_name.text = item.name
	_kind.text = KINDS[item.type][1]
	_description.text = item.description
	_add_health_change(after.stats)
	for stat: StringName in STATS:
		_add_change(STATS[stat], _stats.get(stat), after.stats.get(stat))
	_note.text = _note_for(item, action, after.replaces)
	_note.visible = not _note.text.is_empty()
	_main_action.visible = action != Actions.Kind.NONE
	_main_action.set("caption", ACTION_NAMES[action])
	_drop_action.visible = Actions.can_drop(item)
	if _slot_rows.has(after.slot):
		_set_marked(_slot_rows[after.slot], true)


func _add_health_change(after: CharacterStats) -> void:
	if after.max_hp == _stats.max_hp:
		_add_change("Health", _stats.current_hp, after.current_hp)
		return
	var text := "Health %d/%d → %d/%d" % [_stats.current_hp, _stats.max_hp, after.current_hp, after.max_hp]
	_changes.add_child(_label(text, &"Better" if after.max_hp > _stats.max_hp else &"Worse"))


func _add_change(stat_name: String, now: int, then: int) -> void:
	if now != then:
		_changes.add_child(_label("%s %d → %d" % [stat_name, now, then], &"Better" if then > now else &"Worse"))


func _note_for(item: Item, action: Actions.Kind, replaces: Item) -> String:
	if replaces:
		return "Replaces %s" % replaces.name
	if action == Actions.Kind.NONE:
		if item.type == Item.Type.CONSUMABLE:
			return "You're at full health." if item.stats_modifier.has("heal") else "It would do nothing now."
		if not _inventory.slot_needed_first(item).is_empty():
			return "Needs something on your %s first." % _inventory.slot_needed_first(item)
		return "You can't use or drop this."
	return ""


# ── Slots and stats ───────────────────────────────────────────────────────────


func _build_slots() -> void:
	_clear(_slots)
	_slot_rows.clear()
	for slot: String in _inventory.equipment:
		var worn: Item = _inventory.equipment[slot]
		var row := _row()
		var slot_name := _label(slot.capitalize(), &"Hint")
		slot_name.custom_minimum_size.x = 72
		row.get_child(0).add_child(slot_name)
		if worn:
			row.get_child(0).add_child(_name_label(worn.name))
			row.pressed.connect(func() -> void: _mark(_shown.find(worn)))
		else:
			row.get_child(0).add_child(_label("–", &"Hint"))
		_slots.add_child(row)
		_slot_rows[slot] = row


func _build_stats() -> void:
	_clear(_stat_grid)
	var lines := [
		["Level", "%d" % _stats.level],
		["Experience", "%d / %d" % [_stats.experience, _stats.experience_to_next_level]],
		["Health", "%d / %d" % [_stats.current_hp, _stats.max_hp]],
		["Attack", "%d" % _stats.attack],
		["Defence", "%d" % _stats.defense],
	]
	for line: Array in lines:
		var stat_name := _label(line[0], &"Hint")
		stat_name.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		_stat_grid.add_child(stat_name)
		var value := _label(line[1], &"Fact")
		value.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		_stat_grid.add_child(value)


# ── Pieces ────────────────────────────────────────────────────────────────────


# A clickable row whose parts go in its first child
func _row() -> Button:
	var row := Button.new()
	row.theme_type_variation = &"Row"
	row.focus_mode = Control.FOCUS_NONE  # the menu marks the current row itself
	row.custom_minimum_size.y = 29
	var parts := HBoxContainer.new()
	parts.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parts.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	parts.offset_left = 12
	parts.offset_right = -8
	row.add_child(parts)
	return row


func _set_marked(row: Button, marked: bool) -> void:
	row.theme_type_variation = &"RowCurrent" if marked else &"Row"
	for part: Label in row.get_child(0).get_children():
		if part.has_meta(&"name"):
			part.theme_type_variation = &"FactCurrent" if marked else &"Fact"


# Takes the row's free width; the whole name is in the detail column
func _name_label(text: String) -> Label:
	var label := _label(text, &"Fact")
	label.set_meta(&"name", true)
	label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	label.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	return label


func _label(text: String, style: StringName) -> Label:
	var label := Label.new()
	label.text = text
	label.theme_type_variation = style
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	return label


func _clear(box: Node) -> void:
	for child in box.get_children():
		box.remove_child(child)
		child.queue_free()
