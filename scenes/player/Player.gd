extends CharacterBody3D

signal died
signal inventory_toggled

const HeldProps := preload("res://scripts/combat/HeldProps.gd")
const WorldRay := preload("res://scripts/combat/WorldRay.gd")
const InteractFinder := preload("res://scripts/interaction/InteractFinder.gd")
const HitSounds := preload("res://scripts/combat/HitSounds.gd")
const HeroVoice := preload("res://scripts/combat/HeroVoice.gd")
const HitBurst := preload("res://scripts/combat/HitBurst.gd")
const HitFlash := preload("res://scripts/combat/HitFlash.gd")
const FlinchPose := preload("res://scripts/combat/FlinchPose.gd")
const ChargeGlint := preload("res://scripts/combat/ChargeGlint.gd")
const Guard := preload("res://scripts/combat/Guard.gd")
## A hit holds his feet and his next attack this long, at most this often, so he can't be stun-locked (§3). It cuts a
## light attack short while its blow hasn't landed; a roll goes on, and he can always dodge
const FLINCH_TIME := 0.2
const FLINCH_INTERVAL := 1.0
## The heavy charges while its key is held (§3), or the light's: a click is a light blow, begun on the press, and a
## button still down this long after turns the wind-up into the charge, before the soonest light lands (0.16 s)
const HOLD_TIME := 0.15
## A charge is full this long after the press, and does no more after that
const CHARGE_TIME := 1.0
## His arm goes up at the clip's own speed, all but the last of it, which he draws out until the charge is full
const CHARGE_DRAW := 2.0 / 30.0
## What a heavy does, times his attack: let go at once, and at full charge
const HEAVY_DAMAGE := Vector2(1.75, 3.0)
const HOOK_DAMAGE := Vector2(2.0, 3.4)
## The light combo's clips, and the heavy's
const LIGHT_CLIPS: Array[String] = ["attack_cut_1", "attack_cut_2", "attack_cut_3"]
const HEAVY_CLIP := "attack_cleave"
const HOOK_CLIP := "attack_hook"
const SWING_SOUND_LEAD := 0.06  # every swing is loudest this long in (peak_at in scripts/audio/sounds.json)
const SIGHT_HEIGHT := 0.8  # lock-on sight runs between both bodies at this height, as EventLog.line_of_sight
const CHARACTER_LIGHT_LAYER := 2  # render layer of CameraRig/FillLight's cull mask (value 2 = layer 2)

@export var stats: CharacterStats
## Bone names for this model's rig; the only place socket bones are named
@export var socket_map: SocketMap
@export var inventory: Inventory
@export var move_speed: float = 5.0
@export var dodge_speed: float = 8.4  # 4.2 m over the dodge, as before
@export var dodge_duration: float = 0.5  # fits the roll clip's core at 1.8x
@export var dodge_iframe_time: float = 0.30  # i-frames cover only the roll's start: late dodges get hit
@export var dodge_recovery: float = 0.15  # after the roll, before the next dodge or attack
@export var gravity: float = 20.0
@export var camera_sensitivity: float = 0.003  # radians per pixel (mouse)
@export var camera_pad_speed: float = 2.0  # radians per second (keys/gamepad)
@export var camera_pitch_min: float = -0.4  # ~-23 degrees
@export var camera_pitch_max: float = 0.8  # ~46 degrees
@export var lock_on_range: float = 15.0
@export var lock_lost_sight_time: float = 1.0  # hidden by world geometry this long, the lock ends (user, 2026-10-01)
@export var lock_on_pitch: float = -0.2  # the arm's tilt locked on a target level with him (as free look starts)
## Interact reaches this far, from his middle to a thing's surface. Reach and angle were measured on 59 walks at an
## NPC (backlog: talk-and-dialogue): they take in 82% of the moments she's on screen nearby and none when she isn't
@export var interact_reach: float = 2.2
@export var interact_angle_deg: float = 60.0  # to each side of where the camera or the body faces
@export var combo_window: float = 0.6  # seconds before light combo resets
# How long each hitbox is open, from its clip's contact mark (seconds)
@export var attack_active_time: float = 0.1
@export var heavy_active_time: float = 0.15
@export var fist_active_time: float = 0.17
@export var fist_reach: float = 0.8  # a punch's hitbox goes no further out than this: the hook lunges past a blade
## Forward lunge toward a locked target on each swing, done by the time the blow lands (§3: 0.3-0.5 m)
@export var attack_lunge_distance: float = 0.4

# The camera (scenes/player/CameraRig.gd): top level on the head-height pivot, turned to the heading only
@onready var camera_rig: Node3D = $CameraRig
@onready var hurtbox: HurtboxComponent = $HurtboxComponent
@onready var hitbox: HitboxComponent = $HitboxComponent
@onready var fist_hitbox: HitboxComponent = $FistHitbox
@onready var _sfx_swing: AudioStreamPlayer3D = $SFXSwing
@onready var _sfx_footstep: AudioStreamPlayer3D = $SFXFootstep
@onready var voice: HeroVoice = $Voice
# The model may have no clips yet (animation comes from the shared library)
@onready var _anim_player: AnimationPlayer = get_node_or_null("PlayerModel/AnimationPlayer")

