extends Control

## A thin bar over the locked enemy, and over any enemy hurt in the last SHOWN_S (design bible §3 and §7). It stands
## clear of the head, and goes while a wall hides the head or the spot it stands on. Instanced in the HUD; its look is
## the theme's EnemyHealth.

const WorldRay := preload("res://scripts/combat/WorldRay.gd")

const SHOWN_S := 4.0
const DEAD_S := 0.6  # the emptied bar stays this long after the killing blow
const BAR_SIZE := Vector2(88, 7)
const HEAD_HEIGHT := 0.8  # above the body's origin (its capsule's centre)
const BAR_HEIGHT := 1.15
const EDGE := 10.0  # pixels kept from the top of the screen, when a close enemy's head is at it

var _player: Node = null
var _last_hp: Dictionary[int, int] = {}  # enemy instance ID -> its HP when last looked at
var _left: Dictionary[int, float] = {}  # -> seconds its bar still shows
var _bars: Dictionary[int, ProgressBar] = {}
var _query := WorldRay.make_query()


func _process(delta: float) -> void:
	if not is_instance_valid(_player):
		_player = get_tree().get_first_node_in_group("player")
	var locked: Node3D = null
	if is_instance_valid(_player) and _player.has_method("get_lock_on_target"):
		locked = _player.call("get_lock_on_target")
	var present: Dictionary[int, bool] = {}
	for enemy in get_tree().get_nodes_in_group("enemy"):
		var stats := enemy.get("stats") as CharacterStats
		if stats == null or not enemy is Node3D:
			continue
		var id := enemy.get_instance_id()
		present[id] = true
		_left[id] = maxf(_left.get(id, 0.0) - delta, 0.0)
		if stats.current_hp < _last_hp.get(id, stats.current_hp):
			_left[id] = DEAD_S if stats.current_hp <= 0 else SHOWN_S
		_last_hp[id] = stats.current_hp
		_show_bar(id, enemy, stats, enemy == locked or _left[id] > 0.0)
	for id: int in _last_hp.keys():
		if not present.has(id):
			_last_hp.erase(id)
			_left.erase(id)
			if _bars.has(id):
				_bars[id].queue_free()
				_bars.erase(id)


func _show_bar(id: int, enemy: Node3D, stats: CharacterStats, wanted: bool) -> void:
	var camera := get_viewport().get_camera_3d()
	var spot := enemy.global_position + Vector3.UP * BAR_HEIGHT
	var head := enemy.global_position + Vector3.UP * HEAD_HEIGHT
	var seen := wanted and camera != null and not camera.is_position_behind(spot) and _in_view(camera, [head, spot])
	if not seen:
		if _bars.has(id):
			_bars[id].hide()
		return
	if not _bars.has(id):
		_bars[id] = _make_bar()
	var bar := _bars[id]
	bar.max_value = stats.max_hp
	bar.value = stats.current_hp
	var at := camera.unproject_position(spot) - Vector2(BAR_SIZE.x * 0.5, BAR_SIZE.y)
	bar.position = Vector2(at.x, maxf(at.y, EDGE))
	bar.show()


func _in_view(camera: Camera3D, points: Array[Vector3]) -> bool:
	var space := camera.get_world_3d().direct_space_state
	return points.all(
		func(point: Vector3) -> bool: return WorldRay.is_clear(space, _query, camera.global_position, point)
	)


func _make_bar() -> ProgressBar:
	var bar := ProgressBar.new()
	bar.theme_type_variation = &"EnemyHealth"
	bar.show_percentage = false
	bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bar)
	bar.size = BAR_SIZE
	return bar
