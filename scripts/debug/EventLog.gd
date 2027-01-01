extends Node

## Gameplay event log (autoload EventLog): one JSON object per line, stamped with the physics frame,
## for replays (scripts/review/replay.tscn), their metrics (scripts/review/replay_metrics.py) and
## playtests. Off unless a file is named, and off it opens nothing and writes nothing; every hook in
## gameplay code is guarded by `if EventLog.enabled:`, so an off log costs one bool check.
##   godot ... -- --event-log=<path>      (or `--event-log <path>`; wins over the env var)
##   WHISKEYJACK_EVENT_LOG=<path> godot ...
## Paths are absolute, res://, user://, or relative to the project directory.
##
## Events and their fields (besides "frame" and "event"):
##   attack_started  actor, kind (light | heavy | melee | ranged), combo_index and damage (player)
##                   and contact_frame (a player's light: the frame its clip says it lands on)
##   attack_released actor, held_s, damage, contact_frame   (the player lets go of a heavy. A light whose
##                   button stays down starts a second attack, the heavy, 0.15 s after its own)
##   charge_full     actor
##   attack_cut      actor                   (a hit cut the player's attack short)
##   attack_windup   actor                   (an enemy's tell begins: logged with its attack_started)
##   attack_release  actor, kind (ranged)    (the arrow leaves; the draw is windup to release)
##   hitbox_open     actor, heavy, damage    (logged when activate() is called; the overlap
##   hitbox_close    actor                    starts on the next physics step)
##   hit             attacker, target, damage, heavy, iframed
##   iframe_block    target, attacker        (a hit ignored by i-frames)
##   damage_taken    target, attacker, raw, amount, hp, max_hp, stopped   (the share a guard stopped, 0 to 1)
##   hit_stop        duration_s              (a landed hit freezes time)
##   hit_flash       target
##   flinch          actor, duration_s       (the player, at most once a second)
##   dodge_start     actor, duration_s, invincible
##   dodge_end       actor, invincible
##   stagger         actor, interrupted_attack
##   death           actor
##   lock_on         actor, target
##   lock_off        actor
##   detected        actor, target, distance, line_of_sight   (enemy spotted the player)
##   disengaged      actor, distance          (enemy leashed back to idle)
##   lost_sight      actor, distance          (a chasing enemy lost sight and starts searching)
##   search_end      actor, outcome (regained | gave_up)   (regained: a detected event follows)
##   dialogue        kind (started, with dialogue_id | line, with speaker, text and choices | ended)
##   quest           kind (started | updated | completed), quest_id, stage
## The replay runner adds scenario_start, input and scenario_end, and with cam_* checks one "camera" event
## per frame (fields in scripts/review/camera_probe.gd, plus target, camera_position and player_position).

const ARG := "--event-log"
const ENV := "WHISKEYJACK_EVENT_LOG"
## The line-of-sight probe's height above both bodies' origins; it collides with layer 1, "world"
const EYE_HEIGHT := 0.8
const WorldRay := preload("res://scripts/combat/WorldRay.gd")

var enabled: bool = false
var path: String = ""
## Subtracted from Engine.get_physics_frames(); a replay sets it at its first frame
var frame_origin: int = 0

var _file: FileAccess = null


func _ready() -> void:
	configure(OS.get_cmdline_user_args(), OS.get_environment(ENV))


## The log path from user args (`--event-log=<p>` or `--event-log <p>`), else the env value; "" is off
func resolve_path(args: PackedStringArray, env_value: String) -> String:
	for i in args.size():
		var arg := args[i]
		if arg.begins_with(ARG + "="):
			return arg.trim_prefix(ARG + "=")
		if arg == ARG and i + 1 < args.size():
			return args[i + 1]
	return env_value


func configure(args: PackedStringArray, env_value: String) -> void:
	var p := resolve_path(args, env_value)
	if not p.is_empty():
		open(p)


func open(log_path: String) -> bool:
	close()
	var dir := log_path.get_base_dir()
	if not dir.is_empty() and not DirAccess.dir_exists_absolute(dir):
		DirAccess.make_dir_recursive_absolute(dir)
	_file = FileAccess.open(log_path, FileAccess.WRITE)
	if _file == null:
		push_error("EventLog: can't open %s (%s)" % [log_path, error_string(FileAccess.get_open_error())])
		return false
	path = log_path
	enabled = true
	_connect_quests(true)
	_connect_dialogue(true)
	return true


