extends RefCounted

## What flies off a blow (design bible §3): blood from the living, bone chips and dust from the dead, and from a block
## what stopped it, sparks off a blade or splinters off a shield. Short and dark, lit by the room like anything else
## (only sparks light themselves), thrown away from whoever struck.

const Guard := preload("res://scripts/combat/Guard.gd")
const PIECE := preload("res://scripts/combat/hit_burst_piece.tres")
const SPARK := preload("res://scripts/combat/hit_burst_spark.tres")
const PUFF := preload("res://scripts/combat/hit_burst_dust.tres")

const BLOOD := &"blood"
const CHIPS := &"chips"
const DUST := &"dust"
const SPARKS := &"sparks"
const SPLINTERS := &"splinters"
## The name of the part on each emitter
const PART := &"hit_burst"

## Per part: how many a light blade throws, for how long (s), how fast (m/s), how wide (degrees), how hard they fall,
## the size of one (m; the second is its length along its path), and its two colours
const PARTS := {
	BLOOD:
	{
		"amount": 26,
		"seconds": 0.45,
		"speed": [1.2, 4.4],
		"spread": 42.0,
		"fall": 11.0,
		"size": Vector2(0.026, 0.1),
		"colors": [Color("#2a0403"), Color("#640805")]  # Signal Red, dried: warm torchlight brightens it
	},
	CHIPS:
	{
		"amount": 18,
		"seconds": 0.5,
		"speed": [1.5, 4.5],
		"spread": 65.0,
		"fall": 12.0,
		"size": Vector2(0.05, 0.085),
		"colors": [Color("#8f7d5a"), Color("#ccb484")]
	},
	DUST:
	{
		"amount": 6,
		"seconds": 0.5,
		"speed": [0.3, 0.9],
		"spread": 70.0,
		"fall": -0.3,
		"size": Vector2(0.42, 0.42),
		"colors": [Color("#7d7364", 0.4), Color("#b8ac94", 0.55)]
	},
	SPARKS:
	{
		"amount": 10,
		"seconds": 0.22,
		"speed": [0.8, 5.0],
		"spread": 60.0,
		"fall": 9.0,
		"size": Vector2(0.01, 0.09),
		"colors": [Color("#ff8a30"), Color("#ffb050")]
	},
	SPLINTERS:
	{
		"amount": 12,
		"seconds": 0.45,
		"speed": [0.8, 3.6],
		"spread": 55.0,
		"fall": 11.0,
		"size": Vector2(0.018, 0.12),
		"colors": [Color("#4a3220"), Color("#75553a")]
	},
}
const FIST_SHARE := 0.5  # a fist breaks the skin less
const HEAVY_SHARE := 1.8
const HEAVY_SPEED := 1.25
const LIFT := 0.55  # how far up they go for each metre away
const SKIN := 0.25  # metres from his middle to where he's struck
const GUARD_REACH := 0.5  # to his blade or his shield, held up before him
const CHEST := 0.25  # metres above his middle
const HEAD_START := 0.035  # seconds: the pieces are out already while the hit-stop holds the frame
const WARM_FRAMES := 4
const LAMP_LAYER := 1 << 2  # a render layer only these pieces and their lamp are on

static var _meshes: Dictionary[StringName, Mesh] = {}


## What a blow throws off this body, or off the guard that stopped it
static func parts(body: HurtboxComponent.Body, guard: Guard = null) -> Array[StringName]:
	if guard:
		match guard.raised_with():
			Guard.With.SHIELD:
				return [SPLINTERS]
			Guard.With.BLADE:
				return [SPARKS]
		return []
	return [BLOOD] if body == HurtboxComponent.Body.FLESH else [CHIPS, DUST]


static func amount(part: StringName, kind: HitboxComponent.Kind, heavy: bool) -> int:
	var share := HEAVY_SHARE if heavy else 1.0
	if kind == HitboxComponent.Kind.FIST and part != DUST:
		share *= FIST_SHARE
	return roundi(PARTS[part].amount * share)


## Throws them from `struck`, whose `guard` stopped the blow if there is one
static func burst(struck: HurtboxComponent, blow: HitboxComponent, guard: Guard = null) -> void:
	var scene_root := struck.get_tree().current_scene
	if not scene_root:
		return
	var away := _away(struck, blow)
	var at := struck.global_position + Vector3.UP * CHEST - away * (GUARD_REACH if guard else SKIN)
	for part in parts(struck.made_of, guard):
		var emitter := _emitter(part, amount(part, blow.kind, blow.is_heavy))
		# Off a guard they come back at the striker, and off a body they carry on past it
		emitter.direction = (-away if guard else away) + Vector3.UP * LIFT
		if blow.is_heavy:
			emitter.initial_velocity_max *= HEAVY_SPEED
		scene_root.add_child(emitter)
		emitter.global_position = at
		emitter.emitting = true
		emitter.finished.connect(emitter.queue_free)


