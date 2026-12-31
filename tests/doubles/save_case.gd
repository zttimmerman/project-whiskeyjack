extends GdUnitTestSuite

# What the save suites share: SaveManager on a fresh instance of the autoload's script, writing only to its own slot
# (user://save_gdunit.json). A stand-in world node plays the current scene, with a fake player
# (tests/doubles/fake_player.gd). The QuestManager autoload's state and the tree's current scene are restored after
# every test, and the real user://save.json is checked untouched.

const SLOT := "gdunit"
const SWORD := "res://data/items/sword_iron.tres"
const SHIELD := "res://data/items/shield_wooden.tres"
const TUNIC := "res://data/items/tunic_wool.tres"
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
