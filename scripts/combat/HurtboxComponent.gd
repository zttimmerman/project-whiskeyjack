class_name HurtboxComponent
extends Area3D

## A blow landed and took `amount` HP; not sent for one met by i-frames
signal hurt(hitbox: HitboxComponent, amount: int)
## A guard stopped some of a blow, which still took `amount` HP. Sent instead of hurt
signal blocked(hitbox: HitboxComponent, amount: int)

enum Body { FLESH, BONE }

const HitSounds := preload("res://scripts/combat/HitSounds.gd")
const HitBurst := preload("res://scripts/combat/HitBurst.gd")
const HitFlash := preload("res://scripts/combat/HitFlash.gd")
const HIT_STOP_LIGHT := 0.06
const HIT_STOP_HEAVY := 0.12

# Owner node must have a CharacterStats node or property accessible
@export var stats: CharacterStats

# Invincibility frames — set true during dodge roll, etc.
var invincible: bool = false
# Whose guard may stop a blow (scripts/combat/Guard.gd); null for whoever has none
var guard: Node = null

## What he is made of, for the sound of a blow on him (HitSounds)
@export var made_of: Body = Body.FLESH


func _ready() -> void:
	area_entered.connect(_on_hitbox_entered)


func _on_hitbox_entered(area: Area3D) -> void:
	# A hitbox closed this frame (its owner died or was staggered) still overlaps until the frame ends
	if area is HitboxComponent and not (area as HitboxComponent).is_active():
		return
	# A blow for one enemy only picks him itself, and calls take_blow()
	if area is HitboxComponent and not (area as HitboxComponent).one_target:
		take_blow(area as HitboxComponent)


## Whether there's someone here to hurt
func alive() -> bool:
	return stats != null and stats.current_hp > 0


## Takes a blow from `hitbox`: damage, hit-stop, flash, sparks, sound and a push. I-frames stop it all
func take_blow(hitbox: HitboxComponent) -> void:
	if invincible:
		if EventLog.enabled:
			EventLog.log_event(
				"iframe_block",
				{"target": EventLog.label(get_parent()), "attacker": EventLog.label(hitbox.get_parent())}
			)
		return
	if not alive():
		return  # a body lies there for a while; blows on it aren't hits

	var hp_before := stats.current_hp
	var stopped: float = guard.stops(hitbox) if guard else 0.0
	stats.take_damage(roundi(hitbox.damage * (1.0 - stopped)))
	if EventLog.enabled:
		EventLog.log_event(
			"damage_taken",
			{
				"target": EventLog.label(get_parent()),
				"attacker": EventLog.label(hitbox.get_parent()),
				"raw": hitbox.damage,
				"amount": hp_before - stats.current_hp,
				"hp": stats.current_hp,
				"max_hp": stats.max_hp,
				"stopped": stopped
			}
		)
	GameManager.trigger_hit_stop(HIT_STOP_HEAVY if hitbox.is_heavy else HIT_STOP_LIGHT)
	# A blocked blow is silent for now: its own sound belongs on `blocked`
	if stopped == 0.0:
		HitFlash.flash(get_parent())
		AudioManager.play_sfx_at(HitSounds.impact(hitbox.kind, made_of), global_position)
	HitBurst.burst(self, hitbox, guard if stopped else null)

	# Push the parent CharacterBody3D away from the hitbox source
	var body := get_parent() as CharacterBody3D
	if body:
		var push_dir: Vector3 = body.global_position - hitbox.global_position
		push_dir.y = 0.0
		if push_dir.length_squared() > 0.001:
			push_dir = push_dir.normalized()
		body.velocity += push_dir * hitbox.knockback_force * (1.0 - stopped)
	(hurt if stopped == 0.0 else blocked).emit(hitbox, hp_before - stats.current_hp)
