extends Node

# Photos of scripted props: labelled cells under Level 1's environment and key light, composed into one PNG. GLBs load
# at runtime, so a rebuild needs no import before a look. Review tool, not part of the game. It needs pixels, so run it
# through the quiet wrapper:
#   scripts/tools/quiet_godot.sh <godot> --path . --resolution 640x360 res://scripts/scripted_props/shots.tscn -- \
#       --sheet bay|shield|walls|niches|stone|clutter|hall|leftovers|set [--dir <folder of GLBs>] --out <png>
#   ... --time <scene>              median frame time at the player's spawn, looking four ways
#   ... --room crypt|level1|leftovers --out <png>    a room through the player's own camera, one frame per ROOMS entry
# --dir defaults to the shipped assets/meshes/; build.py writes to .replay-out/scripted/.

const CELL := Vector2i(640, 480)
const FRAME := Vector2i(1920, 1080)
# Views: [camera position, look-at]
const WALL := [Vector3(1.4, 2.0, 5.6), Vector3(0.05, 1.95, 0)]
const WALL_BACK := [Vector3(1.4, 2.0, -5.6), Vector3(-0.05, 1.95, 0)]
const NICHE := [Vector3(0.5, 1.7, 3.0), Vector3(0, 1.65, 0)]
const NICHE_BACK := [Vector3(-0.5, 1.7, -3.0), Vector3(0, 1.65, 0)]
const PROP := [Vector3(1.15, 1.45, 1.9), Vector3(0, 0.46, 0)]
const PAIR := [Vector3(0.6, 1.6, 2.7), Vector3(0, 0.45, 0)]
const FLOOR := [Vector3(0.6, 3.2, 4.6), Vector3(0, 0, 0.2)]
const PILLAR := [Vector3(1.6, 1.9, 5.0), Vector3(0, 2.0, 0)]
const STEPS := [Vector3(2.0, 2.2, 4.4), Vector3(0, 0.4, 0)]
# [label, pieces, view]; a piece is "id" or "id@x,y,z,turn"
const SHEETS := {
	"bay":
	[
		[
			"bay, from the player's camera",
			[
				"crypt_floor_a@0,0,2",
				"crypt_floor_b@4,0,2",
				"crypt_floor_c@-4,0,2",
				"crypt_floor_b@0,0,6,180",
				"crypt_floor_c@4,0,6,180",
				"crypt_floor_a@-4,0,6,180",
				"crypt_wall_a@-4,0,0",
				"crypt_niche_a@0,0,0",
				"crypt_wall_b@4,0,0",
				"crypt_pillar_a@2.6,0,1.2"
			],
			[Vector3(-0.6, 2.2, 7.6), Vector3(0.3, 1.5, 0)]
		],
		[
			"bay, closer",
			[
				"crypt_floor_a@0,0,2",
				"crypt_floor_c@-4,0,2",
				"crypt_wall_a@-4,0,0",
				"crypt_niche_a@0,0,0",
				"crypt_wall_b@4,0,0"
			],
			[Vector3(-3.0, 2.0, 4.4), Vector3(-1.0, 1.4, 0)]
		],
		["niche a, close", ["crypt_niche_a"], NICHE],
	],
	"shield":
	[
		["line shield, front", ["line_shield"], [Vector3(0.2, 0.45, 1.1), Vector3(0, 0.3, 0)]],
		["line shield, side", ["line_shield"], [Vector3(1.0, 0.45, 0.45), Vector3(0, 0.3, 0)]],
		["line shield, back", ["line_shield"], [Vector3(0.45, 0.6, -0.95), Vector3(0, 0.3, 0)]],
		["round shield, front", ["round_shield"], [Vector3(0.35, 0.55, 1.15), Vector3(0, 0.31, 0)]],
		["round shield, side", ["round_shield"], [Vector3(1.15, 0.45, 0.15), Vector3(0, 0.31, 0)]],
		["round shield, back", ["round_shield"], [Vector3(0.45, 0.6, -1.05), Vector3(0, 0.31, 0)]],
	],
	"walls":
	[
		["wall a", ["crypt_wall_a"], WALL],
		["wall b", ["crypt_wall_b"], WALL],
		["wall c", ["crypt_wall_c"], WALL],
		["wall d", ["crypt_wall_d"], WALL],
		["wall e", ["crypt_wall_e"], WALL],
		["half walls a, b", ["crypt_half_a@-1,0,0", "crypt_half_b@1,0,0"], WALL],
		["wall a, back", ["crypt_wall_a"], WALL_BACK],
		["wall b, back", ["crypt_wall_b"], WALL_BACK],
		["doorway", ["crypt_doorway"], WALL],
	],
	"niches":
	[
		["niche a, front", ["crypt_niche_a"], NICHE],
		["niche b, front", ["crypt_niche_b"], NICHE],
		["niche c, front", ["crypt_niche_c"], NICHE],
		["niche a, back", ["crypt_niche_a"], NICHE_BACK],
		["niche b, back", ["crypt_niche_b"], NICHE_BACK],
		["niche c, back", ["crypt_niche_c"], NICHE_BACK],
	],
	"stone":
	[
		["floor a", ["crypt_floor_a"], FLOOR],
		["floor b", ["crypt_floor_b"], FLOOR],
		["floor c", ["crypt_floor_c"], FLOOR],
		["pillar a", ["crypt_pillar_a"], PILLAR],
		["pillar b", ["crypt_pillar_b"], PILLAR],
		[
			"stairs and ledges",
			["crypt_stairs@0,0,1", "crypt_ledge_a@-4,0,0", "crypt_ledge_b@4,0,0"],
			[Vector3(3.6, 2.6, 6.2), Vector3(0.4, 0.4, 0)]
		],
	],
	"clutter":
	[
		["barrel a", ["crypt_barrel_a"], PROP],
		["barrel b", ["crypt_barrel_b"], PROP],
		["brazier", ["crypt_brazier_a", "crypt_flame@0,0.93,0"], [Vector3(0.8, 1.55, 2.0), Vector3(0, 0.72, 0)]],
		["crate a", ["crypt_crate_a"], PROP],
		["crate b", ["crypt_crate_b"], PROP],
		["crate c", ["crypt_crate_c"], PROP],
		["crate d", ["crypt_crate_d"], PROP],
		["brazier b", ["crypt_brazier_b"], PROP],
		["barrel c", ["crypt_barrel_c"], PROP],
	],
	"hall":
	[
		[
			"ceiling, ribs, corbel, from a hall's floor",
			[
				"crypt_ceiling_a@-2,5.45,0",
				"crypt_ceiling_b@2,5.45,0,180",
				"crypt_ceiling_c@-2,5.45,-4,180",
				"crypt_ceiling_d@2,5.45,-4",
				"crypt_rib_a@0,5.05,0,90",
				"crypt_rib_b@0,5.05,-4,90",
				"crypt_corbel_a@-2,4,-6.55",
				"crypt_corbel_b@2,4,-6.55",
				"crypt_wall_a@-2,0,-6.25",
				"crypt_wall_c@2,0,-6.25",
				"crypt_pillar_round@0,0,-2",
			],
			[Vector3(0.9, 1.6, 4.0), Vector3(0, 3.4, -3)]
		],
		["ceiling c, from below", ["crypt_ceiling_c"], [Vector3(0.4, -4.4, 1.0), Vector3(0, 0, 0)]],
		["corbel a, from below", ["crypt_corbel_a"], [Vector3(0.8, -1.2, 5.0), Vector3(0, 0.7, 0.8)]],
		[
			"pillars round, banded, broken",
			["crypt_pillar_round@-2,0,0", "crypt_pillar_banded", "crypt_pillar_broken@2,0,0"],
			[Vector3(0.6, 1.8, 7.4), Vector3(0, 2.4, 0)]
		],
		[
			"piers a, b, buttresses a, b",
			["crypt_pier_a@-2.6,0,0", "crypt_pier_b@-1,0,0,90", "crypt_buttress_a@0.7,0,0", "crypt_buttress_b@2.7,0,0"],
			[Vector3(0.6, 1.8, 6.4), Vector3(0, 1.9, 0)]
		],
		["door", ["crypt_doorway", "crypt_door"], WALL],
		[
			"keg, tun, tub",
			["crypt_keg@-1.2,0,0", "crypt_tun", "crypt_tub@1.5,0,0"],
			[Vector3(0.6, 1.8, 3.3), Vector3(0.1, 0.45, 0)]
		],
		["chest, case", ["crypt_chest@-0.5,0,0", "crypt_case@0.8,0,0,20"], PAIR],
		[
			"candles a, b",
			["crypt_candles_a", "crypt_candles_b@0.5,0,0"],
			[Vector3(0.3, 0.6, 0.9), Vector3(0.15, 0.1, 0)]
		],
		["sill, half floor", ["crypt_floor_a@-1,0,0", "crypt_floor_half@2,0,0", "crypt_sill@3,0,0,90"], FLOOR],
	],
	"leftovers":
	[
		["weapon rack", ["crypt_weapon_rack"], [Vector3(0.9, 1.5, 2.2), Vector3(0, 0.8, 0)]],
		["weapon rack, front", ["crypt_weapon_rack"], [Vector3(0, 1.1, 2.4), Vector3(0, 0.8, 0)]],
		["weapon rack, back", ["crypt_weapon_rack"], [Vector3(-1.2, 1.6, -2.0), Vector3(0, 0.8, 0)]],
		["bottle", ["crypt_bottle"], [Vector3(0.12, 0.3, 0.5), Vector3(0, 0.13, 0)]],
		["bottle, back", ["crypt_bottle"], [Vector3(-0.2, 0.3, -0.48), Vector3(0, 0.13, 0)]],
		["bottle by a crate", ["crypt_crate_a", "crypt_bottle@0,0.97,0"], PROP],
	],
	"set":
	[
		["wall a", ["crypt_wall_a"], WALL],
		["wall b", ["crypt_wall_b"], WALL],
		["wall c", ["crypt_wall_c"], WALL],
		["wall d", ["crypt_wall_d"], WALL],
		["wall e", ["crypt_wall_e"], WALL],
		["niche a", ["crypt_niche_a"], WALL],
		["niche b", ["crypt_niche_b"], WALL],
		["niche c", ["crypt_niche_c"], WALL],
		["doorway", ["crypt_doorway"], WALL],
		["half walls a, b", ["crypt_half_a@-1.3,0,0", "crypt_half_b@1.3,0,0"], WALL],
		["pillars a, b", ["crypt_pillar_a@-1,0,0", "crypt_pillar_b@1,0,0"], PILLAR],
		[
			"stairs and ledges a, b",
			["crypt_stairs@0,0,1", "crypt_ledge_a@-4,0,0", "crypt_ledge_b@4,0,0"],
			[Vector3(3.6, 2.6, 6.2), Vector3(0.4, 0.4, 0)]
		],
		["floor a", ["crypt_floor_a"], FLOOR],
		["floor b", ["crypt_floor_b"], FLOOR],
		["floor c", ["crypt_floor_c"], FLOOR],
		["floor d", ["crypt_floor_d"], FLOOR],
		[
			"barrels a, b, c",
			["crypt_barrel_a@-1.05,0,0", "crypt_barrel_b", "crypt_barrel_c@1.05,0,0"],
			[Vector3(0.6, 1.8, 3.3), Vector3(0, 0.45, 0)]
		],
		["crates a, b", ["crypt_crate_a@-0.65,0,0", "crypt_crate_b@0.65,0,0"], PAIR],
		["crates c, d", ["crypt_crate_c@-0.65,0,0", "crypt_crate_d@0.65,0,0"], PAIR],
		[
			"braziers a, b and flame",
			["crypt_brazier_a@-0.6,0,0", "crypt_flame@-0.6,0.93,0", "crypt_brazier_b@0.6,0,0,40"],
			[Vector3(0.6, 1.7, 2.6), Vector3(0, 0.72, 0)]
		],
		[
			"sword, torch flame",
			["crypt_sword@-0.2,0,0", "crypt_flame_torch@0.25,0.3,0"],
			[Vector3(0.3, 0.9, 1.5), Vector3(0, 0.45, 0)]
		],
	],
}
# Rooms from the player's camera: [scene, [player position, heading in degrees, pitch in radians]...]. A shot of two
# points is a free camera instead: [camera position, look-at]
const ROOMS := {
	"crypt":
	[
		"res://scenes/world/crypt/CryptRoom.tscn",
		[Vector3(-0.9, 0.95, 0.6), 0.0, 0.05],
		[Vector3(-1.8, 0.95, -1.5), 180.0, 0.0],
		[Vector3(1.6, 0.95, 0.2), -72.0, 0.0],
		[Vector3(0.6, 0.95, 1.0), 68.0, 0.0],
		[Vector3(-2.9, 0.95, 0.9), 90.0, 0.0],
		[Vector3(0.6, 1.95, 7.9), 172.0, 0.0],
		[Vector3(0.5, 1.95, 7.6), -10.0, -0.12],
	],
	"level1":
	[
		"res://scenes/world/Level1.tscn",
		[Vector3(-3.0, 0.95, 1.0), -90.0, 0.0],  # start room, towards Corridor A
		[Vector3(3.0, 0.95, 1.5), 60.0, 0.0],  # start room, the north-west corner
		[Vector3(7.5, 0.95, 0.0), -90.0, 0.0],  # Corridor A
		[Vector3(8.5, 0.95, -6.0), 0.0, 0.0],  # side passage, into the side room
		[Vector3(8.5, 0.95, -18.0), 0.0, 0.0],  # side room, towards the potion
		[Vector3(4.0, 0.95, -26.0), 215.0, 0.0],  # side room, looking back
		[Vector3(17.5, 0.95, 0.5), -80.0, 0.0],  # central room from Corridor A
		[Vector3(29.5, 0.95, 5.5), 50.0, 0.0],  # central room, the far corner
		[Vector3(24.0, 0.95, 9.0), 180.0, 0.0],  # Corridor B
		[Vector3(24.0, 0.95, 20.0), 180.0, 0.0],  # exit room, towards the doorway
		[Vector3(21.0, 0.95, 27.0), -40.0, 0.0],  # exit room, looking back
		[Vector3(22.0, 0.95, 3.0), -45.0, 0.6],  # central room, looking up
		[Vector3(0.0, 0.95, 3.0), 0.0, 0.6],  # start room, looking up
	],
	"leftovers":
	[
		"res://scenes/world/Level1.tscn",
		[Vector3(26.9, 0.95, 23.0), -90.0, -0.1],  # exit room, at the weapon rack
		[Vector3(23.0, 0.95, 26.5), -65.0, 0.0],  # exit room, the rack from across the room
		[Vector3(7.7, 0.95, -27.5), 0.0, -0.15],  # side room, at the potion
		[Vector3(8.5, 0.95, -18.0), 0.0, 0.0],  # side room, towards the potion
		[Vector3(27.6, 1.5, 23.2), Vector3(29.4, 0.8, 24.0)],  # the rack, close
		[Vector3(8.95, 1.45, -28.35), Vector3(8.5, 1.13, -29.21)],  # the potion, close
	],
}

