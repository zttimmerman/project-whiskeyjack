extends Control

## The inventory in two halves: the pack (one list, narrowed by kind or by slot, and a plate about the marked thing) and
## the man (his slots round him as pictures, one line naming a slot's item, his stats). Looking and acting are separate:
## only a named key or its button equips, uses or drops the marked item. Choosing a slot narrows the list to what fits
## it, and the line above the list says so.
## The slots are whatever Inventory.equipment holds. A new one needs a symbol (scripts/tools/ui_symbols.py) and, to
## stand where it belongs, a line in BODY_PLACES and SLOT_KINDS.
## An item's name keeps to 30 characters and its description to 120, so the plate holds the fullest one.
## By mouse: a click looks, a double-click does the item's main action or empties a slot, and dragging puts on and takes
## off (InventoryDrag.gd). Nothing is dropped into the world by dragging: the two halves fill the screen, so the only
## place outside them is a rim of a few pixels, where it would happen by accident.
## Keys are polled, as in DialogueUI: replays and automated playtests reach only Input polling.

const PackList := preload("res://scripts/inventory/PackList.gd")
const Actions := preload("res://scripts/inventory/InventoryActions.gd")
const DroppedItem := preload("res://scenes/items/DroppedItem.gd")
const KeyNames := preload("res://scripts/ui/KeyNames.gd")
const ItemPictures := preload("res://scripts/ui/ItemPictures.gd")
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
const STATS := {&"defense": "Defence"}  # and health, which has two numbers, and attack, which his empty hand changes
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
## Which side of him a slot stands on, and how high: [left column?, order from the head down]. Others fill up below, on
## the side with fewer
const BODY_PLACES := {
	"helmet": [true, 0],
	"chest": [true, 1],
	"gloves": [true, 2],
	"legs": [true, 3],
	"boots": [true, 4],
	"necklace": [false, 0],
	"cloak": [false, 1],
	"weapon": [false, 2],
	"off_hand": [false, 3],
	"belt": [false, 4],
}
## What the list shows once a slot is chosen; other slots go by their name
const SLOT_KINDS := {
	"weapon": "weapons",
	"helmet": "helmets",
	"chest": "chest armour",
	"legs": "leg armour",
	"boots": "boots",
	"belt": "belts",
	"cloak": "cloaks",
	"necklace": "necklaces",
	"off_hand": "off-hand gear",
}
## Rows a page key moves: under half of what's in view, so the eye keeps its place, and with 7 no row is more than 3
## steps from where a page lands
const PAGE := 7
const SLOT_SIZE := 60.0
const EMPTY_SLOT_ALPHA := 0.32  # of the symbol in it
const UNFIT_ALPHA := 0.35  # of a slot the dragged item doesn't go in
const SLOT_REACH := 5.0  # pixels round a slot where a drop still counts: under half the gap between two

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
var _pointed_slot := ""  # under the mouse
var _before_slot_click := []  # what the pack showed, for a second click that means the slot and not the pack
var _new_items := {}  # picked up since the menu last closed; not saved, so a loaded game starts with none

@onready var _pack: Control = %Pack
@onready var _carried: Control = %Carried
@onready var _drag: Control = %Drag
@onready var _pack_key: Label = %PackKey
@onready var _pack_title: Label = %PackTitle
@onready var _man_key: Label = %ManKey
@onready var _man_title: Label = %ManTitle
@onready var _count: Label = %Count
@onready var _filter_row: HBoxContainer = %Filters
@onready var _showing: Control = %Showing
@onready var _showing_text: Label = %ShowingText
@onready var _show_all: Button = %ShowAll
@onready var _scroll: ScrollContainer = %Scroll
@onready var _list: VBoxContainer = %Rows
@onready var _card: PanelContainer = %Card
@onready var _picture: TextureRect = %ItemPicture
@onready var _name: Label = %ItemName
@onready var _kind: Label = %ItemKind
@onready var _changes_box: Control = %ChangesBox
@onready var _changes: VBoxContainer = %Changes
@onready var _description: RichTextLabel = %Description
@onready var _worn: Control = %Worn
@onready var _worn_picture: TextureRect = %WornPicture
@onready var _worn_name: Label = %WornName
@onready var _note: Label = %Note
@onready var _main_action: Button = %MainAction
@onready var _drop_action: Button = %DropAction
@onready var _slots_left: VBoxContainer = %SlotsLeft
@onready var _slots_right: VBoxContainer = %SlotsRight
@onready var _slot_name: Label = %SlotName
@onready var _slot_item: Label = %SlotItem
@onready var _stat_row: HBoxContainer = %Stats
@onready var _hero: TextureRect = %Hero