## What he holds, by socket, e.g. {"hand_r": PackedScene}: his weapon and off-hand slots decide it (show_gear)
var held_props: Dictionary = {}

var _is_dodging: bool = false
var _dodge_timer: float = 0.0
var _dodge_dir: Vector3 = Vector3.FORWARD
var _dodge_elapsed: float = 0.0
var _recovery_timer: float = 0.0

## Shines once when a charge is full
var charge_glint: ChargeGlint = null
var guard: Guard = null

var _flinch_timer: float = 0.0
var _flinch_wait: float = 0.0  # until a hit may make him flinch again
var _flinch_pose: FlinchPose = null
var _waiting_attack: StringName = &""  # pressed during a flinch: it comes as the flinch ends

var _lock_on_target: Node3D = null
var _lock_on_candidates: Array[Node3D] = []
var _lock_on_index: int = 0
var _lock_hidden_time: float = 0.0
var _interact_finder := InteractFinder.new()
var _interact_target: Node3D = null
var _sight_query := WorldRay.make_query()

# Stored separately so lock-on can drive them independently of input
var _cam_yaw: float = 0.0
var _cam_pitch: float = -0.2

var _combo_index: int = 0
var _combo_timer: float = 0.0
var _attack_timer: float = 0.0  # until this attack's hitbox closes; until then no other attack or dodge starts
var _attack_elapsed: float = 0.0  # seconds into the attack's clip, or since the press while he charges
var _held_action: StringName = &""  # the attack button that began this attack, while it hasn't been let go
var _charging: bool = false
var _charge_from: float = 0.0  # how long the button was down before the charge began
var _charge_mark: float = 0.0  # the clip's raised pose
var _charge_damage := Vector2.ZERO
var _contact_time: float = 0.0  # the attack clip's contact mark, seconds after the press
var _blow_landed: bool = false
var _blow: HitboxComponent = null  # this attack's hitbox, while it waits to open or is open
var _fist_socket: String = ""  # the hand a punch comes from
var _swing_sound_due: bool = false
# The swing (its attack clip) locks movement; a lunge toward a locked target runs until its blow lands
var _swing_timer: float = 0.0
var _lunge_timer: float = 0.0
var _lunge_velocity: Vector3 = Vector3.ZERO

const FOOTSTEP_INTERVAL: float = 0.4
var _footstep_timer: float = 0.0

var _playing_oneshot: bool = false  # True while a non-looping anim plays


func _ready() -> void:
	add_to_group("player")
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	_cam_yaw = rotation.y
	_cam_pitch = 0.0
	camera_rig.update_view(0.0, _cam_yaw, _cam_pitch, null)
	if stats:
		stats.died.connect(die)
	for blow: HitboxComponent in [hitbox, fist_hitbox]:
		if is_instance_valid(blow):
			blow.hit.connect(_on_hitbox_hit.bind(blow))
	if is_instance_valid(hurtbox):
		hurtbox.hurt.connect(_on_hurt)
	HitFlash.warm_up(self)
	HitBurst.warm_up(self)
	charge_glint = ChargeGlint.new()
	add_child(charge_glint)
	guard = Guard.new()
	add_child(guard)
	guard.setup($PlayerModel, _anim_player)
	hurtbox.guard = guard
	for skeleton in $PlayerModel.find_children("*", "Skeleton3D", true, false):
		_flinch_pose = FlinchPose.new()
		skeleton.add_child(_flinch_pose)
		break
	if _anim_player:
		_anim_player.animation_finished.connect(_on_animation_finished)
		_play_anim("idle")
	_populate_starting_items()
	if inventory:
		inventory.equipment_changed.connect(func(_slot: String, _item: Item) -> void: show_gear())
	show_gear()


## Puts what his slots hold on his model and in his hands. A loaded save fills them without a signal
func show_gear() -> void:
	if inventory and $PlayerModel.has_method("wear"):
		$PlayerModel.wear(inventory.get_gear())
	if inventory:
		held_props = inventory.get_held()
	HeldProps.clear($PlayerModel)
	HeldProps.attach($PlayerModel, socket_map, held_props, name)
	# CameraRig/FillLight only lights render layer CHARACTER_LIGHT_LAYER, so it separates the player
	# from dark interiors without lighting walls or enemies
	for mesh in $PlayerModel.find_children("*", "VisualInstance3D", true, false):
		(mesh as VisualInstance3D).layers |= 1 << (CHARACTER_LIGHT_LAYER - 1)


func _populate_starting_items() -> void:
	if not inventory or not inventory.items.is_empty():
		return
	var sword: Item = load("res://data/items/sword_iron.tres")
	var potion: Item = load("res://data/items/potion_health.tres")
	if sword:
		inventory.add_item(sword)
	if potion:
		inventory.add_item(potion)
	inventory.arm(stats)
	inventory.dress(stats)
	for spare: String in ["tunic_wool", "low_boots"]:
		inventory.add_item(load("res://data/items/%s.tres" % spare))