var _env: Environment
var _sun: DirectionalLight3D
var _dir := "res://assets/meshes"


func _ready() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	GLTFDocument.register_gltf_document_extension(preload("res://addons/stylized_materials/no_specular_gltf.gd").new())
	var args := {}
	var argv := OS.get_cmdline_user_args()
	for i in range(0, argv.size() - 1, 2):
		args[argv[i].trim_prefix("--")] = argv[i + 1]
	_dir = args.get("dir", _dir)
	if args.has("time"):
		await _time(args["time"])
	elif args.has("room"):
		await _room(ROOMS[args["room"]], args["out"])
	else:
		await _sheet(SHEETS[args["sheet"]], args["out"])
	get_tree().quit()


func _sheet(cells: Array, out: String) -> void:
	var level: Node = load("res://scenes/world/Level1.tscn").instantiate()
	_env = (level.get_node("WorldEnvironment") as WorldEnvironment).environment
	_sun = (level.get_node("DirectionalLight3D") as DirectionalLight3D).duplicate()
	level.free()
	var sheet := Image.create(CELL.x * 3, CELL.y * ceili(cells.size() / 3.0), false, Image.FORMAT_RGB8)
	var views: Array[SubViewport] = []
	for cell: Array in cells:
		views.append(_cell(cell))
	for i in 6:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	for i in views.size():
		var img := views[i].get_texture().get_image()
		img.convert(Image.FORMAT_RGB8)
		sheet.blit_rect(img, Rect2i(Vector2i.ZERO, CELL), Vector2i(i % 3, floori(i / 3.0)) * CELL)
	_sun.free()
	sheet.save_png(out)
	print("SAVED ", out)


