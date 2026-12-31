extends RefCounted

## The flash on whoever is hit (design bible §3): a flat pale layer over every mesh of theirs, held, then faded, in
## SECONDS on the clock, because the hit-stop freezes game time. It is drawn as each instance's material_overlay, so it
## fits any material (the levies' shared one, the hero's joined gear, a held weapon) and changes none of them.

const SECONDS := 0.1  # 0.08-0.12
const HOLD_SECONDS := 0.06
const COLOR := Color("#ccb484")  # Old Bone (art bible)
const STRENGTH := 0.8
const META := &"hit_flash"


static func flash(target: Node) -> void:
	if target.has_meta(META):
		(target.get_meta(META) as Tween).kill()
	var layer := StandardMaterial3D.new()
	layer.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	layer.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	layer.cull_mode = BaseMaterial3D.CULL_DISABLED
	layer.disable_fog = true
	layer.albedo_color = Color(COLOR, STRENGTH)
	var meshes: Array[Node] = target.find_children("*", "MeshInstance3D", true, false)
	for mesh: MeshInstance3D in meshes:
		mesh.material_overlay = layer
	# Runs on through a pause too: a menu opened on the blow would copy him mid-flash
	var tween := target.create_tween().set_ignore_time_scale(true).set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	target.set_meta(META, tween)
	tween.tween_interval(HOLD_SECONDS)
	tween.tween_property(layer, "albedo_color:a", 0.0, SECONDS - HOLD_SECONDS)
	tween.tween_callback(_clear.bind(meshes, layer))
	if EventLog.enabled:
		EventLog.log_event("hit_flash", {"target": EventLog.label(target)})


static func _clear(meshes: Array[Node], layer: Material) -> void:
	for mesh in meshes:
		if is_instance_valid(mesh) and (mesh as MeshInstance3D).material_overlay == layer:
			(mesh as MeshInstance3D).material_overlay = null