func _input(event: InputEvent) -> void:
	# Mouse look — only when not locked on. In screen pixels: the window's scaling would slow it on a big window
	if event is InputEventMouseMotion and not _lock_on_target:
		_cam_yaw -= event.screen_relative.x * camera_sensitivity
		_cam_pitch -= event.screen_relative.y * camera_sensitivity
		_cam_pitch = clamp(_cam_pitch, camera_pitch_min, camera_pitch_max)

	if event.is_action_pressed("ui_cancel"):
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE

	if event.is_action_pressed("open_inventory"):
		_toggle_inventory()


# Gameplay actions are polled in the physics step rather than read in _input: synthetic action
# input (the Godot MCP's frame-timed input_sequence, used by automated playtests) only reaches
# Input polling, never _input, and polling also lands each press on a known physics frame.
func _poll_gameplay_actions() -> void:
	# The press that ends a conversation (F, Space, a click) is the dialogue box's, not also a roll or a swing
	if not DialogueRunner.accepts_interact():
		return

	if Input.is_action_just_pressed("lock_on"):
		_toggle_lock_on()

	if Input.is_action_just_pressed("dodge") and _can_act() and (_attack_timer <= 0.0 or _charging):
		_dodge()

	if Input.is_action_just_pressed("interact"):
		interact()

	for attack: StringName in [&"attack_light", &"attack_heavy"]:
		if Input.is_action_just_pressed(attack):
			if is_flinching():
				_waiting_attack = attack
			else:
				_try_attack(attack)


func _physics_process(delta: float) -> void:
	_poll_gameplay_actions()
	_validate_lock_on()
	_apply_gravity(delta)
	_tick_flinch(delta)
	_tick_guard(delta)

	if _is_dodging:
		_tick_dodge(delta)
	elif _swing_timer > 0.0:
		_tick_swing(delta)
	else:
		_recovery_timer = maxf(_recovery_timer - delta, 0.0)
		if is_flinching():
			_slow_to_a_stop(delta)
			_face_lock_on_target(delta)
		else:
			_move(delta)

	_tick_attack(delta)
	move_and_slide()
	# After moving, so the camera frames where he is this frame
	_update_camera(delta)
	_interact_target = _find_interact_target()
	_update_locomotion_anim()
	_tick_footsteps(delta)


# ── Movement ──────────────────────────────────────────────────────────────────


func _move(delta: float) -> void:
	var move_dir := _input_direction()
	if move_dir:
		var pace := Guard.WALK_SPEED if guard.is_up() else move_speed
		velocity.x = move_dir.x * pace
		velocity.z = move_dir.z * pace
	else:
		_slow_to_a_stop(delta)
	_turn(delta)


# Where the move keys point, on the camera's horizontal plane, or zero
func _input_direction() -> Vector3:
	var input_dir := Vector2(Input.get_axis("move_left", "move_right"), Input.get_axis("move_forward", "move_backward"))
	if input_dir.length_squared() <= 0.01:
		return Vector3.ZERO
	var cam_forward := -camera_rig.global_transform.basis.z
	var cam_right := camera_rig.global_transform.basis.x
	cam_forward.y = 0.0
	cam_right.y = 0.0
	# move_forward maps to -Y in get_axis, so negate
	return (cam_forward.normalized() * (-input_dir.y) + cam_right.normalized() * input_dir.x).normalized()


# To his target, or without one to where the move keys point
func _turn(delta: float) -> void:
	var move_dir := _input_direction()
	if guard.is_up() and not _lock_on_target:
		rotation.y = lerp_angle(rotation.y, _cam_yaw, 12.0 * delta)
	elif move_dir and not _lock_on_target:
		rotation.y = lerp_angle(rotation.y, atan2(-move_dir.x, -move_dir.z), 10.0 * delta)
	_face_lock_on_target(delta)


func _slow_to_a_stop(delta: float) -> void:
	velocity.x = move_toward(velocity.x, 0.0, move_speed * 10.0 * delta)
	velocity.z = move_toward(velocity.z, 0.0, move_speed * 10.0 * delta)


# Always face lock-on target regardless of movement
func _face_lock_on_target(delta: float) -> void:
	if _lock_on_target:
		var to_target := _lock_on_target.global_position - global_position
		to_target.y = 0.0
		if to_target.length_squared() > 0.01:
			rotation.y = lerp_angle(rotation.y, atan2(-to_target.x, -to_target.z), 12.0 * delta)


func _apply_gravity(delta: float) -> void:
	if not is_on_floor():
		velocity.y -= gravity * delta


# ── Dodge ─────────────────────────────────────────────────────────────────────