func _ready() -> void:
	theme = UiTheme.current()
	visible = false
	_main_action.pressed.connect(_do_main_action)
	_drop_action.pressed.connect(_drop)
	(%CloseAction as Button).pressed.connect(_close)
	_show_all.pressed.connect(_set_filter.bind(PackList.ALL))
	(%PageHint as Label).text = "Skip %d" % PAGE
	_drag.set("judge", _judge_drop)
	_drag.connect(&"began", _on_drag_began)
	_drag.connect(&"dropped", _on_dropped)
	_drag.connect(&"ended", _on_drag_ended)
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


## The items listed, top to bottom
func get_shown() -> Array[Item]:
	return _shown


## Their rows
func get_rows() -> Array[Button]:
	return _rows


## The marked item's row, or null
func get_marked_row() -> Button:
	return _rows[_current] if get_current_item() else null


## The slot he's on, or "" while he's in the pack
func get_marked_slot() -> String:
	return _slot if _on_man else ""


## Whether an item was picked up since the menu was last closed
func is_new(item: Item) -> bool:
	return _new_items.has(item)


## A slot's square, or null for a slot the inventory doesn't have
func get_slot_row(slot: String) -> Button:
	return _slot_rows.get(slot)


## The text at the right of an item's row: how many, and whether it's worn
func get_row_tag(item: Item) -> String:
	return _tag_for(item)


## The lines saying what the marked item's action would change
func get_changes() -> Array[String]:
	var lines: Array[String] = []
	for line in _changes.get_children():
		lines.append("%s %s" % [(line.get_child(0) as Label).text, (line.get_child(1) as Label).text])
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
	_pointed_slot = ""
	_read_keys()
	_refresh()
	# After a frame, since the picture takes the size its column was laid out at
	await get_tree().process_frame
	if visible:
		_hero.call("show_model", _player)


# On each opening, in case they were rebound
func _read_keys() -> void:
	for hint: Array in [
		[%UpKey, "move_forward"],
		[%DownKey, "move_backward"],
		[%PageUpKey, "list_page_up"],
		[%PageDownKey, "list_page_down"],
		[_pack_key, "move_left"],
		[_man_key, "move_right"],
	]:
		hint[0].text = KeyNames.for_action(hint[1])
	for button: Button in [_main_action, _drop_action, _show_all, %CloseAction]:
		button.call("refresh_key")


func _close() -> void:
	_drag.call("reset")
	visible = false
	_new_items.clear()
	_hero.call("clear")
	get_tree().paused = false
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


# Closing keys come as events (PROCESS_MODE_ALWAYS, so they arrive while paused)
func _input(event: InputEvent) -> void:
	if visible and event.is_action_pressed("pause") and get_viewport().gui_is_dragging():
		_drag.call("reset")
		get_viewport().set_input_as_handled()
	elif visible and (event.is_action_pressed("open_inventory") or event.is_action_pressed("pause")):
		_close()
		get_viewport().set_input_as_handled()


func _physics_process(_delta: float) -> void:
	if not visible or get_viewport().gui_is_dragging():
		return
	if Input.is_action_just_pressed("interact") or Input.is_action_just_pressed("ui_accept"):
		_do_main_action()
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
	elif Input.is_action_just_pressed("list_page_up"):
		_page(-1)
	elif Input.is_action_just_pressed("list_page_down"):
		_page(1)
	_poll_steps()


# A page key stops at the end of the list, and from there goes round
func _page(way: int) -> void:
	if _on_man or _shown.is_empty():
		return
	var last := _shown.size() - 1
	if _current == (last if way > 0 else 0):
		_mark(0 if way > 0 else last)
	else:
		_mark(_current + way * PAGE)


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


# A slot's name shows while the mouse is over it; only a click chooses it
func _point_at_slot(slot: String) -> void:
	_pointed_slot = slot
	_show_slot_line()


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


func _do_main_action() -> void:
	if _on_man:
		_choose_slot(_slot)
	else:
		_act()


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


# ── By mouse ──────────────────────────────────────────────────────────────────


static func _is_double_click(event: InputEvent) -> bool:
	var click := event as InputEventMouseButton
	return click != null and click.button_index == MOUSE_BUTTON_LEFT and click.pressed and click.double_click


# The first click marked it already
func _on_row_input(event: InputEvent, item: Item) -> void:
	if _is_double_click(event) and get_current_item() == item and not _on_man:
		_act()


func _on_slot_clicked(slot: String) -> void:
	_before_slot_click = [_filter, _slot_filter, _on_man, _slot, get_current_item()]
	_choose_slot(slot)


