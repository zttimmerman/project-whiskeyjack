extends GdUnitTestSuite

# An item dropped from the inventory (scenes/items/DroppedItem.gd): it lies on the floor in front of him, blocks
# nobody, and interact takes it back.

const PLAYER_SCENE := "res://scenes/player/Player.tscn"
const DROPPED := "res://scenes/items/DroppedItem.gd"
const SWORD := "res://data/items/sword_iron.tres"
const POTION := "res://data/items/potion_health.tres"
const BODY_Y := 0.9

var player: CharacterBody3D


func before_test() -> void:
	_box(Vector3(80, 1, 80), Vector3(0, -0.5, 0))
	player = (load(PLAYER_SCENE) as PackedScene).instantiate()
	player.position = Vector3(0, BODY_Y, 0)
	player.inventory = Inventory.new()
	add_child(auto_free(player))
	player.apply_view_state({"facing": 0.0, "camera_yaw": 0.0, "camera_pitch": -0.2})  # looking at -Z
	await _frames(3)


func after_test() -> void:
	for dropped in get_tree().get_nodes_in_group("dropped_item"):
		dropped.free()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func _box(size: Vector3, pos: Vector3) -> void:
	var body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	shape.shape = box
	body.add_child(shape)
	body.position = pos
	add_child(auto_free(body))


func _frames(count: int) -> void:
	for _i in count:
		await get_tree().physics_frame


func _drop(path: String) -> Node3D:
	return load(DROPPED).drop(load(path), player)


func test_it_lies_on_the_floor_in_front_and_can_be_taken_back() -> void:
	var dropped := _drop(SWORD)
	await _frames(3)
	assert_float(dropped.global_position.y).is_equal_approx(0.0, 0.02)
	assert_float(dropped.global_position.z).is_less(-0.4)
	assert_object(player.get_interact_target()).is_same(dropped)
	player.interact()
	assert_bool(player.inventory.has_item("sword_iron")).is_true()


# Each item lies there as itself, on the floor, and small enough round its spot to be seen as one thing
func test_it_shows_its_own_model() -> void:
	var seen := {}
	for file in DirAccess.get_files_at("res://data/items"):
		var dropped := _drop("res://data/items/" + file.trim_suffix(".remap"))
		var looks := dropped.find_children("*", "MeshInstance3D", true, false)
		assert_int(looks.size()).override_failure_message(file).is_equal(1)
		var mesh := looks[0] as MeshInstance3D
		var others: String = seen.get(mesh.mesh, "")
		assert_str(others).override_failure_message("%s looks like %s" % [file, others]).is_empty()
		seen[mesh.mesh] = file
		var box := mesh.global_transform * mesh.get_aabb()
		assert_float(box.position.y).override_failure_message(file).is_between(-0.02, 0.05)
		assert_float(box.size.y).override_failure_message("%s stands up" % file).is_less(0.6)
		var off := (box.get_center() - dropped.global_position) * Vector3(1, 0, 1)
		assert_float(off.length()).override_failure_message(file).is_less(0.1)
		dropped.free()


# A made-up item has no model: it's a small case, never nothing
func test_an_item_without_a_model_is_a_case() -> void:
	var dropped: Node3D = load(DROPPED).drop(Item.new(), player)
	assert_int(dropped.find_children("*", "MeshInstance3D", true, false).size()).is_equal(1)


func test_it_blocks_nobody() -> void:
	var dropped := _drop(SWORD) as CollisionObject3D
	assert_int(dropped.collision_layer & (1 | 4 | 8 | 16)).is_equal(0)


func test_it_never_lands_behind_a_wall() -> void:
	_box(Vector3(10, 4, 0.2), Vector3(0, 2, -0.6))
	await _frames(2)
	for _i in 6:
		assert_float(_drop(POTION).global_position.z).is_greater(-0.5)


func test_several_do_not_lie_on_one_spot() -> void:
	var spots: Array[Vector3] = []
	for _i in 4:
		var spot := _drop(POTION).global_position
		for other in spots:
			assert_float(spot.distance_to(other)).is_greater(0.3)
		spots.append(spot)
