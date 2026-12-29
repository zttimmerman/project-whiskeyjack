extends Node

# Shared-body trial: review photos from the real scene (Level 1, its lights, the player's own camera), every model
# in the same spots. Windowed (headless can't render):
#   godot --path . res://scripts/tools/trials/shared_body/capture.tscn -- <out dir>
# Writes <shot>_<model>.png for: play (gameplay camera, standing), run, heavy (gameplay camera), side_run,
# side_heavy, front, turned, face.

const TRIAL := "res://scenes/world/trials/SharedBodyTrial.tscn"
const NAMES := ["today", "character1", "character2", "retro", "rich"]
const SPOT := Vector3(-1.5, 0.95, 0.0)
const FACING := -PI / 2  # looks down +X, toward the corridor
const SETTLE := 24

var _level: Node
var _player: CharacterBody3D
var _switch: Node
var _camera := Camera3D.new()
var _out := ""


func _ready() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	_out = OS.get_cmdline_user_args()[0]
	_level = (load(TRIAL) as PackedScene).instantiate()
	add_child(_level)
	_player = _level.get_node("Player")
	_player.set_process_input(false)  # a moving mouse must not turn the camera
	_switch = _level.get_node("ModelSwitch")
	_level.get_node("CanvasLayer").visible = false
	_switch.get_node("Overlay").visible = false
	for body in _level.get_children():
		if body.is_in_group("enemy") or body.name == "VillageElder":
			body.queue_free()
	add_child(_camera)
	_camera.fov = 40.0
	for i in NAMES.size():
		_switch.show_model(i)
		await _shoot_model(NAMES[i])
	get_tree().quit()


func _shoot_model(label: String) -> void:
	await _reset()
	await _save("play_" + label)
	Input.action_press("move_forward")
	await _physics(26)
	await _save("run_" + label)
	await _save_from("side_run_" + label, Vector3(0.6, 0.25, 2.6), 0.1)
	Input.action_release("move_forward")
	await _reset()
	for shot: Array in [["heavy", 14], ["heavy2", 24]]:
		await _reset()
		Input.action_press("attack_heavy")
		await _physics(1)
		Input.action_release("attack_heavy")
		await _physics(shot[1])
		await _save("%s_%s" % [shot[0], label])
		await _save_from("side_%s_%s" % [shot[0], label], Vector3(1.9, 0.3, 2.2), 0.0)
		await _physics(80)
	await _reset()
	await _save_from("front_" + label, Vector3(2.9, 0.15, 0.0), 0.0)
	await _save_from("turned_" + label, Vector3(2.2, 0.25, 1.9), 0.0)
	await _save_from("face_" + label, Vector3(1.0, 0.62, 0.25), 0.5)


func _reset() -> void:
	_player.velocity = Vector3.ZERO
	_player.global_position = SPOT
	_player.set("_cam_yaw", FACING)
	_player.set("_cam_pitch", 0.0)
	_player.rotation.y = FACING
	_player.set("_playing_oneshot", false)  # the interrupted swing never reports its end
	(_player.get("_anim_player") as AnimationPlayer).play("idle")
	await _physics(SETTLE)


func _physics(frames: int) -> void:
	for i in frames:
		await get_tree().physics_frame


func _save_from(shot: String, offset: Vector3, aim_height: float) -> void:
	_camera.look_at_from_position(
		_player.global_position + offset, _player.global_position + Vector3.UP * aim_height, Vector3.UP
	)
	_camera.current = true
	await _save(shot)
	(_player.get_node("CameraRig/Camera3D") as Camera3D).current = true


func _save(shot: String) -> void:
	get_tree().paused = true
	await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(_out.path_join(shot + ".png"))
	get_tree().paused = false
	print("SAVED ", shot)