# The first click narrowed the pack to this slot, which a second one didn't mean: the pack goes back as it was
func _on_slot_input(event: InputEvent, slot: String) -> void:
	var worn: Item = _inventory.equipment[slot]
	if not _is_double_click(event) or worn == null or _before_slot_click.is_empty():
		return
	_filter = _before_slot_click[0]
	_slot_filter = _before_slot_click[1]
	_on_man = _before_slot_click[2]
	_slot = _before_slot_click[3]
	_refresh_list(_before_slot_click[4])
	_before_slot_click = []
	_take_off(worn)


func _take_off(worn: Item) -> void:
	if Actions.act(worn, _inventory, _stats):
		_refresh()
		_hero.call("show_model", _player)


# Whether letting go of `item` at `at` does something, and if not, why, unless he only put it back: [bool, String]
func _judge_drop(item: Item, from_slot: String, at: Vector2) -> Array:
	var slot := _slot_at(at)
	if not from_slot.is_empty():
		var elsewhere := not slot.is_empty() and slot != from_slot
		return [_pack.get_global_rect().has_point(at), _goes_in(from_slot) if elsewhere else ""]
	if slot.is_empty() and not _hero.get_global_rect().has_point(at):
		return [false, ""]
	var fits := _inventory.slot_for(item)
	var action := Actions.main_action(item, _inventory, _stats)
	if fits.is_empty():
		var usable := action == Actions.Kind.USE
		return [false, "You can't wear this." + (" Double-click to use it." if usable else "")]
	if not slot.is_empty() and slot != fits:
		return [false, _goes_in(fits)]
	if action == Actions.Kind.UNEQUIP:
		return [false, "You're wearing it already."]
	return [action == Actions.Kind.EQUIP, "" if action == Actions.Kind.EQUIP else _note_for(item, action, null)]


func _goes_in(slot: String) -> String:
	return "This goes in the %s slot." % slot.capitalize().to_lower()


func _slot_at(at: Vector2) -> String:
	for slot: String in _slot_rows:
		if (_slot_rows[slot] as Button).get_global_rect().grow(SLOT_REACH).has_point(at):
			return slot
	return ""


func _on_drag_began(item: Item, from_slot: String) -> void:
	if from_slot.is_empty():
		_on_man = false
		_mark(_shown.find(item), false)
	else:
		_carried.theme_type_variation = &"WellLit"
	var can_wear := from_slot.is_empty() and Actions.main_action(item, _inventory, _stats) == Actions.Kind.EQUIP
	for slot: String in _slot_rows:
		var fits := can_wear and slot == _inventory.slot_for(item)
		var cell: Button = _slot_rows[slot]
		cell.theme_type_variation = &"SlotCurrent" if fits else &"SlotCell"
		cell.modulate.a = 1.0 if fits else UNFIT_ALPHA


func _on_drag_ended() -> void:
	_carried.theme_type_variation = &"Well"
	for slot: String in _slot_rows:
		(_slot_rows[slot] as Button).modulate.a = 1.0
	_mark_slots("" if _on_man else _slot_in_question())


func _on_dropped(item: Item, from_slot: String) -> void:
	if not from_slot.is_empty():
		_take_off(item)
	elif Actions.act(item, _inventory, _stats):
		_after_action(item)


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
	_showing.visible = not _slot_filter.is_empty()
	_showing_text.text = "Showing: %s" % SLOT_KINDS.get(_slot_filter, _slot_filter.capitalize().to_lower())
	_count.text = "%d of %d" % [_inventory.items.size(), _inventory.capacity]
	_build_filters()
	var index := _shown.find(keep) if keep else 0
	_mark(index if index >= 0 else _current)


func _build_filters() -> void:
	_clear(_filter_row)
	_filter_row.add_child(_filter_cap("camera_left", &"ui_left", -1))
	for kind: int in FILTERS:
		var chip := Button.new()
		chip.text = FILTERS[kind]
		chip.focus_mode = Control.FOCUS_NONE
		chip.theme_type_variation = &"ChipCurrent" if _slot_filter.is_empty() and kind == _filter else &"Chip"
		chip.pressed.connect(_set_filter.bind(kind))
		_filter_row.add_child(chip)
	_filter_row.add_child(_filter_cap("camera_right", &"ui_right", 1))
	for part: Control in _filter_row.get_children():
		part.size_flags_vertical = Control.SIZE_SHRINK_CENTER


