extends GdUnitTestSuite
# gdUnit4 signal asserts are coroutines behind an abstract interface, so the analyzer flags their
# required await as redundant
@warning_ignore_start("redundant_await")

# Characterization tests for SaveManager on a fresh instance of the autoload's script, writing
# only to its own slot (user://save_gdunit.json). A stand-in world node plays the current scene,
# with a fake player (tests/doubles/fake_player.gd). The QuestManager autoload's state and the
# tree's current scene are restored after every test, and the real user://save.json is checked
# untouched.

const SLOT := "gdunit"
const SWORD := "res://data/items/sword_iron.tres"
const SHIELD := "res://data/items/shield_wooden.tres"
const FakePlayer := preload("res://tests/doubles/fake_player.gd")
const SCENE := "res://scenes/world/Level1.tscn"
const OTHER_SCENE := "res://scenes/world/Level2.tscn"

var saves: Node
var world: Node3D
var player: CharacterBody3D
var enemy: Node3D
var _prev_scene: Node
var _quest_snapshot: Array
var _real_mtime: int


func before_test() -> void:
	_real_mtime = _real_save_mtime()
	_quest_snapshot = [
		QuestManager._active_quests.duplicate(true),
		QuestManager._completed_quests.duplicate(),
		QuestManager._flags.duplicate(true),
	]
	QuestManager._active_quests.clear()
	QuestManager._completed_quests.clear()
	QuestManager._flags.clear()

	saves = auto_free(load("res://autoloads/SaveManager.gd").new())
	add_child(saves)
	saves.set_save_slot(SLOT)
	DirAccess.remove_absolute(ProjectSettings.globalize_path(saves.get_save_path()))

	world = Node3D.new()
	world.name = "SaveTestWorld"
	world.scene_file_path = SCENE
	player = FakePlayer.new()
	player.name = "Player"
	player.stats = CharacterStats.new()
	player.inventory = Inventory.new()
	world.add_child(player)
	enemy = Node3D.new()
	enemy.name = "EnemyA"
	enemy.add_to_group("enemy")
	world.add_child(enemy)
	enemy.owner = world
	get_tree().root.add_child(world)
	_prev_scene = get_tree().current_scene
	get_tree().current_scene = world
	GameManager.player = null


func after_test() -> void:
	DirAccess.remove_absolute(ProjectSettings.globalize_path(saves.get_save_path()))
	if GameManager.player == player:
		GameManager.player = null
	if is_instance_valid(_prev_scene):
		get_tree().current_scene = _prev_scene
	world.free()
	QuestManager._active_quests = _quest_snapshot[0]
	QuestManager._completed_quests.assign(_quest_snapshot[1])
	QuestManager._flags = _quest_snapshot[2]
	assert_int(_real_save_mtime()).override_failure_message("user://save.json was modified").is_equal(_real_mtime)


func test_slot_never_points_at_the_real_save() -> void:
	assert_str(saves.get_save_path()).is_equal("user://save_gdunit.json")
	assert_str(saves.get_save_path()).is_not_equal(saves.SAVE_PATH)


func test_invalid_slot_keeps_the_current_path() -> void:
	await (
		assert_error(func() -> void: saves.set_save_slot("../escape"))
		. is_push_error("SaveManager: invalid save slot '../escape', keeping user://save_gdunit.json")
	)
	assert_str(saves.get_save_path()).is_equal("user://save_gdunit.json")