## Draws one of each too small to see, so their shaders are compiled as the level opens: the first draw takes about
## 0.1 s, which would freeze the first hit. `target` has to be on screen
static func warm_up(target: Node3D) -> void:
	var unseen: Array[CPUParticles3D] = []
	for part: StringName in PARTS:
		var emitter := _emitter(part, 1)
		emitter.one_shot = false  # a level's first frame can outlast the piece, and nothing would be drawn
		emitter.scale_amount_min = 0.001
		emitter.scale_amount_max = 0.001
		target.add_child(emitter)
		emitter.emitting = true
		unseen.append(emitter)
	var tree := target.get_tree()
	for _i in WARM_FRAMES:
		await tree.process_frame
	for emitter: Variant in unseen:
		if is_instance_valid(emitter):
			emitter.queue_free()


# Level, from whoever strikes. An arrow strikes for itself, and a blow from nowhere goes the way he faces
static func _away(struck: HurtboxComponent, blow: HitboxComponent) -> Vector3:
	var striker := blow.get_parent() as Node3D
	var away := struck.global_position - (striker if striker else blow).global_position
	away.y = 0.0
	return away.normalized() if away.length_squared() > 0.0001 else -struck.global_basis.z


static func _emitter(part: StringName, count: int) -> CPUParticles3D:
	var look: Dictionary = PARTS[part]
	var p := CPUParticles3D.new()
	p.set_meta(PART, part)
	p.emitting = false
	p.one_shot = true
	p.explosiveness = 1.0
	p.preprocess = HEAD_START
	p.amount = count
	p.lifetime = look.seconds
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	p.emission_sphere_radius = 0.06
	p.spread = look.spread
	p.initial_velocity_min = look.speed[0]
	p.initial_velocity_max = look.speed[1]
	p.gravity = Vector3.DOWN * look.fall
	p.particle_flag_align_y = part != DUST
	p.scale_amount_min = 0.35
	p.scale_amount_max = 1.0
	p.scale_amount_curve = _curve(part)
	var colors := Gradient.new()
	colors.set_color(0, look.colors[0])
	colors.set_color(1, look.colors[1])
	p.color_initial_ramp = colors
	if part == DUST:
		var fade := Gradient.new()
		fade.set_color(0, Color.WHITE)
		fade.set_color(1, Color(1, 1, 1, 0))
		p.color_ramp = fade
	p.mesh = _mesh(part)
	if part != SPARKS:
		p.layers |= LAMP_LAYER
		p.add_child(_lamp())
	return p


# Too faint to see, and it lights nothing else. The renderer compiles one shader for what a lamp reaches and another for
# what none does: with its own, a hit in the dark uses the one warm_up() compiled by torchlight
static func _lamp() -> OmniLight3D:
	var lamp := OmniLight3D.new()
	lamp.omni_range = 4.0
	lamp.light_energy = 0.001
	lamp.light_cull_mask = LAMP_LAYER
	return lamp


# Whole until near the end, then gone; dust spreads instead
static func _curve(part: StringName) -> Curve:
	var curve := Curve.new()
	if part == DUST:
		curve.add_point(Vector2(0, 0.4))
		curve.add_point(Vector2(1, 1))
	else:
		curve.add_point(Vector2(0, 1))
		curve.add_point(Vector2(0.6, 0.9))
		curve.add_point(Vector2(1, 0))
	return curve


static func _mesh(part: StringName) -> Mesh:
	if _meshes.has(part):
		return _meshes[part]
	var size: Vector2 = PARTS[part].size
	var mesh: PrimitiveMesh
	match part:
		BLOOD:
			var drop := SphereMesh.new()
			drop.radius = size.x / 2.0
			drop.height = size.y
			drop.radial_segments = 5
			drop.rings = 2
			mesh = drop
		DUST:
			var puff := QuadMesh.new()
			puff.size = size
			mesh = puff
		CHIPS:
			var chip := PrismMesh.new()
			chip.left_to_right = 0.2
			chip.size = Vector3(size.x, size.y, size.x * 0.4)
			mesh = chip
		_:
			var sliver := BoxMesh.new()
			sliver.size = Vector3(size.x, size.y, size.x)
			mesh = sliver
	mesh.material = PUFF if part == DUST else SPARK if part == SPARKS else PIECE
	_meshes[part] = mesh
	return mesh