func _filter_cap(action: StringName, not_on: StringName, step: int) -> Button:
	var cap := Button.new()
	cap.text = KeyNames.for_action(action, not_on)
	cap.focus_mode = Control.FOCUS_NONE
	cap.theme_type_variation = &"KeyCapButton"
	cap.pressed.connect(_step_filter.bind(step))
	return cap


func _add_item_row(item: Item) -> void:
	var row := _row()
	var index := _rows.size()
	row.pressed.connect(
		func() -> void:
			_on_man = false
			_mark(index, false)
	)
	row.gui_input.connect(_on_row_input.bind(item))
	_drag.call("make_draggable", row, item, "")
	var parts := row.get_child(0)
	var dot := _label("•" if _new_items.has(item) else "", &"Better")
	dot.custom_minimum_size.x = 12
	parts.add_child(dot)
	parts.add_child(_name_label(item.name))
	if _tag_for(item):
		parts.add_child(_label(_tag_for(item), &"Hint"))
	var change := PackList.compare(item, _inventory)
	if change != 0:
		var text := "+%d" % change if change > 0 else "−%d" % -change
		parts.add_child(_label(text, &"Better" if change > 0 else &"Worse"))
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


# With the mouse the list stays where it is: a second click on a row half out of view must find it again
func _mark(index: int, scroll := true) -> void:
	_current = clampi(index, 0, _shown.size() - 1) if not _shown.is_empty() else -1
	for i in _rows.size():
		_set_marked(_rows[i], i == _current and not _on_man)
	_show_detail()
	if scroll:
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
	_pack_key.visible = _on_man
	_man_key.visible = not _on_man
	_pack_title.theme_type_variation = &"HeadingQuiet" if _on_man else &"Heading"
	_man_title.theme_type_variation = &"Heading" if _on_man else &"HeadingQuiet"
	_clear(_changes)
	var item := get_current_item()
	# With nothing to tell, the plate goes but keeps its place, so the list doesn't jump
	_card.modulate.a = 0.0 if item == null and not _on_man and _slot_filter.is_empty() else 1.0
	_note.text = ""
	if _on_man:
		_show_slot(_slot)
	elif item:
		_show_item(item)
	else:
		_show_slot(_slot_filter)
		_main_action.visible = false
	_changes_box.visible = _changes.get_child_count() > 0
	_note.visible = not _note.text.is_empty()
	_mark_slots("" if _on_man else _slot_in_question())
	_show_slot_line()


func _show_item(item: Item) -> void:
	var after := Actions.preview(item, _inventory, _stats)
	var action := Actions.main_action(item, _inventory, _stats)
	var replaces: Item = after.replaces
	_picture.texture = ItemPictures.of_item(item)
	_picture.modulate.a = 1.0
	_name.text = item.name
	_kind.text = KINDS[item.type][1] + (", equipped" if action == Actions.Kind.UNEQUIP else "")
	_description.text = item.description
	if after.stats.max_hp != _stats.max_hp:
		_add_change("Max health", _stats.max_hp, after.stats.max_hp)
	else:
		_add_change("Health", _stats.current_hp, after.stats.current_hp)
	_add_change("Attack", _inventory.attack_with(_stats), after.attack)
	for stat: StringName in STATS:
		_add_change(STATS[stat], _stats.get(stat), after.stats.get(stat))
	_worn.visible = replaces != null
	if replaces:
		_worn_name.text = replaces.name
		_worn_picture.texture = ItemPictures.of_item(replaces)
	_note.text = _note_for(item, action, replaces)
	_main_action.visible = action != Actions.Kind.NONE
	_main_action.set("caption", ACTION_NAMES[action])
	_drop_action.visible = Actions.can_drop(item)


# The plate about a slot: what's worn there
func _show_slot(slot: String) -> void:
	var worn: Item = _inventory.equipment.get(slot)
	_picture.texture = ItemPictures.of_item(worn) if worn else ItemPictures.of_slot(slot)
	_picture.modulate.a = 1.0 if worn else EMPTY_SLOT_ALPHA
	_name.text = worn.name if worn else slot.capitalize()
	_kind.text = "%s slot" % slot.capitalize()
	_description.text = worn.description if worn else "Nothing worn."
	_worn.visible = false
	_main_action.visible = true
	_main_action.set("caption", "Show what fits")
	_drop_action.visible = false


func _add_change(stat_name: String, now: int, then: int) -> void:
	if now == then:
		return
	var line := HBoxContainer.new()
	var title := _label(stat_name, &"Hint")
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	line.add_child(title)
	line.add_child(_label("%d → %d" % [now, then], &"BetterBig" if then > now else &"WorseBig"))
	_changes.add_child(line)


