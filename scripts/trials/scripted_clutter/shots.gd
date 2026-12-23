extends Node

# Photos of the scripted clutter (docs/trials/scripted-clutter.md): a grid of cells, each one asset under Level 1's
# environment and key light plus one torch at Level 1's settings, composed into one PNG. GLBs load at runtime, so
# there's no import between a rebuild and a look. Review tool, not part of the game. Windowed (headless can't render):
#   godot --audio-driver Dummy --path . res://scripts/trials/scripted_clutter/shots.tscn -- \
#       --sheet contact|compare|detail|trial|held --out <png>
# trial: the walkable scene through the player's own camera rig, one large frame over two half-size ones.
# held: the player holding the scripted sword, then the Levy Blade, from the side.

const TRIAL := "res://assets/trials/scripted_clutter/%s.glb"
const SHIPPED := "res://assets/meshes/%s.glb"
const CELL := Vector2i(640, 480)
# [label, [[glb, x offset, turn in degrees, lift], ...], camera position, look-at]; "lay" tips a sword on its side
const CRATE_VIEW := [Vector3(1.15, 1.45, 1.9), Vector3(0, 0.46, 0)]
const WALL_VIEW := [Vector3(1.7, 2.2, 6.2), Vector3(0.05, 2.0, 0)]
const SWORD_VIEW := [Vector3(0, 1.2, 1.12), Vector3(0, 0.95, 0)]
const SHEETS := {
	"contact":
	[
		["crate, seed 11", ["trial:crate_a"], CRATE_VIEW],
		["crate, seed 29", ["trial:crate_b"], CRATE_VIEW],
		["brazier", ["trial:brazier", "trial:brazier_flame"], [Vector3(0.8, 1.55, 2.0), Vector3(0, 0.72, 0)]],
		["wall, seed 8", ["trial:wall_a"], WALL_VIEW],
		["wall, seed 23", ["trial:wall_b"], WALL_VIEW],
		["sword", ["trial:sword"], SWORD_VIEW],
	],
	"compare":
	[
		["scripted crate", ["trial:crate_a"], CRATE_VIEW],
		["scripted wall", ["trial:wall_a"], WALL_VIEW],
		["scripted sword", ["trial:sword"], SWORD_VIEW],
		["KayKit crate", ["shipped:kaykit_dungeon_box_small"], CRATE_VIEW],
		["KayKit wall", ["shipped:kaykit_dungeon_wall"], WALL_VIEW],
		["Tripo Levy Blade", ["shipped:prop_levy_blade"], SWORD_VIEW],
	],
	"detail":
	[
		["crate_a back", ["trial:crate_a"], [Vector3(-1.2, 1.3, -1.6), Vector3(0, 0.46, 0)]],
		["brazier top", ["trial:brazier"], [Vector3(0.5, 1.9, 0.9), Vector3(0, 0.9, 0)]],
		["brazier low", ["trial:brazier"], [Vector3(-0.9, 0.7, 1.5), Vector3(0, 0.6, 0)]],
		["wall_a close", ["trial:wall_a"], [Vector3(0.3, 1.6, 2.6), Vector3(0, 1.5, 0)]],
		["wall_a back", ["trial:wall_a"], [Vector3(-1.6, 1.9, -5.6), Vector3(0, 1.95, 0)]],
		["sword hilt", ["trial:sword"], [Vector3(0.12, 0.98, 0.42), Vector3(0.16, 0.95, 0)]],
	],
}

# The trial scene from the player's camera: [player position, heading in degrees, pitch in radians]
const TRIAL_SCENE := "res://scenes/world/trials/scripted_clutter/ClutterTrial.tscn"
const TRIAL_FRAME := Vector2i(1920, 1080)
const TRIAL_SHOTS := [
	[Vector3(-0.9, 0.95, 0.6), 0.0, 0.05],
	[Vector3(-2.2, 0.95, -0.9), 38.0, -0.12],
	[Vector3(1.4, 0.95, -0.9), -42.0, -0.12],
]

const HELD := [
	"res://scenes/world/trials/scripted_clutter/HeldTrialSword.tscn", "res://scenes/props/HeldLevyBlade.tscn"
]

var _env: Environment
var _sun: DirectionalLight3D


func _ready() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	GLTFDocument.register_gltf_document_extension(preload("res://addons/stylized_materials/no_specular_gltf.gd").new())
	var args := {}
	var argv := OS.get_cmdline_user_args()
	for i in range(0, argv.size() - 1, 2):
		args[argv[i].trim_prefix("--")] = argv[i + 1]
	if args["sheet"] == "held":
		await _held(args["out"])
		get_tree().quit()
		return
	if args["sheet"] == "trial":
		await _trial(args["out"])
		get_tree().quit()
		return
	var level: Node = load("res://scenes/world/Level1.tscn").instantiate()
	_env = (level.get_node("WorldEnvironment") as WorldEnvironment).environment
	_sun = (level.get_node("DirectionalLight3D") as DirectionalLight3D).duplicate()
	level.free()
	var cells: Array = SHEETS[args["sheet"]]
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
	sheet.save_png(args["out"])
	print("SAVED ", args["out"])
	_sun.free()
	get_tree().quit()