func close() -> void:
	if _file:
		_file.close()
		_file = null
	if enabled:
		_connect_quests(false)
		_connect_dialogue(false)
	enabled = false


func log_event(event: String, data: Dictionary = {}) -> void:
	log_event_at(Engine.get_physics_frames() - frame_origin, event, data)


## The same, stamped with a given frame (relative to frame_origin): the replay logs an input on the
## frame it lands, one frame after it applies it
func log_event_at(frame: int, event: String, data: Dictionary = {}) -> void:
	if _file == null:
		return
	var entry := {"frame": frame, "event": event}
	entry.merge(data)
	_file.store_line(JSON.stringify(entry, "", false))
	_file.flush()  # a run that crashes or is killed keeps everything up to that frame


## A stable name for a node in the log: its name, or its scene file's name when the engine named it
## (nodes added without a name get @Class@<id>, which changes from run to run)
func label(node: Node) -> String:
	if not is_instance_valid(node):
		return ""
	var n := String(node.name)
	if n.begins_with("@") and not node.scene_file_path.is_empty():
		return node.scene_file_path.get_file().get_basename()
	return n


## Distances and positions in the log are rounded, so physics noise below a millimetre never shows
func round3(value: float) -> float:
	return snappedf(value, 0.001)


## Whether nothing on the world layer lies between two bodies, at eye height. Characters (the player and
## enemies share layer 1 with the level) don't count, as in enemy sight (scripts/combat/WorldRay.gd).
func line_of_sight(from: Node3D, to: Node3D) -> bool:
	if not is_instance_valid(from) or not is_instance_valid(to) or not from.is_inside_tree():
		return false
	var exclude: Array[RID] = []
	for body in [from, to]:
		if body is CollisionObject3D:
			exclude.append((body as CollisionObject3D).get_rid())
	return WorldRay.is_clear(
		from.get_world_3d().direct_space_state,
		WorldRay.make_query(exclude),
		from.global_position + Vector3.UP * EYE_HEIGHT,
		to.global_position + Vector3.UP * EYE_HEIGHT
	)


func _connect_quests(on: bool) -> void:
	var handlers := {
		"quest_started": _on_quest_started,
		"quest_updated": _on_quest_updated,
		"quest_completed": _on_quest_completed,
	}
	_connect_autoload("QuestManager", handlers, on)


func _connect_dialogue(on: bool) -> void:
	var handlers := {
		"dialogue_started": _on_dialogue_started,
		"line_ready": _on_line_ready,
		"dialogue_ended": _on_dialogue_ended,
	}
	_connect_autoload("DialogueRunner", handlers, on)


func _connect_autoload(autoload: String, handlers: Dictionary, on: bool) -> void:
	if not is_inside_tree():
		return
	var source := get_node_or_null("/root/" + autoload)
	if source == null:
		return
	for sig: String in handlers:
		var handler: Callable = handlers[sig]
		if on and not source.is_connected(sig, handler):
			source.connect(sig, handler)
		elif not on and source.is_connected(sig, handler):
			source.disconnect(sig, handler)


func _on_dialogue_started(dialogue_id: String) -> void:
	log_event("dialogue", {"kind": "started", "dialogue_id": dialogue_id})


func _on_line_ready(speaker: String, text: String, choices: Array) -> void:
	log_event("dialogue", {"kind": "line", "speaker": speaker, "text": text, "choices": choices.size()})


func _on_dialogue_ended() -> void:
	log_event("dialogue", {"kind": "ended"})


func _on_quest_started(quest_id: String) -> void:
	log_event("quest", {"kind": "started", "quest_id": quest_id, "stage": ""})


func _on_quest_updated(quest_id: String, stage_id: String) -> void:
	log_event("quest", {"kind": "updated", "quest_id": quest_id, "stage": stage_id})


func _on_quest_completed(quest_id: String) -> void:
	log_event("quest", {"kind": "completed", "quest_id": quest_id, "stage": ""})