func _dodge() -> void:
	# Snap dodge direction from current input; fallback to character forward
	_dodge_dir = _input_direction()
	if not _dodge_dir:
		_dodge_dir = -global_transform.basis.z

	# A dodge past the active frames cancels the rest of the swing, and at any time a charge
	if _charging:
		_close_hitboxes()
	_swing_timer = 0.0
	_lunge_timer = 0.0
	_end_flinch()
	_is_dodging = true
	_dodge_timer = dodge_duration
	_dodge_elapsed = 0.0
	_play_anim("dodge_roll", true)

	if is_instance_valid(hurtbox):
		hurtbox.invincible = true
	if EventLog.enabled:
		EventLog.log_event(
			"dodge_start",
			{
				"actor": EventLog.label(self),
				"duration_s": dodge_duration,
				"invincible": is_instance_valid(hurtbox) and hurtbox.invincible
			}
		)


func _tick_dodge(delta: float) -> void:
	velocity.x = _dodge_dir.x * dodge_speed
	velocity.z = _dodge_dir.z * dodge_speed
	_dodge_timer -= delta
	_dodge_elapsed += delta
	# Small epsilon: float steps of 1/60 must not lose the frame that lands on the window's end
	if _dodge_elapsed >= dodge_iframe_time - 0.0001 and is_instance_valid(hurtbox):
		hurtbox.invincible = false
	if _dodge_timer <= 0.0:
		_is_dodging = false
		_recovery_timer = dodge_recovery
		if is_instance_valid(hurtbox):
			hurtbox.invincible = false
		if EventLog.enabled:
			EventLog.log_event("dodge_end", {"actor": EventLog.label(self), "invincible": false})


# Not mid-roll and past the recovery after it: a dodge or an attack may start
func _can_act() -> bool:
	return not _is_dodging and _recovery_timer <= 0.0


func _can_attack() -> bool:
	return _can_act() and _attack_timer <= 0.0 and not guard.is_up()


func _try_attack(attack: StringName) -> void:
	if not _can_attack():
		return
	_held_action = attack
	_charge_from = 0.0
	if not _is_armed():
		_punch(attack == &"attack_heavy")
	elif attack == &"attack_heavy":
		_attack_heavy()
	else:
		_attack_light()


func _is_armed() -> bool:
	return inventory == null or inventory.equipment["weapon"] != null


# ── Camera ────────────────────────────────────────────────────────────────────


func _update_camera(delta: float) -> void:
	if not _lock_on_target:
		# Gamepad / keyboard camera rotation
		var cam_input := Vector2(
			Input.get_axis("camera_left", "camera_right"), Input.get_axis("camera_up", "camera_down")
		)
		_cam_yaw -= cam_input.x * camera_pad_speed * delta
		_cam_pitch -= cam_input.y * camera_pad_speed * delta
		_cam_pitch = clamp(_cam_pitch, camera_pitch_min, camera_pitch_max)
	else:
		# Smoothly pivot toward lock-on target
		var to_target := _lock_on_target.global_position - global_position
		_cam_yaw = lerp_angle(_cam_yaw, atan2(-to_target.x, -to_target.z), 5.0 * delta)

		# Tilt camera slightly down to keep target in frame
		var flat_dist := Vector2(to_target.x, to_target.z).length()
		var desired_pitch: float = clamp(
			lock_on_pitch - atan2(to_target.y, flat_dist) * 0.5, camera_pitch_min, camera_pitch_max
		)
		_cam_pitch = lerp(_cam_pitch, desired_pitch, 5.0 * delta)

	camera_rig.update_view(delta, _cam_yaw, _cam_pitch, get_lock_on_target())


# Body facing and camera heading (world-space yaw, pitch) for SaveManager
func get_view_state() -> Dictionary:
	return {"facing": rotation.y, "camera_yaw": _cam_yaw, "camera_pitch": _cam_pitch}


func apply_view_state(view: Dictionary) -> void:
	rotation.y = float(view.get("facing", rotation.y))
	_cam_yaw = wrapf(float(view.get("camera_yaw", _cam_yaw)), -PI, PI)
	_cam_pitch = clampf(float(view.get("camera_pitch", _cam_pitch)), camera_pitch_min, camera_pitch_max)
	_release_lock_on()
	camera_rig.stop_shake()
	# Apply now rather than next physics frame, so input this frame already uses the restored view
	camera_rig.update_view(0.0, _cam_yaw, _cam_pitch, null)


# ── Lock-on ───────────────────────────────────────────────────────────────────


func _toggle_lock_on() -> void:
	if _lock_on_target:
		# Cycle to next candidate; release if only one in range
		if _lock_on_candidates.size() > 1:
			_lock_on_index = (_lock_on_index + 1) % _lock_on_candidates.size()
			_lock_on_target = _lock_on_candidates[_lock_on_index]
		else:
			_release_lock_on()
	else:
		_lock_on_target = _find_lock_on_target()
	if EventLog.enabled and _lock_on_target:
		EventLog.log_event("lock_on", {"actor": EventLog.label(self), "target": EventLog.label(_lock_on_target)})


# The locked-on enemy, or null (the replay's camera checks read it)
func get_lock_on_target() -> Node3D:
	return _lock_on_target if is_instance_valid(_lock_on_target) else null


