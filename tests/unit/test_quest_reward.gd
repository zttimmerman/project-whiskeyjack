extends GdUnitTestSuite

# Idrenna's quest played through in Level 1 by keys: he takes it, puts down the dead, reports back, and has her son's
# shield, with a line on screen that says so. Kills land through take_hit's stats, not a fight.

const LEVEL := "res://scenes/world/Level1.tscn"
const QUEST := "clear_eastern_road"
const REWARD := "shield_wooden"
const BESIDE_HER := Vector3(-2, 1, 0.4)  # she stands at (-2, 1, 2)
const ON_THE_ROAD := Vector3(7, 1, 0)

var level: Node3D
var player: CharacterBody3D
var _quests: Array


func before_test() -> void:
	_quests = [
		QuestManager._active_quests.duplicate(true),
		QuestManager._completed_quests.duplicate(),
		QuestManager._flags.duplicate(true),
	]
	QuestManager._active_quests.clear()
	QuestManager._completed_quests.clear()
	QuestManager._flags.clear()
	level = auto_free((load(LEVEL) as PackedScene).instantiate())
	level.process_mode = Node.PROCESS_MODE_PAUSABLE
	add_child(level)
	player = level.get_node("Player")
	for _i in 3:
		await get_tree().process_frame
	await _frames(10)


func after_test() -> void:
	QuestManager._active_quests = _quests[0]
	QuestManager._completed_quests.assign(_quests[1])
	QuestManager._flags = _quests[2]
	AudioManager.stop_music()
	get_tree().paused = false
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func _frames(count: int) -> void:
	for _i in count:
		await get_tree().physics_frame


func _interact() -> void:
	Input.action_press("interact")
	await _frames(2)
	Input.action_release("interact")
	await _frames(20)  # past the choices' guard


## Walks up to her and presses interact until she has nothing left to say
func _talk() -> void:
	player.global_position = BESIDE_HER
	player.look_at(Vector3(-2, 1, 2))
	await _frames(5)
	await _interact()
	assert_bool(DialogueRunner.is_active()).is_true()
	for _press in 20:
		if not DialogueRunner.is_active():
			break
		await _interact()
	assert_bool(DialogueRunner.is_active()).is_false()


func _walk_the_road() -> void:
	player.global_position = ON_THE_ROAD
	await _frames(5)


func _put_down_the_dead() -> void:
	for enemy: Node in level.get_children():
		if enemy.is_in_group("enemy"):
			enemy.stats.take_damage(10000)
	await _frames(2)


func _has_the_reward() -> bool:
	return player.inventory.items.any(func(item: Item) -> bool: return item.id == REWARD)


func _notice() -> Label:
	return level.get_node("CanvasLayer/HUD/NoticeLabel")


func test_the_shield_is_his_and_he_is_told() -> void:
	await _talk()
	await _walk_the_road()
	assert_bool(_has_the_reward()).is_false()
	await _put_down_the_dead()
	await _talk()
	assert_bool(QuestManager.is_quest_complete(QUEST)).is_true()
	assert_bool(_has_the_reward()).is_true()
	await _frames(30)
	assert_bool(_notice().is_visible_in_tree()).is_true()
	assert_float(_notice().modulate.a).is_greater(0.5)
	assert_str(_notice().text).contains((load("res://data/items/%s.tres" % REWARD) as Item).name)


# He can meet the dead before he meets her
func test_the_dead_put_down_first_still_count() -> void:
	await _walk_the_road()
	await _put_down_the_dead()
	await _talk()
	assert_str(QuestManager.get_quest_stage(QUEST)).is_equal("return_to_keeper")
	await _talk()
	assert_bool(_has_the_reward()).is_true()


func test_with_a_full_pack_the_shield_lies_at_his_feet() -> void:
	var potion: Item = load("res://data/items/potion_health.tres")
	while player.inventory.add_item(potion):
		pass
	await _talk()
	await _walk_the_road()
	await _put_down_the_dead()
	await _talk()
	assert_bool(_has_the_reward()).is_false()
	var lying := get_tree().get_nodes_in_group("dropped_item")
	assert_array(lying).has_size(1)
	assert_str(lying[0].item.id).is_equal(REWARD)
	await _frames(30)
	assert_str(_notice().text).contains("full")
