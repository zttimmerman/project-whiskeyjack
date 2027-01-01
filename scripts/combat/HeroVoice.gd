extends AudioStreamPlayer3D

## The hero's own voice, a child of the player: one mouth, so pain cuts effort short, effort waits for pain, and his
## death cry has the last word.

const EFFORT := preload("res://data/audio/hero_effort.tres")
const HURT := preload("res://data/audio/hero_hurt.tres")
const DEATH := preload("res://data/audio/hero_death.tres")

const LIGHTS_PER_GRUNT := 3
const HURT_GAP := 1.2  # seconds between cries

var _quiet_lights: int = 0
var _hurt_wait: float = 0.0
var _dead: bool = false


func _ready() -> void:
	get_parent().died.connect(die)
	get_node("../HurtboxComponent").hurt.connect(_on_hurt)


func _physics_process(delta: float) -> void:
	_hurt_wait = maxf(_hurt_wait - delta, 0.0)


## A blow thrown: he grunts at every heavy, and at one light in LIGHTS_PER_GRUNT
func effort(heavy: bool) -> void:
	_quiet_lights = 0 if heavy else _quiet_lights + 1
	if not heavy and _quiet_lights < LIGHTS_PER_GRUNT:
		return
	_quiet_lights = 0
	if not (playing and stream == HURT):
		_say(EFFORT)


func hurt() -> void:
	if _hurt_wait > 0.0:
		return
	_hurt_wait = HURT_GAP
	_say(HURT)


func die() -> void:
	_say(DEATH)
	_dead = true


# A blow that took nothing, such as one he blocked whole, doesn't hurt
func _on_hurt(_hitbox: HitboxComponent, amount: int) -> void:
	if amount > 0:
		hurt()


func _say(what: AudioStream) -> void:
	if _dead:
		return
	stream = what
	play()