func _release_lock_on() -> void:
	if EventLog.enabled and _lock_on_target != null:
		EventLog.log_event("lock_off", {"actor": EventLog.label(self)})
	_lock_on_target = null
	_lock_hidden_time = 0.0
	_lock_on_index = 0
	_lock_on_candidates.clear()


func _validate_lock_on() -> void:
	# A freed target compares equal to null, so the candidate list tells "never locked" from "target gone"
	if _lock_on_target == null and _lock_on_candidates.is_empty():
		return
	if not is_instance_valid(_lock_on_target) or _is_dead(_lock_on_target):
		_lock_on_next_after_death()
	elif global_position.distance_to(_lock_on_target.global_position) > lock_on_range * 1.5:
		_release_lock_on()
	elif _in_sight(_lock_on_target):
		_lock_hidden_time = 0.0
	else:
		# Circling a pillar hides it for a moment; behind cover for longer, the lock ends
		_lock_hidden_time += get_physics_process_delta_time()
		if _lock_hidden_time > lock_lost_sight_time:
			_release_lock_on()


# The locked target died (or was freed): lock the nearest living enemy in range at once, else release
func _lock_on_next_after_death() -> void:
	var gone := _lock_on_target
	var next: Node3D = null
	var best := INF
	for enemy in get_tree().get_nodes_in_group("enemy"):
		if not _lockable(enemy) or enemy == gone:
			continue
		var d := global_position.distance_to((enemy as Node3D).global_position)
		if d <= lock_on_range and d < best:
			best = d
			next = enemy as Node3D
	if next == null:
		_release_lock_on()
		return
	_lock_on_target = next
	_lock_on_candidates = [next]
	_lock_on_index = 0
	if EventLog.enabled:
		EventLog.log_event("lock_on", {"actor": EventLog.label(self), "target": EventLog.label(next)})


static func _is_dead(node: Node) -> bool:
	return node.has_method("is_dead") and bool(node.call("is_dead"))


# Lock-on candidates: living enemies (BaseEnemy and its subclasses, which have is_dead) in line of sight
func _lockable(node: Node) -> bool:
	return node is Node3D and node.has_method("is_dead") and not _is_dead(node) and _in_sight(node as Node3D)


# Nothing on the world layer between him and `target` (characters don't block), as enemy sight
func _in_sight(target: Node3D) -> bool:
	var exclude: Array[RID] = [get_rid()]
	if target is CollisionObject3D:
		exclude.append((target as CollisionObject3D).get_rid())
	_sight_query.exclude = exclude
	return WorldRay.is_clear(
		get_world_3d().direct_space_state,
		_sight_query,
		global_position + Vector3.UP * SIGHT_HEIGHT,
		target.global_position + Vector3.UP * SIGHT_HEIGHT
	)


func _find_lock_on_target() -> Node3D:
	_lock_on_candidates.clear()
	_lock_on_index = 0

	for enemy in get_tree().get_nodes_in_group("enemy"):
		if _lockable(enemy) and global_position.distance_to(enemy.global_position) <= lock_on_range:
			_lock_on_candidates.append(enemy as Node3D)

	if _lock_on_candidates.is_empty():
		return null

	# Sort by dot product against camera forward so the most-centered enemy is first
	var cam_forward := -camera_rig.global_transform.basis.z
	cam_forward.y = 0.0
	cam_forward = cam_forward.normalized()

	_lock_on_candidates.sort_custom(
		func(a: Node3D, b: Node3D) -> bool:
			var da := (a.global_position - global_position).normalized()
			var db := (b.global_position - global_position).normalized()
			da.y = 0.0
			db.y = 0.0
			return cam_forward.dot(da) > cam_forward.dot(db)
	)

	return _lock_on_candidates[0]


# ── Interact ──────────────────────────────────────────────────────────────────


func interact() -> void:
	var thing := _find_interact_target()
	if thing:
		thing.call("interact")


# What the interact key would use now, or null (the prompt reads it)
func get_interact_target() -> Node3D:
	return _interact_target if is_instance_valid(_interact_target) else null


func _find_interact_target() -> Node3D:
	var facings: Array[Vector3] = [-camera_rig.global_basis.z, -global_basis.z]
	return _interact_finder.find(self, facings, interact_reach, interact_angle_deg)


func _toggle_inventory() -> void:
	emit_signal("inventory_toggled")


# ── Combat ────────────────────────────────────────────────────────────────────


func _on_hitbox_hit(_target: Node, _damage: int, blow: HitboxComponent) -> void:
	_blow_landed = true
	if blow.is_heavy:
		camera_shake(0.05, 0.3)


func _on_hurt(_hitbox: HitboxComponent, _amount: int) -> void:
	if _charging:
		_cut_attack()  # always, or two enemies would make a charge safe
	if _is_dodging or _flinch_wait > 0.0 or (stats and stats.current_hp <= 0):
		return
	_flinch_timer = FLINCH_TIME
	_flinch_wait = FLINCH_INTERVAL
	if _swing_timer > 0.0 and _can_be_cut():
		_cut_attack()
	if _flinch_pose:
		_flinch_pose.progress = 0.0
		_flinch_pose.active = true
	if EventLog.enabled:
		EventLog.log_event("flinch", {"actor": EventLog.label(self), "duration_s": FLINCH_TIME})