func _room(room: Array, out: String) -> void:
	var view := SubViewport.new()
	view.size = FRAME
	view.own_world_3d = true
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(view)
	var scene: Node = (load(room[0]) as PackedScene).instantiate()
	view.add_child(scene)
	(scene.get_node("CanvasLayer") as CanvasLayer).visible = false
	for enemy in get_tree().get_nodes_in_group("enemy"):
		(enemy as Node).set_physics_process(false)
	var player: CharacterBody3D = scene.get_node("Player")
	for i in range(1, room.size()):
		var shot: Array = room[i]
		if shot.size() == 2:
			var cam := Camera3D.new()
			cam.fov = 50
			view.add_child(cam)
			cam.look_at_from_position(shot[0], shot[1])
			cam.make_current()
			player.visible = false
			await _save_frame(view, out, i)
			continue
		player.global_position = shot[0]
		player.velocity = Vector3.ZERO
		player.apply_view_state(
			{"facing": deg_to_rad(shot[1]), "camera_yaw": deg_to_rad(shot[1]), "camera_pitch": shot[2]}
		)
		for frame in 90:
			await get_tree().physics_frame
		await _save_frame(view, out, i)


func _save_frame(view: SubViewport, out: String, i: int) -> void:
	for frame in 3:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var img := view.get_texture().get_image()
	img.convert(Image.FORMAT_RGB8)
	var path := "%s_%d.png" % [out.trim_suffix(".png"), i]
	img.save_png(path)
	print("SAVED ", path)


