extends RefCounted

## The flash on whoever is hit (design bible §3): a flat pale layer over every mesh of theirs, held, then faded, in
## SECONDS on the clock, because the hit-stop freezes game time. It is drawn as each instance's material_overlay, so it
## fits any material (the levies' shared one, the hero's joined gear, a held weapon) and changes none of them.

const SHADER := preload("res://scripts/combat/hit_flash.gdshader")
const SECONDS := 0.1  # 0.08-0.12
const HOLD_SECONDS := 0.06
const COLOR := Color("#ffe9c4")  # a warm white: Old Bone would vanish on a skeleton
const STRENGTH := 0.5
const WARM_FRAMES := 4
const META := &"hit_flash"


static func flash(target: Node) -> void:
	if target.has_meta(META):
		(target.get_meta(META) as Tween).kill()
	var layer := _layer(STRENGTH)
	var meshes := _lay(target, layer)
	# Runs on through a pause too: a menu opened on the blow would copy him mid-flash
	var tween := target.create_tween().set_ignore_time_scale(true).set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	target.set_meta(META, tween)
	tween.tween_interval(HOLD_SECONDS)
	tween.tween_property(layer, "shader_parameter/strength", 0.0, SECONDS - HOLD_SECONDS)
	tween.tween_callback(_clear.bind(meshes, layer))
	if EventLog.enabled:
		EventLog.log_event("hit_flash", {"target": EventLog.label(target)})


## Lays the flash unseen for a few frames, so its shader is compiled as the level opens: the first draw takes about
## 0.1 s, which would freeze the first hit. `target` has to be on screen
static func warm_up(target: Node) -> void:
	var layer := _layer(0.0)
	var meshes := _lay(target, layer)
	var tree := target.get_tree()
	for _i in WARM_FRAMES:  # not seconds: the first frame of a level can take longer than any flash
		await tree.process_frame
	_clear(meshes, layer)


static func _layer(strength: float) -> ShaderMaterial:
	var layer := ShaderMaterial.new()
	layer.shader = SHADER
	layer.set_shader_parameter(&"color", COLOR)
	layer.set_shader_parameter(&"strength", strength)
	return layer


static func _lay(target: Node, layer: Material) -> Array[Node]:
	var meshes: Array[Node] = target.find_children("*", "MeshInstance3D", true, false)
	for mesh: MeshInstance3D in meshes:
		mesh.material_overlay = layer
	return meshes


static func _clear(meshes: Array, layer: Material) -> void:
	for mesh: Variant in meshes:
		if is_instance_valid(mesh) and mesh.material_overlay == layer:
			mesh.material_overlay = null