func _trial(out: String) -> void:
	var view := SubViewport.new()
	view.size = TRIAL_FRAME
	view.own_world_3d = true
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(view)
	var scene: Node = (load(TRIAL_SCENE) as PackedScene).instantiate()
	view.add_child(scene)
	(scene.get_node("CanvasLayer") as CanvasLayer).visible = false
	var player: CharacterBody3D = scene.get_node("Player")
	var half := Vector2i(960, 540)
	var sheet := Image.create(TRIAL_FRAME.x, TRIAL_FRAME.y + half.y, false, Image.FORMAT_RGB8)
	for i in TRIAL_SHOTS.size():
		var shot: Array = TRIAL_SHOTS[i]
		player.global_position = shot[0]
		player.apply_view_state(
			{"facing": deg_to_rad(shot[1]), "camera_yaw": deg_to_rad(shot[1]), "camera_pitch": shot[2]}
		)
		for frame in 90:
			await get_tree().physics_frame
		await RenderingServer.frame_post_draw
		var img := view.get_texture().get_image()
		img.convert(Image.FORMAT_RGB8)
		if i > 0:
			img.resize(half.x, half.y, Image.INTERPOLATE_LANCZOS)
		var at := Vector2i.ZERO if i == 0 else Vector2i((i - 1) * half.x, TRIAL_FRAME.y)
		sheet.blit_rect(img, Rect2i(Vector2i.ZERO, img.get_size()), at)
	sheet.save_png(out)
	print("SAVED ", out)


func _held(out: String) -> void:
	var sheet := Image.create(CELL.x * 4, CELL.y, false, Image.FORMAT_RGB8)
	for i in HELD.size():
		var view := SubViewport.new()
		view.size = CELL
		view.own_world_3d = true
		view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		add_child(view)
		var scene: Node = (load(TRIAL_SCENE) as PackedScene).instantiate()
		scene.get_node("Player").set("held_props", {"hand_r": load(HELD[i])})
		view.add_child(scene)
		(scene.get_node("CanvasLayer") as CanvasLayer).visible = false
		var cam := Camera3D.new()
		cam.fov = 40
		view.add_child(cam)
		cam.make_current()
		var hand: Node3D = scene.get_node("Player").find_children("Socket_hand_r", "BoneAttachment3D", true, false)[0]
		for from: Vector3 in [Vector3(1.6, 0.5, -0.6), Vector3(0.35, 0.25, -0.75)]:
			for frame in 40:
				await get_tree().physics_frame
			cam.look_at_from_position(hand.global_position + from, hand.global_position)
			await get_tree().process_frame
			await RenderingServer.frame_post_draw
			var img := view.get_texture().get_image()
			img.convert(Image.FORMAT_RGB8)
			var column := i * 2 + (0 if from.x > 1.0 else 1)
			sheet.blit_rect(img, Rect2i(Vector2i.ZERO, CELL), Vector2i(column * CELL.x, 0))
		view.queue_free()
	sheet.save_png(out)
	print("SAVED ", out)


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
	var floor_mesh := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(30, 30)
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color("4d4740")
	mat.metallic_specular = 0.0
	mat.roughness = 1.0
	plane.material = mat
	floor_mesh.mesh = plane
	view.add_child(floor_mesh)
	for ref: String in cell[1]:
		var bits := ref.split(":")
		var node := _load_glb((TRIAL if bits[0] == "trial" else SHIPPED) % bits[1])
		view.add_child(node)
		if bits[1] in ["sword", "prop_levy_blade"]:  # lying level at chest height, point to the left
			node.transform = Transform3D(
				Basis(Vector3(0, 0, 1), PI / 2).rotated(Vector3.RIGHT, -0.22), Vector3(0.45, 0.95, 0)
			)
		elif bits[1] == "brazier_flame":
			node.position.y = 0.93
			for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
				var fire: StandardMaterial3D = mesh.get_active_material(0).duplicate()
				fire.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
				mesh.material_override = fire
			var glow := torch.duplicate() as OmniLight3D
			glow.position = Vector3(0, 1.35, 0)
			view.add_child(glow)
	var cam := Camera3D.new()
	cam.fov = 45
	view.add_child(cam)
	cam.look_at_from_position(from, at)
	var label := Label.new()
	label.text = cell[0]
	label.position = Vector2(12, 6)
	label.add_theme_font_size_override("font_size", 24)
	view.add_child(label)
	return view


func _load_glb(path: String) -> Node3D:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	doc.append_from_file(ProjectSettings.globalize_path(path), state)
	return doc.generate_scene(state) as Node3D