# A light attack until its blow lands or its contact mark has passed; a heavy only while it charges (_on_hurt)
func _can_be_cut() -> bool:
	if _blow == null or _blow_landed or _blow.is_heavy:
		return false
	return _attack_elapsed < _contact_time - 0.0001


func _cut_attack() -> void:
	_swing_timer = 0.0
	_lunge_timer = 0.0
	_combo_index = 0
	_combo_timer = 0.0
	_close_hitboxes()
	_playing_oneshot = false  # back to standing, at the default blend
	if EventLog.enabled:
		EventLog.log_event("attack_cut", {"actor": EventLog.label(self)})


func is_flinching() -> bool:
	return _flinch_timer > 0.0


func _tick_flinch(delta: float) -> void:
	_flinch_wait = maxf(_flinch_wait - delta, 0.0)
	if not is_flinching():
		return
	_flinch_timer -= delta
	if _flinch_pose:
		_flinch_pose.progress = clampf(1.0 - _flinch_timer / FLINCH_TIME, 0.0, 1.0)
	if _flinch_timer <= 0.0001:  # float steps of 1/60 mustn't add a frame
		var attack := _waiting_attack
		_end_flinch()
		if attack:
			_try_attack(attack)


func _end_flinch() -> void:
	_flinch_timer = 0.0
	_waiting_attack = &""
	if _flinch_pose:
		_flinch_pose.active = false


# He blocks as soon as what he's doing lets him: a swing finishes first, and a charge is let go of
func _tick_guard(delta: float) -> void:
	var wanted := guard.wanted(inventory)
	if wanted and _charging:
		_cut_attack()
	elif wanted:
		_held_action = &""  # or the light blow would turn into a charge
	guard.tick(delta, wanted and _can_act() and _swing_timer <= 0.0)


func camera_shake(intensity: float, duration: float) -> void:
	camera_rig.shake(intensity, duration)


func _tick_attack(delta: float) -> void:
	_watch_button()
	if _charging:
		if _held_action:
			_tick_charge(delta)
			return
		_release_charge()
	_attack_elapsed += delta
	if _held_action and _blow and _attack_elapsed >= HOLD_TIME - 0.0001:
		_turn_into_charge()
		return
	if _attack_timer > 0.0:
		_attack_timer -= delta
		if _attack_timer <= 0.0:
			_close_hitboxes()
		elif _blow:
			_tick_blow()

	if _combo_timer > 0.0:
		_combo_timer -= delta
		if _combo_timer <= 0.0:
			_combo_index = 0


# The hitbox opens on the clip's contact mark, a fist's wherever the fist is
func _tick_blow() -> void:
	if _blow == fist_hitbox:
		var fist := to_local(_socket_position(_fist_socket))
		fist.z = maxf(fist.z, -fist_reach)
		fist_hitbox.position = fist
	if _swing_sound_due and _attack_elapsed >= _contact_time - SWING_SOUND_LEAD:
		_swing_sound_due = false
		_sfx_swing.stream = HitSounds.swing(_blow.kind)
		_sfx_swing.play()
	if not _blow.is_active() and _attack_elapsed >= _contact_time - 0.0001:
		_blow.favoured = get_lock_on_target()
		_blow.activate()
		voice.effort(_blow.is_heavy)


func _close_hitboxes() -> void:
	_attack_timer = 0.0
	_held_action = &""
	_charging = false
	_blow = null
	_swing_sound_due = false
	for blow: HitboxComponent in [hitbox, fist_hitbox]:
		if is_instance_valid(blow) and blow.is_active():
			blow.deactivate()


func _attack_light() -> void:
	if not is_instance_valid(hitbox):
		return
	var base: int = stats.attack if stats else 8
	# Hits 1 & 2 deal base damage; finisher (index 2) deals 1.5× base
	hitbox.damage = base if _combo_index < 2 else base + base / 2
	hitbox.knockback_force = 4.0
	hitbox.is_heavy = false
	hitbox.one_target = false
	_start_attack(hitbox, LIGHT_CLIPS[_combo_index], attack_active_time, _combo_index)
	_combo_timer = combo_window
	_combo_index = (_combo_index + 1) % LIGHT_CLIPS.size()


func _attack_heavy() -> void:
	if not is_instance_valid(hitbox):
		return
	# Resets any active combo; strong knockback
	_combo_index = 0
	_combo_timer = 0.0
	var base: int = stats.attack if stats else 8
	hitbox.knockback_force = 10.0
	hitbox.is_heavy = true
	hitbox.one_target = true
	_start_charge(hitbox, HEAVY_CLIP, heavy_active_time, base * HEAVY_DAMAGE)


