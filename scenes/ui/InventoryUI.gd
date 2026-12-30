extends Control

## The inventory in two halves: the pack (one list, narrowed by kind or by slot, and the marked item's card beside what
## it would replace) and the man (his slots around him, his stats). Looking and acting are separate: only a named key
## or its button equips, uses or drops the marked item. Choosing a slot narrows the list to what fits it.
## Keys are polled, as in DialogueUI: replays and automated playtests reach only Input polling.

const PackList := preload("res://scripts/inventory/PackList.gd")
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
const FILTERS := {
	PackList.ALL: "All",
	Item.Type.WEAPON: "Weapons",
	Item.Type.ARMOR: "Armour",
	Item.Type.CONSUMABLE: "Supplies",
	Item.Type.KEY: "Keys",
}
## Which side of him a slot stands on, and how high: [left column?, order from the head down]. Others fill up below
const BODY_PLACES := {
	"helmet": [true, 0],
	"chest": [true, 1],
	"gloves": [true, 2],
	"weapon": [true, 3],
	"legs": [true, 4],
	"cloak": [false, 0],
	"off_hand": [false, 1],
	"belt": [false, 2],
	"boots": [false, 4],
}
const SLOT_SIZE := {true: Vector2(148, 48), false: Vector2(112, 48)}  # by layout: card beneath, card beside

## Rough: which of the two layouts the user is choosing between. true: the card lies beneath the list and the halves
## are equal. false: the card stands beside a full-height list, and the man gets the narrower half
@export var card_beneath := true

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
var _filter: int = PackList.ALL
var _slot_filter := ""  # a slot's name while the list shows what fits it; it overrides _filter
var _on_man := false  # the marked thing is a slot on the right, not an item on the left
var _slot := ""
var _new_items := {}  # picked up since the menu last closed

@onready var _pack: PanelContainer = %Pack
@onready var _man: PanelContainer = %Man
@onready var _count: Label = %Count
@onready var _filter_row: HBoxContainer = %Filters
@onready var _body: BoxContainer = %Body
@onready var _scroll: ScrollContainer = %Scroll
@onready var _list: VBoxContainer = %Rows
@onready var _card: PanelContainer = %Card
@onready var _card_parts: BoxContainer = %CardParts
@onready var _name: Label = %ItemName
@onready var _kind: Label = %ItemKind
@onready var _description: RichTextLabel = %Description
@onready var _changes: HFlowContainer = %Changes
@onready var _worn: Control = %WornCard
@onready var _worn_name: Label = %WornName
@onready var _worn_text: RichTextLabel = %WornText
@onready var _note: Label = %Note
@onready var _main_action: Button = %MainAction
@onready var _drop_action: Button = %DropAction
@onready var _slots_left: VBoxContainer = %SlotsLeft
@onready var _slots_right: VBoxContainer = %SlotsRight
@onready var _stat_row: HBoxContainer = %Stats
@onready var _hero: TextureRect = %Hero
@onready var _man_hint: Control = %ManHint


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
	if _inventory:
		_inventory.item_added.connect(func(item: Item) -> void: _new_items[item] = true)


## The marked item, or null with nothing to mark
func get_current_item() -> Item:
	return _shown[_current] if _current >= 0 and _current < _shown.size() else null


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
	_filter = PackList.ALL
	_slot_filter = ""
	_on_man = false
	_current = 0
	_apply_layout()
	for hint: Array in [[%UpKey, "move_forward"], [%DownKey, "move_backward"]]:
		hint[0].text = KeyNames.for_action(hint[1])
	_refresh()
	# After a frame, since the picture takes the size its column was laid out at
	await get_tree().process_frame
	if visible:
		_hero.call("show_model", _player)


func _close() -> void:
	visible = false
	_new_items.clear()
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
		if _on_man:
			_choose_slot(_slot)
		else:
			_act()
	elif Input.is_action_just_pressed("drop_item") and not _on_man:
		_drop()
	elif Input.is_action_just_pressed("move_left") or Input.is_action_just_pressed("ui_left"):
		_step_sideways(-1)
	elif Input.is_action_just_pressed("move_right") or Input.is_action_just_pressed("ui_right"):
		_step_sideways(1)
	elif Input.is_action_just_pressed("camera_left"):  # Q; the arrows are ui_left and ui_right, above
		_step_filter(-1)
	elif Input.is_action_just_pressed("camera_right"):
		_step_filter(1)
	_poll_steps()


