extends GdUnitTestSuite

# What the interact key acts on (design bible §2, "Modes"; §6, "The hub"): the real Player scene in a small
# arena with stand-in things to use, and the shipped NPC and pickup scenes.

const PLAYER_SCENE := "res://scenes/player/Player.tscn"
const FakeInteractable := preload("res://tests/doubles/fake_interactable.gd")
const NPC_SCENE := "res://scenes/npcs/NPC.tscn"
const PICKUP_SCENE := "res://scenes/items/ItemPickup.tscn"
const PROMPT_SCENE := "res://scenes/ui/InteractPrompt.tscn"
const POTION := "res://data/items/potion_health.tres"
const KEY_NAMES := "res://scripts/ui/KeyNames.gd"
const BODY_Y := 0.9
const PERSON_RADIUS := 0.4  # reach is measured to the surface, so a person's centre is this much further

var player: CharacterBody3D


func before_test() -> void:
	_box(Vector3(80, 1, 80), Vector3(0, -0.5, 0))
	player = (load(PLAYER_SCENE) as PackedScene).instantiate()
	player.position = Vector3(0, BODY_Y, 0)
	add_child(auto_free(player))
	player.apply_view_state({"facing": 0.0, "camera_yaw": 0.0, "camera_pitch": -0.2})  # looking at -Z


func after_test() -> void:
	Input.action_release("attack_light")
	get_tree().paused = false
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


# At `degrees` to the right of straight ahead, `distance` from the player
func _bearing(degrees: float, distance: float) -> Vector3:
	return Vector3(0, BODY_Y, 0) + Vector3.FORWARD.rotated(Vector3.UP, -deg_to_rad(degrees)) * distance


func _prompt() -> Control:
	var prompt: Control = auto_free((load(PROMPT_SCENE) as PackedScene).instantiate())
	add_child(prompt)
	return prompt


func _frames(count: int) -> void:
	for _i in count:
		await get_tree().physics_frame


# He looks for something on a physics frame and the prompt on a drawn one, and several physics frames can fall in one
# drawn frame
func _prompt_settles() -> void:
	await _frames(3)
	for _i in 2:
		await get_tree().process_frame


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


# ── Which thing ───────────────────────────────────────────────────────────────


func test_interact_takes_the_nearest_of_two() -> void:
	var near := _thing(_bearing(-35, 1.4))
	var far := _thing(_bearing(10, 2.2))
	await _frames(2)
	assert_object(player.get_interact_target()).is_same(near)
	player.interact()
	assert_int(near.uses).is_equal(1)
	assert_int(far.uses).is_equal(0)


func test_interact_reaches_things_he_only_roughly_faces() -> void:
	var angle: float = player.interact_angle_deg
	var thing := _thing(_bearing(angle - 3.0, 1.6))
	await _frames(2)
	assert_object(player.get_interact_target()).is_same(thing)
	thing.position = _bearing(angle + 3.0, 1.6)
	await _frames(2)
	assert_object(player.get_interact_target()).is_null()


func test_the_camera_or_the_body_may_face_it() -> void:
	var thing := _thing(_bearing(0, 1.6))
	player.apply_view_state({"facing": PI, "camera_yaw": 0.0, "camera_pitch": 0.0})
	await _frames(2)
	assert_object(player.get_interact_target()).override_failure_message("camera only").is_same(thing)
	player.apply_view_state({"facing": 0.0, "camera_yaw": PI, "camera_pitch": 0.0})
	await _frames(2)
	assert_object(player.get_interact_target()).override_failure_message("body only").is_same(thing)
	player.apply_view_state({"facing": PI, "camera_yaw": PI, "camera_pitch": 0.0})
	await _frames(2)
	assert_object(player.get_interact_target()).override_failure_message("neither").is_null()


func test_reach_is_measured_to_the_surface() -> void:
	var reach: float = player.interact_reach + PERSON_RADIUS
	var thing := _thing(_bearing(0, reach - 0.1))
	await _frames(2)
	assert_object(player.get_interact_target()).is_same(thing)
	thing.position = _bearing(0, reach + 0.1)
	await _frames(2)
	assert_object(player.get_interact_target()).is_null()


func test_a_wall_between_rules_out_the_nearer_thing() -> void:
	var hidden := _thing(_bearing(-40, 1.5))
	var open := _thing(_bearing(30, 2.2))
	_box(Vector3(0.2, 4, 3), Vector3(-0.5, 2, -1.5))
	await _frames(2)
	assert_object(player.get_interact_target()).is_same(open)
	player.interact()
	assert_int(hidden.uses).is_equal(0)


func test_a_person_between_does_not_hide_a_thing() -> void:
	var front := _thing(_bearing(0, 1.0))
	front.usable = false
	var behind := _thing(_bearing(0, 2.0))
	await _frames(2)
	assert_object(player.get_interact_target()).is_same(behind)