# Fists: jab, then cross, which does half again as much; or a hook, which charges like a blade's heavy. Only a charged
# hook does as much as a blade's light swing. The blow is on the fist, from the clip's contact mark on
func _punch(heavy: bool) -> void:
	var base := inventory.attack_with(stats) if stats else 3
	var is_cross := not heavy and _combo_index % 2 == 1
	fist_hitbox.damage = base + base / 2 if is_cross else base
	fist_hitbox.knockback_force = 5.0 if heavy else 2.0
	fist_hitbox.is_heavy = heavy
	fist_hitbox.one_target = heavy
	_fist_socket = "hand_r" if heavy or is_cross else "hand_l"
	if heavy:
		_start_charge(fist_hitbox, HOOK_CLIP, fist_active_time, base * HOOK_DAMAGE)
	else:
		_start_attack(fist_hitbox, "attack_cross" if is_cross else "attack_jab", fist_active_time, int(is_cross))
	_combo_timer = 0.0 if heavy else combo_window
	_combo_index = 0 if heavy or is_cross else 1


# Plays the clip and sets the blow to land on its contact mark; the hitbox already knows its damage
func _start_attack(blow: HitboxComponent, clip: String, active_time: float, combo_index: int) -> void:
	_blow = blow
	_blow_landed = false
	_swing_sound_due = true
	_attack_elapsed = 0.0
	_contact_time = _contact_of(clip)
	_attack_timer = _contact_time + active_time
	if EventLog.enabled:
		var data := {"actor": EventLog.label(self), "combo_index": combo_index, "damage": blow.damage}
		data["kind"] = "heavy" if blow.is_heavy else "light"
		if not blow.is_heavy:  # a heavy lands when he lets go: see attack_released
			data["contact_frame"] = _frame_in(_contact_time)
		EventLog.log_event("attack_started", data)
	_play_anim(clip, true)
	_start_swing()


# The logged frame this many seconds from now
func _frame_in(seconds: float) -> int:
	return Engine.get_physics_frames() - EventLog.frame_origin + roundi(seconds * Engine.physics_ticks_per_second)


# When a clip's blow lands, or 0 for one that isn't marked
func _contact_of(clip_name: String) -> float:
	return _marker_of(clip_name, "contact")


func _marker_of(clip_name: String, marker: String) -> float:
	if not _anim_player or not _anim_player.has_animation(clip_name):
		return 0.0
	var clip := _anim_player.get_animation(clip_name)
	return clip.get_marker_time(marker) if clip.has_marker(marker) else 0.0


# ── The charge ────────────────────────────────────────────────────────────────


func is_charging() -> bool:
	return _charging


# Held means down since the press: quick clicks have the button down again before the first blow lands
func _watch_button() -> void:
	if not _held_action:
		return
	var pressed_again := _attack_elapsed > 0.0 and Input.is_action_just_pressed(_held_action)
	if pressed_again or not Input.is_action_pressed(_held_action):
		_held_action = &""


# The light blow's wind-up goes on into the heavy's
func _turn_into_charge() -> void:
	_charge_from = _attack_elapsed
	_sfx_swing.stop()  # it began on the press, and gets loud as the light lands
	_set_clip_speed(0.0)  # or the light's swing would go on under the blend: a blow that reaches out and misses
	if _is_armed():
		_attack_heavy()
	else:
		_punch(true)


# He draws back into the clip's "charge" pose and stays there while the key is down. A key let go sooner is a quick
# heavy: the clip plays straight through. `damage` is what it does let go at once, and full
func _start_charge(blow: HitboxComponent, clip: String, active_time: float, damage: Vector2) -> void:
	blow.damage = roundi(damage.x)
	_start_attack(blow, clip, active_time, 0)
	_lunge_timer = 0.0  # he lunges with the blow, not the charge
	_charging = true
	_charge_damage = damage
	_charge_mark = _marker_of(clip, "charge")


func _tick_charge(delta: float) -> void:
	var before := _attack_elapsed
	_attack_elapsed += delta
	var draw_from := _charge_mark - CHARGE_DRAW
	var full := CHARGE_TIME - _charge_from
	if before < draw_from and _attack_elapsed >= draw_from:
		_set_clip_speed(CHARGE_DRAW / (full - draw_from))
	if before < full - 0.0001 and _attack_elapsed >= full - 0.0001:
		_set_clip_speed(0.0)
		charge_glint.shine(_socket_position("hand_r"))
		if EventLog.enabled:
			EventLog.log_event("charge_full", {"actor": EventLog.label(self)})


# The blow, from wherever the draw has got to. Nothing stops it now
func _release_charge() -> void:
	_charging = false
	var draw_from := _charge_mark - CHARGE_DRAW
	var charge := clampf(inverse_lerp(draw_from, CHARGE_TIME - _charge_from, _attack_elapsed), 0.0, 1.0)
	_blow.damage = roundi(lerpf(_charge_damage.x, _charge_damage.y, charge))
	var held := _attack_elapsed
	_attack_elapsed = minf(held, draw_from + charge * CHARGE_DRAW)
	if EventLog.enabled:
		var data := {"actor": EventLog.label(self), "damage": _blow.damage}
		data["held_s"] = snappedf(held + _charge_from, 0.001)
		data["contact_frame"] = _frame_in(_contact_time - _attack_elapsed)
		EventLog.log_event("attack_released", data)
	_attack_timer -= _attack_elapsed
	_swing_timer -= _attack_elapsed
	_set_clip_speed(1.0)
	_lunge_over(_contact_time - _attack_elapsed)


