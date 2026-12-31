extends Node

# Review photos of the interact prompt and the dialogue box in Level 1, beside Keeper Idrenna. Windowed, one
# launch per window size:
#   scripts/tools/quiet_godot.sh <godot> --path . --resolution 1280x720 \
#       res://scripts/review/talk_photos.tscn -- --save-slot=photos <out dir> <720|1080>
# Writes <shot>_<size>.png: the prompt at talking distance, a line without choices, the line with the
# most choices, the longest line in the data, what the screen says he was given, then the choices again close to a lit
# candle bank and in the darkest spot measured in the level.

const LEVEL := "res://scenes/world/Level1.tscn"
const QUEST := "clear_eastern_road"
const TALK_DISTANCE := 1.7
# [shot, where he stands, his yaw in degrees, the camera's pitch]
const PLACES := [["torch", Vector3(0.5, 1, 4.0), 180.0, 0.0], ["dark", Vector3(30, 1, 6), -135.0, -0.1]]
const SETTLE := 60  # physics frames for the camera to come to rest
const TYPED := 4.0  # seconds: longer than the longest line takes to type out

var _out := ""
var _size := ""


func _ready() -> void:
	var args: Array = Array(OS.get_cmdline_user_args()).filter(func(a: String) -> bool: return not a.begins_with("--"))
	_out = args[0]
	_size = args[1]
	process_mode = Node.PROCESS_MODE_ALWAYS
	DirAccess.make_dir_recursive_absolute(_out)
	var level := (load(LEVEL) as PackedScene).instantiate()
	level.process_mode = Node.PROCESS_MODE_PAUSABLE
	add_child(level)
	var player := level.get_node("Player") as CharacterBody3D
	player.set_process_input(false)
	var npc := level.get_node("VillageElder") as Node3D
	for enemy in get_tree().get_nodes_in_group("enemy"):
		enemy.queue_free()
	# A key or click meant for another app can reach this window, and must not turn the camera or answer her.
	# Interact keeps its key, for the prompt's text, so the box itself stops listening
	var box := level.get_node("CanvasLayer/DialogueUI") as Control
	box.set_physics_process(false)
	box.set_process_input(false)
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for action in InputMap.get_actions():
		if action != "interact":
			InputMap.action_erase_events(action)
	_stand_before(player, npc)
	for i in SETTLE:
		await get_tree().physics_frame
	await _save("prompt")
	npc.call("interact")
	await _typed()
	await _save("choices")
	await DialogueRunner.advance(0)
	await DialogueRunner.advance(0)  # she gives the quest
	await _typed()
	await _save("line")
	await DialogueRunner.advance()
	while QuestManager.get_quest_stage(QUEST) != "return_to_keeper":
		QuestManager.advance_quest(QUEST)
	DialogueRunner.start("village_elder")  # straight to the report: her longest line
	await _typed()
	await DialogueRunner.advance(0)
	await _typed()
	await _save("longest")
	while DialogueRunner.is_active():
		await DialogueRunner.advance()
	for i in SETTLE:
		await get_tree().physics_frame
	await _save("reward")
	QuestManager._completed_quests.clear()  # her first conversation again, with choices
	for place: Array in PLACES:
		DialogueRunner._end()
		player.global_position = place[1]
		var yaw := deg_to_rad(place[2])
		player.call("apply_view_state", {"facing": yaw, "camera_yaw": yaw, "camera_pitch": place[3]})
		for i in SETTLE * 4:  # past the quest-complete flash
			await get_tree().physics_frame
		DialogueRunner.start("village_elder")
		await _typed()
		await _save(place[0])
	get_tree().paused = false
	get_tree().quit()


func _stand_before(player: CharacterBody3D, npc: Node3D) -> void:
	var away := ((player.global_position - npc.global_position) * Vector3(1, 0, 1)).normalized()
	player.global_position = npc.global_position + away * TALK_DISTANCE
	var yaw := atan2(away.x, away.z)
	player.call("apply_view_state", {"facing": yaw, "camera_yaw": yaw, "camera_pitch": 0.0})


func _typed() -> void:
	await get_tree().create_timer(TYPED).timeout


func _save(shot: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(_out.path_join("%s_%s.png" % [shot, _size]))
	print("SAVED ", shot)