# A press moves the mark one row and wraps round; a held key goes on moving it, and stops at the ends
func _poll_steps() -> void:
	for step: Array in [[-1, "move_forward", "ui_up"], [1, "move_backward", "ui_down"]]:
		if Input.is_action_just_pressed(step[1]) or Input.is_action_just_pressed(step[2]):
			_held_frames = 0
			if _on_man:
				_step_slot(int(step[0]))
				return
			if not _shown.is_empty():
				_mark(posmod(_current + int(step[0]), _shown.size()))
			return
		if Input.is_action_pressed(step[1]) or Input.is_action_pressed(step[2]):
			if _on_man:
				return
			_held_frames += 1
			var next := _current + int(step[0])
			var due := _held_frames >= REPEAT_DELAY and (_held_frames - REPEAT_DELAY) % REPEAT_EVERY == 0
			if due and next >= 0 and next < _shown.size():
				_mark(next)
			return


# ── Halves, filters and slots ─────────────────────────────────────────────────


func _apply_layout() -> void:
	_body.vertical = card_beneath
	_card_parts.vertical = not card_beneath
	_pack.size_flags_stretch_ratio = 1.0 if card_beneath else 1.4
	_card.custom_minimum_size = Vector2(0, 196) if card_beneath else Vector2(248, 0)
	_card.size_flags_vertical = Control.SIZE_SHRINK_END if card_beneath else Control.SIZE_FILL


# From the pack to the man's near column, on to his far one, and back
func _step_sideways(step: int) -> void:
	var columns := [_slots_left, _slots_right]
	var at := -1 if not _on_man else (0 if _slots_left.is_ancestor_of(_slot_rows[_slot]) else 1)
	var to := clampi(at + step, -1, 1)
	if to == at:
		return
	if to == -1:
		_on_man = false
		_mark(_current)
		return
	var row_index := 0 if at == -1 else (_slot_rows[_slot] as Button).get_index()
	var column: Container = columns[to]
	if column.get_child_count() == 0:
		return
	_mark_slot(column.get_child(mini(row_index, column.get_child_count() - 1)).get_meta(&"slot"))


func _step_slot(step: int) -> void:
	var row: Button = _slot_rows[_slot]
	var column := row.get_parent()
	_mark_slot(column.get_child(posmod(row.get_index() + step, column.get_child_count())).get_meta(&"slot"))


func _mark_slot(slot: String) -> void:
	_on_man = true
	_slot = slot
	_mark(_current)


## Narrows the list to what fits `slot`, and goes there
func _choose_slot(slot: String) -> void:
	_slot_filter = slot
	_slot = slot
	_on_man = false
	_current = 0
	_refresh_list(null)


func _step_filter(step: int) -> void:
	var kinds := FILTERS.keys()
	var at := kinds.find(_filter)
	_set_filter(kinds[posmod(at + step, kinds.size())] if _slot_filter.is_empty() else PackList.ALL)


func _set_filter(kind: int) -> void:
	_filter = kind
	_slot_filter = ""
	_on_man = false
	_current = 0
	_refresh_list(null)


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
	_build_slots()
	_build_stats()
	_refresh_list(get_current_item())


func _refresh_list(keep: Item) -> void:
	_clear(_list)
	_rows.clear()
	_shown = (
		PackList.of_kind(_filter, _inventory)
		if _slot_filter.is_empty()
		else PackList.for_slot(_slot_filter, _inventory)
	)
	var kind := -1
	for item in _shown:
		if _filter == PackList.ALL and _slot_filter.is_empty() and item.type != kind:
			kind = item.type
			_list.add_child(_label(KINDS[kind][0], &"Section"))
		_add_item_row(item)
	if _shown.is_empty():
		var nothing := "You carry nothing." if _inventory.items.is_empty() else "You carry none."
		if not _slot_filter.is_empty():
			nothing = "You carry nothing that fits here."
		_list.add_child(_label(nothing, &"Hint"))
	_count.text = "%d of %d carried" % [_inventory.items.size(), _inventory.capacity]
	_build_filters()
	var index := _shown.find(keep) if keep else 0
	_mark(index if index >= 0 else _current)


func _build_filters() -> void:
	_clear(_filter_row)
	_filter_row.add_child(_label("Q", &"KeyCap"))
	for kind: int in FILTERS:
		_filter_row.add_child(_chip(FILTERS[kind], _slot_filter.is_empty() and kind == _filter, _set_filter.bind(kind)))
	if not _slot_filter.is_empty():
		_filter_row.add_child(_chip("Fits: " + _slot_filter.capitalize(), true, _choose_slot.bind(_slot_filter)))
	_filter_row.add_child(_label("E", &"KeyCap"))
	for part: Control in _filter_row.get_children():
		part.size_flags_vertical = Control.SIZE_SHRINK_CENTER