# The same clip played on at another speed, without a new blend. AnimationPlayer.speed_scale would slow blends too
func _set_clip_speed(speed: float) -> void:
	if _anim_player:
		_anim_player.play(_anim_player.current_animation, 0.0, speed)


func _socket_position(socket: String) -> Vector3:
	var skeleton := _flinch_pose.get_parent() as Skeleton3D if _flinch_pose else null
	var bone := skeleton.find_bone(socket_map.get_bone(socket)) if skeleton and socket_map else -1
	if bone == -1:
		return hitbox.global_position
	return skeleton.global_transform * skeleton.get_bone_global_pose(bone).origin


# Attacks commit (§3, §11 decision 3): input moves him nowhere until the attack clip ends, and with a
# lock he lunges attack_lunge_distance toward the target before the blow lands. Call after the clip plays.
func _start_swing() -> void:
	_swing_timer = _attack_timer
	if _anim_player and _anim_player.is_playing() and _anim_player.current_animation.begins_with("attack"):
		_swing_timer = maxf(
			_anim_player.current_animation_length / maxf(_anim_player.get_playing_speed(), 0.01), _attack_timer
		)
	_lunge_over(_contact_time)


func _lunge_over(seconds: float) -> void:
	_lunge_timer = 0.0
	_lunge_velocity = Vector3.ZERO
	var target := get_lock_on_target()
	if target and seconds > 0.0:
		var to_target := target.global_position - global_position
		to_target.y = 0.0
		if to_target.length_squared() > 0.0001:
			_lunge_velocity = to_target.normalized() * (attack_lunge_distance / seconds)
			_lunge_timer = seconds


func _tick_swing(delta: float) -> void:
	if _charging:
		velocity.x = 0.0
		velocity.z = 0.0
		_turn(delta)
		return
	_swing_timer -= delta
	var lunge := _lunge_velocity if _lunge_timer > 0.0 else Vector3.ZERO
	# The last lunge frame may be partial, so the distance lands on attack_lunge_distance
	if _lunge_timer > 0.0 and _lunge_timer < delta:
		lunge *= _lunge_timer / delta
	_lunge_timer -= delta
	velocity.x = lunge.x
	velocity.z = lunge.z
	_face_lock_on_target(delta)


# ── Footsteps ─────────────────────────────────────────────────────────────────


func _tick_footsteps(delta: float) -> void:
	_footstep_timer -= delta
	if _footstep_timer <= 0.0 and is_on_floor() and Vector2(velocity.x, velocity.z).length() > 0.5:
		_footstep_timer = FOOTSTEP_INTERVAL
		if _sfx_footstep.stream:
			_sfx_footstep.play()


# ── Animation ────────────────────────────────────────────────────────────────


func _play_anim(anim_name: String, oneshot: bool = false) -> void:
	if not _anim_player:
		return
	if _anim_player.has_animation(anim_name):
		_playing_oneshot = oneshot
		_anim_player.play(anim_name)


func _on_animation_finished(_anim_name: StringName) -> void:
	if _playing_oneshot:
		_playing_oneshot = false
		_update_locomotion_anim()


func _update_locomotion_anim() -> void:
	if _playing_oneshot or not _anim_player:
		return
	var lateral := Vector2(velocity.x, velocity.z).length()
	if guard.is_up():
		lateral = lateral if _input_direction() else 0.0  # the push of a blow isn't a step
	if guard.is_up() and lateral > 0.5:
		var backwards := velocity.dot(global_basis.z) > 0.1
		if _anim_player.current_animation != "walk" or (_anim_player.get_playing_speed() < 0.0) != backwards:
			_play_anim("walk")
			_set_clip_speed(-1.0 if backwards else 1.0)
	elif lateral > 0.5:
		if _anim_player.current_animation != "run":
			_play_anim("run")
	else:
		var stance := _standing_clip()
		if _anim_player.current_animation != stance:
			_play_anim(stance)


# Upright at rest; a guard while he's locked on, when the library has one
func _standing_clip() -> String:
	return "idle_guard" if (_lock_on_target or guard.is_up()) and _anim_player.has_animation("idle_guard") else "idle"


# ── Death ─────────────────────────────────────────────────────────────────────


func die() -> void:
	if not is_physics_processing():
		return  # Guard against double-call
	if EventLog.enabled:
		EventLog.log_event("death", {"actor": EventLog.label(self)})
	emit_signal("died")
	_interact_target = null
	_end_flinch()
	guard.tick(1.0, false)
	_close_hitboxes()
	set_physics_process(false)
	set_process_input(false)
	velocity = Vector3.ZERO
	_play_anim("death", true)
