extends GdUnitTestSuite

# The enemy health bar (design bible §3 and §7): over the locked and the recently hurt enemies only, clear of the head,
# and never through a wall. scenes/ui/EnemyHealthBars.tscn, instanced in the HUD.

const PLAYER := "res://scenes/player/Player.tscn"
const LEVY := "res://scenes/enemies/BaseEnemy.tscn"
const BARS := "res://scenes/ui/EnemyHealthBars.tscn"
const UiTheme := preload("res://scripts/ui/UiTheme.gd")
const BODY_Y := 0.9

var _player: CharacterBody3D
var _bars: Control


func before_test() -> void:
	get_tree().root.size = Vector2i(1280, 720)
	_box(Vector3(80, 1, 80), Vector3(0, -0.5, 0))
	_player = (load(PLAYER) as PackedScene).instantiate()
	_player.position = Vector3(0, BODY_Y, 0)
	add_child(auto_free(_player))
	_player.apply_view_state({"facing": 0.0, "camera_yaw": 0.0, "camera_pitch": -0.2})
	_bars = auto_free((load(BARS) as PackedScene).instantiate())
	_bars.theme = UiTheme.current()
	add_child(_bars)
	await _frames(2)


func _box(size: Vector3, at: Vector3) -> StaticBody3D:
	var body: StaticBody3D = auto_free(StaticBody3D.new())
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	shape.shape = box
	body.add_child(shape)
	body.position = at
	add_child(body)
	return body


func _levy(at: Vector3) -> CharacterBody3D:
	var levy: CharacterBody3D = auto_free((load(LEVY) as PackedScene).instantiate())
	levy.position = at
	add_child(levy)
	levy.set_physics_process(false)
	return levy


func _frames(count: int) -> void:
	for _i in count:
		await get_tree().physics_frame
	await get_tree().process_frame
	await get_tree().process_frame


func _shown() -> Array[ProgressBar]:
	var out: Array[ProgressBar] = []
	for bar: ProgressBar in _bars.find_children("*", "ProgressBar", true, false):
		if bar.is_visible_in_tree() and not bar.is_queued_for_deletion():
			out.append(bar)
	return out


func test_no_bar_on_an_enemy_left_alone() -> void:
	_levy(Vector3(0.5, BODY_Y, -5))
	await _frames(5)
	assert_array(_shown()).is_empty()


func test_a_hurt_enemy_shows_what_it_has_left_for_a_while() -> void:
	var levy := _levy(Vector3(0.5, BODY_Y, -5))
	_levy(Vector3(-1.5, BODY_Y, -5))
	await _frames(2)
	levy.stats.take_damage(12)
	await _frames(2)
	assert_int(_shown().size()).is_equal(1)
	assert_float(_shown()[0].ratio).is_equal_approx(float(levy.stats.current_hp) / levy.stats.max_hp, 0.001)
	_bars.call("_process", _bars.SHOWN_S + 0.1)
	assert_array(_shown()).is_empty()


func test_the_locked_enemy_shows_even_unhurt() -> void:
	_levy(Vector3(0.5, BODY_Y, -5))
	await _frames(2)
	_player.call("_toggle_lock_on")
	await _frames(10)
	assert_int(_shown().size()).is_equal(1)
	assert_float(_shown()[0].ratio).is_equal(1.0)
	_player.call("_toggle_lock_on")
	await _frames(2)
	assert_array(_shown()).is_empty()


func test_it_sits_clear_over_the_head() -> void:
	for distance: float in [1.3, 5.0, 10.0]:
		var levy := _levy(Vector3(0.6, BODY_Y, -distance))
		await _frames(2)
		levy.stats.take_damage(5)
		await _frames(2)
		var bar := _shown()[0]
		var camera := get_viewport().get_camera_3d()
		var head := camera.unproject_position(_top_of(levy))
		assert_float(bar.get_global_rect().end.y).is_less(head.y)
		assert_float(bar.get_global_rect().position.y).is_greater_equal(0.0)
		assert_float(absf(bar.get_global_rect().get_center().x - head.x)).is_less(6.0)
		levy.free()
		await _frames(1)


func _top_of(levy: Node3D) -> Vector3:
	var top := -INF
	for mesh: MeshInstance3D in levy.get_node("SkeletonModel").find_children("*", "MeshInstance3D", true, false):
		if mesh.skin:
			var box := mesh.global_transform * mesh.get_aabb()
			top = maxf(top, box.end.y)
	return Vector3(levy.global_position.x, top, levy.global_position.z)


# In a group a far enemy's bar mustn't spread over its neighbours'
func test_a_far_bar_is_shorter_and_still_readable() -> void:
	var widths: Array[float] = []
	for distance: float in [2.0, 6.0, 14.0]:
		var levy := _levy(Vector3(0.6, BODY_Y, -distance))
		await _frames(2)
		levy.stats.take_damage(5)
		await _frames(2)
		widths.append(_shown()[0].size.x)
		levy.free()
		await _frames(1)
	assert_float(widths[1]).is_less(widths[0])
	assert_float(widths[2]).is_less(widths[1]).is_greater_equal(40.0)
	assert_float(widths[0]).is_less_equal(90.0)


func test_no_bar_through_a_wall() -> void:
	var levy := _levy(Vector3(0.5, BODY_Y, -6))
	await _frames(2)
	levy.stats.take_damage(5)
	await _frames(2)
	assert_int(_shown().size()).is_equal(1)
	var wall := _box(Vector3(10, 6, 0.3), Vector3(0, 3, -3))
	await _frames(3)
	assert_array(_shown()).is_empty()
	wall.free()
	await _frames(3)
	assert_int(_shown().size()).is_equal(1)


func test_no_bar_behind_the_camera() -> void:
	var levy := _levy(Vector3(0, BODY_Y, 9))
	await _frames(2)
	levy.stats.take_damage(5)
	await _frames(2)
	assert_array(_shown()).is_empty()


# The blow that kills empties the bar where he can see it, then it goes; the body lies on
func test_a_dead_enemys_bar_empties_and_goes() -> void:
	var levy := _levy(Vector3(0.5, BODY_Y, -5))
	await _frames(2)
	levy.stats.take_damage(9999)
	await _frames(2)
	assert_int(_shown().size()).is_equal(1)
	assert_float(_shown()[0].ratio).is_equal(0.0)
	_bars.call("_process", _bars.DEAD_S + 0.1)
	assert_array(_shown()).is_empty()
	levy.free()
	await _frames(2)
	assert_array(_shown()).is_empty()


func test_thin_plain_and_coloured_by_the_theme() -> void:
	var levy := _levy(Vector3(0.5, BODY_Y, -5))
	await _frames(2)
	levy.stats.take_damage(5)
	await _frames(2)
	var bar := _shown()[0]
	assert_str(bar.theme_type_variation).is_equal("EnemyHealth")
	assert_bool(bar.show_percentage).is_false()
	assert_float(bar.size.y).is_between(5.0, 9.0)
	assert_bool(UiTheme.current().has_stylebox("fill", "EnemyHealth")).is_true()