func _time(path: String) -> void:
	var view := SubViewport.new()
	view.size = FRAME
	view.own_world_3d = true
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	# Only the root viewport takes this from the project settings, and the time should be the game's
	view.use_occlusion_culling = ProjectSettings.get_setting("rendering/occlusion_culling/use_occlusion_culling")
	add_child(view)
	var scene: Node = (load(path) as PackedScene).instantiate()
	view.add_child(scene)
	for enemy in get_tree().get_nodes_in_group("enemy"):
		(enemy as Node).set_physics_process(false)
	var player: CharacterBody3D = scene.get_node("Player")
	for heading: float in [0.0, 90.0, 180.0, 270.0]:
		var yaw := deg_to_rad(heading)
		player.apply_view_state({"facing": yaw, "camera_yaw": yaw, "camera_pitch": -0.1})
		for i in 120:
			await get_tree().process_frame
		var ms: Array[float] = []
		for i in 400:
			var from := Time.get_ticks_usec()
			await get_tree().process_frame
			ms.append((Time.get_ticks_usec() - from) / 1000.0)
		ms.sort()
		var draws := view.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME)
		var tris := view.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME)
		print(
			(
				"TIME %s heading %3d: median %.2f ms, 95%% %.2f ms, %d draws, %d triangles"
				% [path.get_file(), heading, ms[200], ms[380], draws, tris]
			)
		)


