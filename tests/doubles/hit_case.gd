extends GdUnitTestSuite

# The real player and levies on flat ground, hit by real hitboxes: what test_hit_feedback and
# test_attack_interrupt share.

const PLAYER := "res://scenes/player/Player.tscn"
const LEVY := "res://scenes/enemies/BaseEnemy.tscn"
const BODY_Y := 0.9
const HZ := 60.0
const COMMIT_FRAMES := 9  # 0.15 s: a heavy has blended into its swing
const PLAYER_HURT_LAYER := 1
const ENEMY_HURT_LAYER := 4

var _player: CharacterBody3D
var _landed: Array[Dictionary] = []  # per landed blow, as it lands: who, whether time stopped, who flashes
var _world: Node3D  # the running scene, which particles and sounds are added to


func before_test() -> void:
	_world = Node3D.new()
	get_tree().root.add_child(_world)
	get_tree().current_scene = _world
	var ground := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(80, 1, 80)
	shape.shape = box
	ground.add_child(shape)
	ground.position.y = -0.5
	add_child(auto_free(ground))
	_player = (load(PLAYER) as PackedScene).instantiate()
	_player.stats = _player.stats.duplicate()
	_player.inventory = Inventory.new()
	_player.get_node("HurtboxComponent").stats = _player.stats
	_player.position = Vector3(0, BODY_Y, 0)
	add_child(auto_free(_player))
	_player.apply_view_state({"facing": 0.0, "camera_yaw": 0.0, "camera_pitch": -0.2})
	_watch(_player)
	await _frames(3)


# Looks at the instant of the blow: a slow machine's next frame can come after the hit-stop
func _watch(who: Node) -> void:
	who.get_node("HurtboxComponent").hurt.connect(
		func(_hitbox: HitboxComponent, _amount: int) -> void:
			var flashing := get_children().filter(func(node: Node) -> bool: return _flashing(node))
			_landed.append({"who": who, "stopped": Engine.time_scale == 0.0, "flashing": flashing})
	)


func after_test() -> void:
	for action: String in ["move_forward", "attack_light", "attack_heavy", "dodge"]:
		Input.action_release(action)
	# A hit-stop still running would freeze the next test's first frames
	await get_tree().create_timer(0.2, true, false, true).timeout
	_landed.clear()
	get_tree().current_scene = null
	_world.free()


func _frames(count: int) -> void:
	for _i in count:
		await get_tree().physics_frame


func _levy(at: Vector3) -> CharacterBody3D:
	var levy: CharacterBody3D = auto_free((load(LEVY) as PackedScene).instantiate())
	levy.position = at
	add_child(levy)
	levy.set_physics_process(false)
	_watch(levy)
	return levy


# One blow on whoever stands at `at`: a hitbox opened there and closed two physics frames later
func _strike(at: Vector3, layer: int = PLAYER_HURT_LAYER, heavy: bool = false, damage: int = 5) -> HitboxComponent:
	# On a slow machine a few physics steps can still run inside the last blow's hit-stop, and find no overlaps
	while Engine.time_scale == 0.0:
		await get_tree().process_frame
	var hitbox := HitboxComponent.new()
	var shape := CollisionShape3D.new()
	var sphere := SphereShape3D.new()
	sphere.radius = 0.3
	shape.shape = sphere
	hitbox.add_child(shape)
	hitbox.collision_layer = 16 if layer == PLAYER_HURT_LAYER else 8
	hitbox.collision_mask = layer
	hitbox.damage = damage
	hitbox.is_heavy = heavy
	hitbox.knockback_force = 0.0
	hitbox.position = at
	add_child(auto_free(hitbox))
	hitbox.activate()
	await _frames(3)
	hitbox.deactivate()
	return hitbox


func _flashing(who: Node) -> bool:
	return who.find_children("*", "MeshInstance3D", true, false).any(
		func(mesh: MeshInstance3D) -> bool:
			var layer := mesh.material_overlay as ShaderMaterial
			return layer != null and layer.get_shader_parameter(&"strength") > 0.0
	)


func _press(action: String) -> void:
	Input.action_press(action)
	await _frames(2)
	Input.action_release(action)


func _press_dodge() -> void:
	Input.action_press("dodge")
	await _frames(2)
	Input.action_release("dodge")
	assert_bool(_player._is_dodging).override_failure_message("the dodge didn't start").is_true()


func _equip(id: String) -> void:
	var item := load("res://data/items/%s.tres" % id) as Item
	_player.inventory.add_item(item)
	_player.inventory.equip_item(item, _player.stats)
