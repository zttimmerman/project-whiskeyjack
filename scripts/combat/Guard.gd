extends Node

## The hero's block (design bible §3): what stops a blow, how much of it and from where, and how it looks. Player.gd
## says when he may raise it; HurtboxComponent asks stops() before a blow lands, and reports one it stopped.

## What he raises
enum With { ARMS, BLADE, SHIELD }

const GuardPose := preload("res://scripts/combat/GuardPose.gd")
const FlinchPose := preload("res://scripts/combat/FlinchPose.gd")
const CLIPS := {With.ARMS: "guard_fists", With.BLADE: "guard_blade", With.SHIELD: "guard_shield"}
## The off hand's button. What's in that hand decides what it does (Inventory.off_hand_blocks)
const ACTION := &"off_hand"
const ARC_DEGREES := 120.0
## It stops nothing until his arms are up
const RAISE_TIME := 0.1
const POSE_TIME := 0.15  # seconds for the pose to come up, or go down
## Where the walk clip plants its feet, at the fastest it may play (test_locomotion_foot_slide). The packs have nothing
## between this and the run
const WALK_SPEED := 1.2
const RECOIL_TIME := 0.15
const RECOIL_STRENGTH := 1.6  # a clean hit's jolt is 2.2
## A held prop's turn on his arm while it's raised, in degrees: set by scripts/tools/make_held_props.gd
const TURN_META := &"guard_turn"

var _inventory: Inventory = null
var _anim_player: AnimationPlayer = null
var _model: Node = null
var _pose: GuardPose = null
var _recoil: FlinchPose = null
var _up_for: float = -1.0  # seconds since he began to raise it, or -1 while it's down
var _broken: bool = false  # by a heavy blow: he has to let go of the button first
var _recoil_timer: float = 0.0


func setup(model: Node, anim_player: AnimationPlayer) -> void:
	_model = model
	_anim_player = anim_player
	for skeleton in model.find_children("*", "Skeleton3D", true, false):
		_pose = GuardPose.new()
		_recoil = FlinchPose.new()
		_recoil.strength = RECOIL_STRENGTH
		skeleton.add_child(_pose)
		skeleton.add_child(_recoil)
		break


## Whether he's asking to block: the button is down, and what's in his hands can do it
func wanted(inventory: Inventory) -> bool:
	_inventory = inventory
	var held := Input.is_action_pressed(ACTION) and DialogueRunner.accepts_interact()
	if not held:
		_broken = false
	return held and not _broken and inventory != null and inventory.off_hand_blocks()


func tick(delta: float, raised: bool) -> void:
	if not raised:
		_up_for = -1.0
	elif not is_up():
		_raise()
	else:
		_up_for += delta
	_recoil_timer = maxf(_recoil_timer - delta, 0.0)
	if _pose == null:
		return
	_recoil.active = is_recoiling()
	_recoil.progress = 1.0 - _recoil_timer / RECOIL_TIME
	var weight := move_toward(_pose.weight, 1.0 if is_up() else 0.0, delta / POSE_TIME)
	if weight != _pose.weight:
		_pose.weight = weight
		_turn_props(weight)


func is_up() -> bool:
	return _up_for >= 0.0


func is_recoiling() -> bool:
	return _recoil_timer > 0.0


## The share of this blow it stops, 0 to 1. A heavy one goes through and breaks it
func stops(hitbox: HitboxComponent) -> float:
	if _up_for < RAISE_TIME - 0.0001 or not _in_front(hitbox):
		return 0.0
	if hitbox.is_heavy:
		_broken = true
		_up_for = -1.0
		return 0.0
	if hitbox.is_arrow and not _inventory.has_shield():
		return 0.0
	_recoil_timer = RECOIL_TIME
	return _inventory.block_share()


func _raise() -> void:
	_up_for = 0.0
	if _pose and _anim_player:
		_pose.clip = _anim_player.get_animation(CLIPS[raised_with()])


## A shield comes before the weapon in his other hand
func raised_with() -> With:
	if _inventory.has_shield():
		return With.SHIELD
	return With.BLADE if _inventory.equipment["weapon"] else With.ARMS


# From whoever strikes, not from the blade, which may be past him already. An arrow strikes for itself
func _in_front(hitbox: HitboxComponent) -> bool:
	var body := get_parent() as Node3D
	var striker := hitbox.get_parent() as Node3D
	var from := (striker if striker else hitbox).global_position - body.global_position
	from.y = 0.0
	return rad_to_deg((-body.global_basis.z).angle_to(from)) <= ARC_DEGREES / 2.0


func _turn_props(weight: float) -> void:
	for hook in _model.find_children("*", "BoneAttachment3D", true, false):
		for prop: Node in hook.get_children():
			if prop.has_meta(TURN_META):
				(prop as Node3D).rotation.y = deg_to_rad(prop.get_meta(TURN_META)) * smoothstep(0.0, 1.0, weight)