func test_round_trip_restores_player_quests_and_kills() -> void:
	# State to save: position, view, stats, an equipped sword, a quest mid-way, one kill
	player.position = Vector3(3.0, 1.0, -2.0)
	player.apply_view_state({"facing": 1.1, "camera_yaw": 2.3, "camera_pitch": -0.1})
	var sword: Item = load(SWORD)
	player.inventory.add_item(sword)
	player.inventory.add_item(load("res://data/items/potion_health.tres"))
	player.inventory.equip_item(sword, player.stats)
	player.stats.current_hp = 42
	player.stats.experience = 60
	QuestManager.start_quest("clear_eastern_road")
	QuestManager.advance_quest("clear_eastern_road")
	QuestManager.set_flag("idrenna_turned_down")
	saves.record_enemy_killed(enemy)
	saves.save_game()
	assert_bool(saves.save_exists()).is_true()
	assert_bool(saves.is_save_compatible()).is_true()
	var saved := _read_save()
	assert_int(int(saved.version)).is_equal(saves.SAVE_FORMAT_VERSION)
	assert_str(saved.scene).is_equal(SCENE)
	assert_array(saved.world.killed_enemies).contains_exactly(["EnemyA"])

	# Change everything, then load
	player.position = Vector3.ZERO
	player.apply_view_state({"facing": 0.0, "camera_yaw": 0.0, "camera_pitch": 0.0})
	player.stats.current_hp = 100
	player.stats.experience = 0
	player.inventory.unequip_item("weapon", player.stats)
	player.inventory.items.clear()
	QuestManager._active_quests.clear()
	QuestManager._flags.clear()
	saves.load_game()

	assert_vector(player.global_position).is_equal_approx(Vector3(3.0, 1.0, -2.0), Vector3.ONE * 0.001)
	assert_float(player.get_view_state().camera_yaw).is_equal_approx(2.3, 0.0001)
	assert_int(player.stats.current_hp).is_equal(42)
	assert_int(player.stats.experience).is_equal(60)
	# Saved stats already include the sword; loading must not apply it a second time
	assert_int(player.stats.attack).is_equal(15)
	assert_int(player.inventory.items.size()).is_equal(2)
	assert_str(player.inventory.equipment["weapon"].id).is_equal("sword_iron")
	assert_str(QuestManager.get_quest_stage("clear_eastern_road")).is_equal("defeat_monsters")
	assert_bool(QuestManager.get_flag("idrenna_turned_down")).is_true()
	# The killed enemy leaves the group at once and is freed
	assert_bool(enemy.is_in_group("enemy")).is_false()
	assert_bool(enemy.is_queued_for_deletion()).is_true()


func test_save_for_another_scene_is_ignored() -> void:
	player.stats.current_hp = 42
	player.position = Vector3(3.0, 1.0, -2.0)
	saves.save_game()
	world.scene_file_path = OTHER_SCENE
	assert_bool(saves.save_exists()).is_true()
	assert_bool(saves.is_save_compatible()).is_false()
	player.stats.current_hp = 100
	player.position = Vector3.ZERO
	saves.load_game()
	assert_int(player.stats.current_hp).is_equal(100)
	assert_vector(player.position).is_equal(Vector3.ZERO)


func test_other_format_version_is_ignored() -> void:
	player.stats.current_hp = 42
	saves.save_game()
	var data := _read_save()
	data.version = saves.SAVE_FORMAT_VERSION - 1
	_write_save(data)
	assert_bool(saves.is_save_compatible()).is_false()
	data.erase("version")  # a missing version reads as format 1
	_write_save(data)
	assert_bool(saves.is_save_compatible()).is_false()
	player.stats.current_hp = 100
	saves.load_game()
	assert_int(player.stats.current_hp).is_equal(100)


func test_save_without_flags_loads_with_none() -> void:
	# Saves from before world flags existed have no "flags" key; they load as "no flags set"
	saves.save_game()
	var data := _read_save()
	data.quests.erase("flags")
	_write_save(data)
	QuestManager.set_flag("idrenna_turned_down")
	saves.load_game()
	assert_bool(QuestManager.has_flag("idrenna_turned_down")).is_false()


func test_runtime_spawned_enemy_is_not_recorded() -> void:
	var spawned := Node3D.new()
	world.add_child(spawned)  # no owner: not part of the scene file
	saves.record_enemy_killed(spawned)
	saves.save_game()
	assert_array(_read_save().world.killed_enemies).is_empty()


func test_taken_pickup_stays_taken_after_load() -> void:
	# A pickup placed in the scene file and taken before the save is gone again after a load
	var pickup := _add_pickup("PotionA")
	saves.record_pickup_taken(pickup)
	saves.save_game()
	assert_array(_read_save().world.taken_pickups).contains_exactly(["PotionA"])
	saves.load_game()
	assert_bool(pickup.is_in_group("pickup")).is_false()
	assert_bool(pickup.is_queued_for_deletion()).is_true()


func test_save_without_taken_pickups_keeps_every_pickup() -> void:
	# Saves from before pickups existed have no "taken_pickups" key
	var pickup := _add_pickup("PotionA")
	saves.save_game()
	var data := _read_save()
	data.world.erase("taken_pickups")
	_write_save(data)
	saves.load_game()
	assert_bool(pickup.is_queued_for_deletion()).is_false()


