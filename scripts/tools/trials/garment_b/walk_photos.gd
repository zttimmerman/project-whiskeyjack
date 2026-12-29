extends "res://scripts/review/npc_photos.gd"

# Garment trial: Keeper Idrenna mid-walk, in the same crypt room and light and at the same cameras as npc_photos.tscn.
#   scripts/tools/quiet_godot.sh <godot> --path . --resolution 1280x720 \
#       res://scripts/tools/trials/garment_b/walk_photos.tscn -- <out dir>

const TIMES := [0.0, 0.17, 0.33, 0.5, 0.67, 0.83]  # shares of the clip
const VIEWS := {"front": 0.0, "side": PI / 2, "back": PI}


func _ready() -> void:
	_out = OS.get_cmdline_user_args()[0]
	DirAccess.make_dir_recursive_absolute(_out)
	add_child(_camera)
	_camera.fov = 40.0
	var room := (load(ROOM) as PackedScene).instantiate()
	add_child(room)
	var player := _quiet(room)
	player.set_physics_process(false)
	player.visible = false
	player.global_position = SPOT + Vector3(0, 0.9, 6)
	var npc := (load(NPC_SCENE) as PackedScene).instantiate() as Node3D
	room.add_child(npc)
	var model := npc.get_node("Model") as Node3D
	model.rotation.y = 0.0
	npc.global_position = SPOT - Vector3(0, model.position.y, 0)
	var clips := npc.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
	clips.play("walk", 0.0)
	clips.speed_scale = 0.0
	for i in TIMES.size():
		clips.seek(clips.get_animation("walk").length * TIMES[i], true)
		for view: String in VIEWS:
			npc.rotation.y = VIEWS[view]
			await _from("walk_%s_%d" % [view, i], SPOT + Vector3(0, 1.2, 3.0), SPOT + Vector3(0, 0.92, 0))
	get_tree().quit()
