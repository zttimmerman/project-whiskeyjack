class_name HitboxComponent
extends Area3D

signal hit(target: Node, damage: int)

enum Kind { BLADE, FIST }

@export var damage: int = 10
@export var knockback_force: float = 5.0
@export var is_heavy: bool = false
## Only a shield stops one
@export var is_arrow: bool = false
## What strikes, for its sound (HitSounds)
@export var kind: Kind = Kind.BLADE
## The blow lands on one of those it touches: `favoured`, else the nearest
@export var one_target: bool = false

## Whom a one_target blow lands on if it touches him, such as the enemy he is locked on to
var favoured: Node = null

var _logged_open: bool = false  # only tracked while EventLog is on, so hitbox_close pairs with an open
# Open between activate() and deactivate(), immediately. Monitoring follows only at the end of the
# frame (it can't change inside a physics callback), so an overlap reported in the frame a hitbox
# closes (its owner died or was staggered) would still land without this check.
var _active: bool = false
var _struck: bool = false  # a one_target blow has landed
var _reached: Array[HurtboxComponent] = []  # who a one_target blow touches this frame


func _ready() -> void:
	monitoring = false
	monitorable = false
	area_entered.connect(_on_area_entered)


# Enable the hitbox for one attack swing
func activate() -> void:
	_active = true
	_struck = false
	_reached.clear()
	set_deferred("monitoring", true)
	set_deferred("monitorable", true)
	if EventLog.enabled:
		_logged_open = true
		EventLog.log_event("hitbox_open", {"actor": EventLog.label(get_parent()), "heavy": is_heavy, "damage": damage})


func deactivate() -> void:
	_active = false
	set_deferred("monitoring", false)
	set_deferred("monitorable", false)
	if EventLog.enabled and _logged_open:
		_logged_open = false
		EventLog.log_event("hitbox_close", {"actor": EventLog.label(get_parent())})


## Whether the hitbox can hit: true from activate() until deactivate()
func is_active() -> bool:
	return _active


func _on_area_entered(area: Area3D) -> void:
	var hurtbox := area as HurtboxComponent
	if not _active or not hurtbox:
		return
	if not one_target:
		_hit(hurtbox)
	elif not _struck:
		# Overlaps are reported one by one: wait for the rest of this frame's, then choose. It still lands this frame
		if _reached.is_empty():
			_strike_one.call_deferred()
		_reached.append(hurtbox)


# Lands a one_target blow on the favoured enemy if the blow touches him, else on the nearest it touches
func _strike_one() -> void:
	var reached := _reached.filter(
		func(hurtbox: Variant) -> bool: return is_instance_valid(hurtbox) and hurtbox.alive()
	)
	_reached.clear()
	if not _active or reached.is_empty():
		return
	var away := func(hurtbox: HurtboxComponent) -> float:
		if hurtbox.get_parent() == favoured:
			return -1.0
		return global_position.distance_squared_to((hurtbox.get_parent() as Node3D).global_position)
	reached.sort_custom(func(a: HurtboxComponent, b: HurtboxComponent) -> bool: return away.call(a) < away.call(b))
	_struck = true
	(reached[0] as HurtboxComponent).take_blow(self)
	_hit(reached[0])


func _hit(hurtbox: HurtboxComponent) -> void:
	if EventLog.enabled:
		EventLog.log_event(
			"hit",
			{
				"attacker": EventLog.label(get_parent()),
				"target": EventLog.label(hurtbox.get_parent()),
				"damage": damage,
				"heavy": is_heavy,
				"iframed": hurtbox.invincible
			}
		)
	# A blow met by i-frames didn't land (§3): no shake, and an arrow flies on. The hurtbox does the rest
	if not hurtbox.invincible:
		emit_signal("hit", hurtbox.get_parent(), damage)
