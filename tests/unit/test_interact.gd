extends GdUnitTestSuite

# What the interact key acts on (design bible §2, "Modes"; §6, "The hub"): the real Player scene in a small
# arena with stand-in things to use, and the shipped NPC and pickup scenes.

const PLAYER_SCENE := "res://scenes/player/Player.tscn"
const FakeInteractable := preload("res://tests/doubles/fake_interactable.gd")
const BODY_Y := 0.9

var player: CharacterBody3D


func before_test() -> void:
	_box(Vector3(80, 1, 80), Vector3(0, -0.5, 0))
	player = (load(PLAYER_SCENE) as PackedScene).instantiate()
	player.position = Vector3(0, BODY_Y, 0)
	add_child(auto_free(player))
	player.apply_view_state({"facing": 0.0, "camera_yaw": 0.0, "camera_pitch": -0.2})  # looking at -Z


func after_test() -> void:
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


func _thing(pos: Vector3) -> Node3D:
	var thing: Node3D = FakeInteractable.new()
	thing.position = pos
	add_child(auto_free(thing))
	return thing


func _frames(count: int) -> void:
	for _i in count:
		await get_tree().physics_frame


func test_interact_uses_the_thing_straight_ahead() -> void:
	var ahead := _thing(Vector3(0, BODY_Y, -1.5))
	await _frames(2)
	player.interact()
	assert_int(ahead.uses).is_equal(1)


func test_interact_leaves_a_thing_out_of_reach() -> void:
	var far := _thing(Vector3(0, BODY_Y, -4.0))
	await _frames(2)
	player.interact()
	assert_int(far.uses).is_equal(0)


func test_interact_leaves_a_thing_behind_a_wall() -> void:
	var hidden := _thing(Vector3(0, BODY_Y, -2.0))
	_box(Vector3(4, 4, 0.3), Vector3(0, 2, -1.0))
	await _frames(2)
	player.interact()
	assert_int(hidden.uses).is_equal(0)
