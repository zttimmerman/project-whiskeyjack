extends MeshInstance3D

## One glint at his hand when a heavy's charge is full (design bible §3): the only cue besides his pose.

const SHADER := preload("res://scripts/combat/charge_glint.gdshader")
const SECONDS := 0.3
const PEAK := 0.07  # seconds until it's biggest
const SIZE := 0.8  # metres, point to point
const WARM_FRAMES := 4

var _tween: Tween
var _material := ShaderMaterial.new()


func _ready() -> void:
	top_level = true
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE * SIZE
	mesh = quad
	_material.shader = SHADER
	material_override = _material
	_set_strength(0.0)
	# Drawn unseen as the level opens: a shader's first draw freezes the game for about 0.1 s
	global_position = get_parent().global_position
	for _i in WARM_FRAMES:
		await get_tree().process_frame
	visible = is_shining()


func shine(at: Vector3) -> void:
	global_position = at
	visible = true
	if _tween:
		_tween.kill()
	_tween = create_tween()
	_tween.tween_method(_set_strength, 0.2, 1.0, PEAK)
	_tween.tween_method(_set_strength, 1.0, 0.0, SECONDS - PEAK)
	_tween.tween_callback(hide)


func is_shining() -> bool:
	return _tween != null and _tween.is_running()


func _set_strength(strength: float) -> void:
	_material.set_shader_parameter(&"strength", strength)
