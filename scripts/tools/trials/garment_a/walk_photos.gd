extends Node

# Trial garment A: Keeper Idrenna mid-walk in the crypt room's own light, from fixed cameras. Windowed:
#   scripts/tools/quiet_godot.sh <godot> --path . --resolution 1280x720 \
#       res://scripts/tools/trials/garment_a/walk_photos.tscn -- <out dir> [frames per view]

const NPC_SCENE := "res://scenes/npcs/NPC.tscn"
const ROOM := "res://scenes/world/crypt/CryptRoom.tscn"
const SPOT := Vector3(0, 0, 1.5)
const VIEWS := [["walk_side", PI / 2], ["walk_front", 0.0], ["walk_back", PI - 0.6]]
const EYE := Vector3(0, 1.2, 3.0)
const LOOK := Vector3(0, 0.92, 0)


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	var frames := int(args[1]) if args.size() > 1 else 4
	DirAccess.make_dir_recursive_absolute(args[0])
	var room := (load(ROOM) as PackedScene).instantiate()
	add_child(room)
	var player := room.get_node("Player") as CharacterBody3D
	player.set_process_input(false)
	player.set_physics_process(false)
	player.visible = false
	for enemy in get_tree().get_nodes_in_group("enemy"):
		enemy.queue_free()
	var npc := (load(NPC_SCENE) as PackedScene).instantiate() as Node3D
	room.add_child(npc)
	var model := npc.get_node("Model") as Node3D
	model.rotation.y = 0.0
	npc.global_position = SPOT - Vector3(0, model.position.y, 0)
	var clips := npc.get_node("Model/AnimationPlayer") as AnimationPlayer
	clips.play("walk", 0.0)
	clips.speed_scale = 0.0
	var camera := Camera3D.new()
	camera.fov = 40.0
	add_child(camera)
	camera.look_at_from_position(SPOT + EYE, SPOT + LOOK, Vector3.UP)
	camera.current = true
	for view: Array in VIEWS:
		npc.rotation.y = view[1]
		for f in frames:
			clips.seek(clips.current_animation_length * f / frames, true)
			for i in 12:
				await get_tree().process_frame
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png(args[0].path_join("%s_%d.png" % [view[0], f]))
	print("SAVED walk")
	get_tree().quit()