func test_a_thing_that_would_do_nothing_is_no_target() -> void:
	var thing := _thing(_bearing(0, 1.5))
	thing.usable = false
	await _frames(2)
	assert_object(player.get_interact_target()).is_null()
	player.interact()
	assert_int(thing.uses).is_equal(0)


func test_a_pickup_on_a_crate_is_reached_over_its_edge() -> void:
	_box(Vector3(1, 1, 1), Vector3(0, 0.5, -1.2))
	var pickup: Node3D = (load(PICKUP_SCENE) as PackedScene).instantiate()
	pickup.item = load(POTION)
	pickup.position = Vector3(0, 1, -1.4)
	add_child(auto_free(pickup))
	await _frames(2)
	assert_object(player.get_interact_target()).is_same(pickup)
	assert_str(pickup.interact_prompt()).is_equal("Take Health Potion")


func test_a_full_inventory_offers_no_pickup() -> void:
	var pickup: Node3D = (load(PICKUP_SCENE) as PackedScene).instantiate()
	pickup.item = load(POTION)
	pickup.position = Vector3(0, 0.6, -1.4)
	add_child(auto_free(pickup))
	player.inventory = Inventory.new()
	while not player.inventory.is_full():
		player.inventory.add_item(pickup.item)
	await _frames(2)
	assert_object(player.get_interact_target()).is_null()


# ── The prompt ────────────────────────────────────────────────────────────────


func test_the_prompt_names_the_key_and_the_person() -> void:
	var npc: Node3D = (load(NPC_SCENE) as PackedScene).instantiate()
	npc.npc_name = "Idrenna"
	npc.position = _bearing(20, 1.6)
	add_child(auto_free(npc))
	var prompt := _prompt()
	await _prompt_settles()
	assert_bool(prompt.visible).is_true()
	assert_str((prompt.get_node("%Key") as Label).text).is_equal("F")
	assert_str((prompt.get_node("%Action") as Label).text).is_equal("Talk to Idrenna")


func test_an_npc_with_nothing_to_say_has_no_prompt() -> void:
	var npc: Node3D = (load(NPC_SCENE) as PackedScene).instantiate()
	npc.dialogue_id = ""
	npc.position = _bearing(0, 1.6)
	add_child(auto_free(npc))
	var prompt := _prompt()
	await _prompt_settles()
	assert_bool(prompt.visible).is_false()


func test_the_prompt_goes_when_the_key_would_do_nothing() -> void:
	var thing := _thing(_bearing(0, 1.6))
	var prompt := _prompt()
	await _prompt_settles()
	assert_bool(prompt.visible).is_true()
	get_tree().paused = true
	await _prompt_settles()
	assert_bool(prompt.visible).override_failure_message("a menu or a talk is open").is_false()
	get_tree().paused = false
	await _prompt_settles()
	assert_bool(prompt.visible).is_true()
	thing.position = _bearing(0, 6)
	await _prompt_settles()
	assert_bool(prompt.visible).override_failure_message("out of reach").is_false()
	thing.position = _bearing(0, 1.6)
	await _frames(3)
	player.die()
	await _prompt_settles()
	assert_bool(prompt.visible).override_failure_message("he's dead").is_false()


func test_key_names_come_from_the_input_map() -> void:
	var key_names: GDScript = load(KEY_NAMES)
	assert_str(key_names.for_action("interact")).is_equal("F")
	var bound := InputMap.action_get_events("interact")
	var other := InputEventKey.new()
	other.physical_keycode = KEY_G
	InputMap.action_erase_events("interact")
	InputMap.action_add_event("interact", other)
	var rebound: String = key_names.for_action("interact")
	InputMap.action_erase_events("interact")
	var unbound: String = key_names.for_action("interact")
	for event in bound:
		InputMap.action_add_event("interact", event)
	assert_str(rebound).is_equal("G")
	assert_str(unbound).is_equal("")


# ── After a talk ──────────────────────────────────────────────────────────────


# A click or Space can end a talk; the same press must not swing or roll when the game resumes
func test_the_press_that_ends_a_talk_does_nothing_else() -> void:
	await _frames(2)
	DialogueRunner._ended_frame = Engine.get_physics_frames()
	Input.action_press("attack_light")
	await _frames(2)
	assert_float(player._attack_timer).is_equal(0.0)
	Input.action_release("attack_light")
	await _frames(3)
	Input.action_press("attack_light")
	await _frames(2)
	assert_float(player._attack_timer).is_greater(0.0)


# The window's scaling (project.godot, window/stretch) must not change how fast the mouse turns the camera
func test_mouse_look_reads_unscaled_motion() -> void:
	var yaw: float = player.get_view_state().camera_yaw
	var event := InputEventMouseMotion.new()
	event.relative = Vector2(10, 0)
	event.screen_relative = Vector2(20, 0)
	player._input(event)
	assert_float(yaw - player.get_view_state().camera_yaw).is_equal_approx(20 * player.camera_sensitivity, 0.0001)