func test_a_dropped_item_lies_there_again_after_load() -> void:
	var dropped := _dropped_items()
	assert_array(dropped).is_empty()
	load("res://scenes/items/DroppedItem.gd").place(load(SWORD), world, Vector3(2, 0, -3))
	saves.save_game()
	# Loading twice never doubles it
	saves.load_game()
	saves.load_game()
	dropped = _dropped_items()
	assert_int(dropped.size()).is_equal(1)
	assert_str(dropped[0].item.id).is_equal("sword_iron")
	assert_vector(dropped[0].global_position).is_equal_approx(Vector3(2, 0, -3), Vector3.ONE * 0.001)


func test_save_without_dropped_items_still_loads() -> void:
	# Saves from before items could be dropped have no "dropped_items" key
	player.stats.attack = 17
	saves.save_game()
	var data := _read_save()
	data.world.erase("dropped_items")
	_write_save(data)
	player.stats.attack = 1
	saves.load_game()
	assert_int(player.stats.attack).is_equal(17)
	assert_array(_dropped_items()).is_empty()


func _dropped_items() -> Array:
	return get_tree().get_nodes_in_group("dropped_item").filter(
		func(node: Node) -> bool: return world.is_ancestor_of(node) and not node.is_queued_for_deletion()
	)


func _add_pickup(pickup_name: String) -> Node3D:
	var pickup := Node3D.new()
	pickup.name = pickup_name
	pickup.add_to_group("pickup")
	world.add_child(pickup)
	pickup.owner = world
	return pickup


func _read_save() -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(saves.get_save_path()))


func _write_save(data: Dictionary) -> void:
	var f := FileAccess.open(saves.get_save_path(), FileAccess.WRITE)
	f.store_string(JSON.stringify(data))
	f.close()


func _real_save_mtime() -> int:
	var path := "user://save.json"
	return FileAccess.get_modified_time(path) if FileAccess.file_exists(path) else -1


# Saves from before there were trousers and belts hold three armour slots and stats that include his clothes' defence
func test_a_save_from_before_the_new_slots_loads_dressed() -> void:
	player.inventory.add_item(load(SWORD))
	player.inventory.add_item(load(SHIELD))
	saves.save_game()
	var old := _read_save()
	old.player.inventory.equipment = {"weapon": "sword_iron", "helmet": "", "chest": "", "boots": ""}
	old.player.stats.defense = 5
	_write_save(old)
	saves.load_game()
	assert_int(player.stats.defense).is_equal(5)
	assert_str(player.inventory.equipment["weapon"].id).is_equal("sword_iron")
	for slot: String in ["chest", "legs", "boots", "belt"]:
		assert_object(player.inventory.equipment[slot]).override_failure_message(slot).is_not_null()
		assert_bool(player.inventory.items.has(player.inventory.equipment[slot])).is_true()
	assert_object(player.inventory.equipment["helmet"]).is_null()


# What he wore then stays on; the gambeson he'd have to take off for it goes in the pack, and its defence with it
func test_an_old_saves_chest_piece_stays_on() -> void:
	player.inventory.add_item(load(SHIELD))
	saves.save_game()
	var old := _read_save()
	old.player.inventory.equipment = {"weapon": "", "helmet": "", "chest": "shield_wooden", "boots": ""}
	old.player.stats.defense = 9
	_write_save(old)
	saves.load_game()
	assert_str(player.inventory.equipment["chest"].id).is_equal("shield_wooden")
	assert_bool(player.inventory.has_item("gambeson")).is_true()
	assert_int(player.stats.defense).is_equal(6)


# Undressed is a choice in a save that knows the slots
func test_a_new_save_keeps_empty_slots_empty() -> void:
	saves.save_game()
	saves.load_game()
	for slot: String in player.inventory.equipment:
		assert_object(player.inventory.equipment[slot]).override_failure_message(slot).is_null()


func test_a_slot_the_game_no_longer_has_is_ignored() -> void:
	player.inventory.add_item(load(SWORD))
	saves.save_game()
	var odd := _read_save()
	odd.player.inventory.equipment["tail"] = "sword_iron"
	_write_save(odd)
	saves.load_game()
	assert_bool(player.inventory.equipment.has("tail")).is_false()