func _note_for(item: Item, action: Actions.Kind, replaces: Item) -> String:
	if replaces and _changes.get_child_count() == 0:
		return "No better and no worse."
	if action == Actions.Kind.NONE:
		if item.type == Item.Type.CONSUMABLE:
			return "You're at full health." if item.stats_modifier.has("heal") else "It would do nothing now."
		if not _inventory.slot_needed_first(item).is_empty():
			return "Needs something on your %s first." % _inventory.slot_needed_first(item)
		return "You can't use or drop this."
	return ""


# ── Slots and stats ───────────────────────────────────────────────────────────


func _build_slots() -> void:
	_clear(_slots_left)
	_clear(_slots_right)
	_slot_rows.clear()
	var slots: Array = _inventory.equipment.keys()
	slots.sort_custom(func(a: String, b: String) -> bool: return _height_of(a) < _height_of(b))
	for slot: String in slots:
		var fewer_left := _slots_left.get_child_count() <= _slots_right.get_child_count()
		var on_left: bool = BODY_PLACES[slot][0] if BODY_PLACES.has(slot) else fewer_left
		var cell := _slot_cell(slot)
		(_slots_left if on_left else _slots_right).add_child(cell)
		_slot_rows[slot] = cell


func _height_of(slot: String) -> int:
	return BODY_PLACES[slot][1] if BODY_PLACES.has(slot) else BODY_PLACES.size()


func _slot_cell(slot: String) -> Button:
	var worn: Item = _inventory.equipment[slot]
	var cell := Button.new()
	cell.focus_mode = Control.FOCUS_NONE
	cell.custom_minimum_size = Vector2.ONE * SLOT_SIZE
	cell.set_meta(&"slot", slot)
	cell.pressed.connect(_on_slot_clicked.bind(slot))
	cell.gui_input.connect(_on_slot_input.bind(slot))
	if worn:
		_drag.call("make_draggable", cell, worn, slot)
	cell.mouse_entered.connect(_point_at_slot.bind(slot))
	cell.mouse_exited.connect(_point_at_slot.bind(""))
	var picture := TextureRect.new()
	picture.texture = ItemPictures.of_item(worn) if worn else ItemPictures.of_slot(slot)
	picture.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	picture.modulate.a = 1.0 if worn else EMPTY_SLOT_ALPHA
	picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	picture.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 6)
	cell.add_child(picture)
	return cell


# The slot he's on, else the one the marked item goes in, else the one the pack is narrowed to
func _slot_in_question() -> String:
	if _on_man:
		return _slot
	var item := get_current_item()
	return PackList.slot_for(item) if item else _slot_filter


# `target` is where the marked item goes
func _mark_slots(target: String) -> void:
	for slot: String in _slot_rows:
		var style := &"SlotTarget" if slot == target else &"SlotCell"
		(_slot_rows[slot] as Button).theme_type_variation = &"SlotCurrent" if _on_man and slot == _slot else style


# The one place a slot's item is named: the slot pointed at, else the one he's on, else the marked item's
func _show_slot_line() -> void:
	var slot := _pointed_slot if _pointed_slot else _slot_in_question()
	var worn: Item = _inventory.equipment.get(slot)
	_slot_name.text = slot.capitalize()
	_slot_item.text = "" if slot.is_empty() else (worn.name if worn else "Nothing worn")


func _build_stats() -> void:
	_clear(_stat_row)
	(%Level as Label).text = "Level %d" % _stats.level
	for stat: Array in [
		["Health", "%d/%d" % [_stats.current_hp, _stats.max_hp]],
		["Attack", "%d" % _inventory.attack_with(_stats)],
		["Defence", "%d" % _stats.defense],
	]:
		var pair := HBoxContainer.new()
		pair.add_theme_constant_override("separation", 6)
		pair.add_child(_label(stat[0], &"Hint"))
		pair.add_child(_label(stat[1], &"Fact"))
		_stat_row.add_child(pair)


# ── Pieces ────────────────────────────────────────────────────────────────────


# A clickable row whose parts go in its first child
func _row() -> Button:
	var row := Button.new()
	row.theme_type_variation = &"Row"
	row.focus_mode = Control.FOCUS_NONE  # the menu marks the current row itself
	row.custom_minimum_size.y = 28
	var parts := HBoxContainer.new()
	parts.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parts.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	parts.offset_left = 12
	parts.offset_right = -8
	row.add_child(parts)
	return row


func _set_marked(row: Button, marked: bool) -> void:
	row.theme_type_variation = &"RowCurrent" if marked else &"Row"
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