func _chip(text: String, marked: bool, chosen: Callable) -> Button:
	var chip := Button.new()
	chip.focus_mode = Control.FOCUS_NONE
	chip.theme_type_variation = &"RowCurrent" if marked else &"Row"
	chip.pressed.connect(chosen)
	var label := _label(text, &"FactCurrent" if marked else &"Hint")
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.add_theme_font_size_override(&"font_size", 18)
	label.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	chip.add_child(label)
	chip.custom_minimum_size = label.get_combined_minimum_size() + Vector2(8, 6)
	return chip


func _add_item_row(item: Item) -> void:
	var row := _row()
	var index := _rows.size()
	row.pressed.connect(
		func() -> void:
			_on_man = false
			_mark(index)
	)
	var parts := row.get_child(0)
	var dot := _label("•" if _new_items.has(item) else "", &"Better")
	dot.custom_minimum_size.x = 12
	parts.add_child(dot)
	parts.add_child(_name_label(item.name))
	for change in PackList.compare(item, _inventory):
		var text := "+%d" % change if change > 0 else "−%d" % -change
		parts.add_child(_label(text, &"Better" if change > 0 else &"Worse"))
	parts.add_child(_label(_tag_for(item), &"Hint"))
	_list.add_child(row)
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
		_set_marked(_rows[i], i == _current and not _on_man)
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
	_card.visible = item != null
	_man_hint.visible = _on_man
	_clear(_changes)
	for slot: String in _slot_rows:
		_set_marked(_slot_rows[slot], _on_man and slot == _slot)
	if item == null:
		return
	var after := Actions.preview(item, _inventory, _stats)
	var action := Actions.main_action(item, _inventory, _stats)
	var replaces: Item = after.replaces
	_name.text = item.name
	_kind.text = KINDS[item.type][1]
	_description.text = item.description
	_add_health_change(after.stats)
	for stat: StringName in STATS:
		_add_change(STATS[stat], _stats.get(stat), after.stats.get(stat))
	_worn.visible = replaces != null
	if replaces:
		_worn_name.text = replaces.name
		_worn_text.text = replaces.description
	_note.text = _note_for(item, action, null)
	_note.visible = not _note.text.is_empty()
	_main_action.visible = action != Actions.Kind.NONE
	_main_action.set("caption", ACTION_NAMES[action])
	_drop_action.visible = Actions.can_drop(item)
	for button: Control in [_main_action, _drop_action]:
		button.modulate.a = 0.45 if _on_man else 1.0
	if not _on_man and _slot_rows.has(after.slot):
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
		return "You can't use or drop this."
	return ""


# ── Slots and stats ───────────────────────────────────────────────────────────


func _build_slots() -> void:
	_clear(_slots_left)
	_clear(_slots_right)
	_slot_rows.clear()
	var slots: Array = _inventory.equipment.keys()
	slots.sort_custom(func(a: String, b: String) -> bool: return _place(a)[1] < _place(b)[1])
	for slot: String in slots:
		var worn: Item = _inventory.equipment[slot]
		var row := _slot_cell(slot, worn)
		(_slots_left if _place(slot)[0] else _slots_right).add_child(row)
		_slot_rows[slot] = row


func _place(slot: String) -> Array:
	return BODY_PLACES.get(slot, [false, 9])


func _slot_cell(slot: String, worn: Item) -> Button:
	var cell := _row()
	cell.custom_minimum_size = SLOT_SIZE[card_beneath]
	cell.set_meta(&"slot", slot)
	cell.pressed.connect(_choose_slot.bind(slot))
	var parts := VBoxContainer.new()
	parts.add_theme_constant_override("separation", -6)
	parts.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parts.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var slot_name := _label(slot.capitalize(), &"Hint")
	slot_name.add_theme_font_size_override(&"font_size", 15)
	parts.add_child(slot_name)
	var worn_name := _name_label(worn.name if worn else "–")
	worn_name.add_theme_font_size_override(&"font_size", 18)
	parts.add_child(worn_name)
	cell.get_child(0).add_child(parts)
	return cell


func _build_stats() -> void:
	_clear(_stat_row)
	(%Level as Label).text = "Level %d" % _stats.level
	for stat: Array in [
		["Health", "%d/%d" % [_stats.current_hp, _stats.max_hp]],
		["Attack", "%d" % _stats.attack],
		["Defence", "%d" % _stats.defense],
	]:
		var pair := HBoxContainer.new()
		pair.add_theme_constant_override("separation", 6)
		pair.size_flags_horizontal = Control.SIZE_EXPAND
		pair.add_child(_label(stat[0], &"Hint"))
		pair.add_child(_label(stat[1], &"Fact"))
		_stat_row.add_child(pair)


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
	var plain := &"SlotCell" if row.has_meta(&"slot") else &"Row"
	row.theme_type_variation = &"RowCurrent" if marked else plain
	for part: Label in row.find_children("*", "Label", true, false):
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