func _cell(cell: Array) -> SubViewport:
	var view := SubViewport.new()
	view.size = CELL
	view.own_world_3d = true
	view.msaa_3d = Viewport.MSAA_4X
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(view)
	var world := WorldEnvironment.new()
	world.environment = _env
	view.add_child(world)
	view.add_child(_sun.duplicate())
	var from: Vector3 = cell[2][0]
	var at: Vector3 = cell[2][1]
	var torch := OmniLight3D.new()  # Level 1's torch, between the camera and the subject, to the left
	torch.light_color = Color(1, 0.7, 0.4)
	torch.light_energy = 1.6
	torch.omni_range = 7.0
	torch.omni_attenuation = 1.6
	var side := (at - from).cross(Vector3.UP).normalized()
	torch.position = at + (from - at) * 0.45 - side * from.distance_to(at) * 0.45 + Vector3.UP * 0.8
	view.add_child(torch)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(30, 30)
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color("4d4740")
	mat.metallic_specular = 0.0
	mat.roughness = 1.0
	plane.material = mat
	ground.mesh = plane
	ground.position.y = -0.17 if (cell[1] as Array).any(func(r: String) -> bool: return "floor" in r) else 0.0
	view.add_child(ground)
	for ref: String in cell[1]:
		_place(view, ref, torch)
	var cam := Camera3D.new()
	cam.fov = 50
	view.add_child(cam)
	cam.look_at_from_position(from, at)
	var label := Label.new()
	label.text = cell[0]
	label.position = Vector2(12, 6)
	label.add_theme_font_size_override("font_size", 24)
	view.add_child(label)
	return view


func _place(view: SubViewport, ref: String, torch: OmniLight3D) -> void:
	var bits := ref.split("@")
	var node := _load_glb(_dir.path_join(bits[0] + ".glb"))
	view.add_child(node)
	if bits.size() > 1:
		var n := bits[1].split_floats(",")
		node.position = Vector3(n[0], n[1], n[2])
		node.rotation_degrees.y = n[3] if n.size() > 3 else 0.0
	if bits[0].begins_with("crypt_flame"):
		for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
			var fire: StandardMaterial3D = mesh.get_active_material(0).duplicate()
			fire.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			mesh.material_override = fire
		var glow := torch.duplicate() as OmniLight3D
		glow.position = node.position + Vector3.UP * 0.45
		view.add_child(glow)


func _load_glb(path: String) -> Node3D:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	doc.append_from_file(ProjectSettings.globalize_path(path) if path.begins_with("res://") else path, state)
	return doc.generate_scene(state) as Node3D
