extends Control

## Dragging in the inventory. While something is dragged this covers the whole menu, so one place decides what a drop
## means instead of every row and slot. It knows no rules: `judge` (item, from_slot, at) answers [may it, why not], the
## second "" where there's nothing to explain, and `dropped` says it was let go where it may.

signal began(item: Item, from_slot: String)
signal dropped(item: Item, from_slot: String)
signal ended

const ItemPictures := preload("res://scripts/ui/ItemPictures.gd")
const PICTURE_SIZE := 64.0
const REFUSAL_SECONDS := 2.5  # it stays to be read once he's let go
const REFUSAL_BELOW := 40.0  # pixels under the pointer, clear of the picture
const EDGE := Vector2(8, 8)

var judge: Callable

var _pointer := Vector2.ZERO
var _reading_left := 0.0

@onready var _refusal: PanelContainer = %Refusal
@onready var _refusal_text: Label = %RefusalText


func _ready() -> void:
	visible = false
	_refusal.visible = false


func _process(delta: float) -> void:
	if _refusal.visible and not visible:
		_reading_left -= delta
		if _reading_left <= 0.0:
			_refusal.visible = false


# The viewport hands a drop the display's own pointer, which a test's mouse events don't move
func _input(event: InputEvent) -> void:
	if event is InputEventMouse:
		_pointer = (event as InputEventMouse).position


## Lets `source` be picked up as `item`; `from_slot` is "" for a row of the list
func make_draggable(source: Control, item: Item, from_slot: String) -> void:
	source.set_drag_forwarding(_pick_up.bind(item, from_slot), Callable(), Callable())


## Lets go of whatever is dragged, with nothing changed, and stops explaining
func reset() -> void:
	if get_viewport().gui_is_dragging():
		get_viewport().gui_cancel_drag()
	_refusal.visible = false


func _pick_up(_at: Vector2, item: Item, from_slot: String) -> Variant:
	var picture := TextureRect.new()
	picture.texture = ItemPictures.of_item(item)
	picture.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	picture.size = Vector2.ONE * PICTURE_SIZE
	picture.position = -picture.size / 2.0
	var preview := Control.new()  # the viewport moves it by its corner; the picture is centred on the pointer
	preview.add_child(picture)
	set_drag_preview(preview)
	visible = true
	began.emit(item, from_slot)
	return {"item": item, "from_slot": from_slot}


func _notification(what: int) -> void:
	if what == NOTIFICATION_DRAG_END and visible:
		visible = false
		_reading_left = REFUSAL_SECONDS
		ended.emit()


func _can_drop_data(_at: Vector2, data: Variant) -> bool:
	var verdict: Array = judge.call(data.item, data.from_slot, _pointer)
	_refusal.visible = not str(verdict[1]).is_empty()
	if _refusal.visible:
		_refusal_text.text = verdict[1]
		_refusal.reset_size()
		var under := _pointer + Vector2(-_refusal.size.x / 2.0, REFUSAL_BELOW)
		_refusal.position = under.clamp(EDGE, size - _refusal.size - EDGE)
	return verdict[0]


func _drop_data(_at: Vector2, data: Variant) -> void:
	dropped.emit(data.item, data.from_slot)
