class_name HitboxComponent
extends Area3D

signal hit(target: Node, damage: int)

@export var damage: int = 10
@export var knockback_force: float = 5.0
@export var is_heavy: bool = false
## The blow lands on the nearest enemy in reach and nobody else
@export var one_target: bool = false

var _logged_open: bool = false  # only tracked while EventLog is on, so hitbox_close pairs with an open
# Open between activate() and deactivate(), immediately. Monitoring follows only at the end of the
# frame (it can't change inside a physics callback), so an overlap reported in the frame a hitbox
# closes (its owner died or was staggered) would still land without this check.
var _active: bool = false
var _struck: Node = null  # who a one_target blow has landed on


func _ready() -> void:
	monitoring = false
	monitorable = false
	area_entered.connect(_on_area_entered)


# Enable the hitbox for one attack swing
func activate() -> void:
	_active = true
	_struck = null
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


## Whether this blow may land on `target`. Its hurtbox asks too: both hear of an overlap, in no fixed order
func may_strike(target: Node3D) -> bool:
	if not one_target:
		return true
	if _struck == null:
		var away := global_position.distance_squared_to(target.global_position)
		for other: Node3D in get_tree().get_nodes_in_group("enemy"):
			var standing: bool = other != target and not other.is_dead()
			if standing and global_position.distance_squared_to(other.global_position) < away:
				return false
		_struck = target
	return _struck == target


func _on_area_entered(area: Area3D) -> void:
	if not _active:
		return
	if area is HurtboxComponent and may_strike(area.get_parent()):
		if EventLog.enabled:
			EventLog.log_event(
				"hit",
				{
					"attacker": EventLog.label(get_parent()),
					"target": EventLog.label(area.get_parent()),
					"damage": damage,
					"heavy": is_heavy,
					"iframed": (area as HurtboxComponent).invincible
				}
			)
		# A blow met by i-frames didn't land (§3): no shake, and an arrow flies on. The hurtbox does the rest
		if not (area as HurtboxComponent).invincible:
			emit_signal("hit", area.get_parent(), damage)
