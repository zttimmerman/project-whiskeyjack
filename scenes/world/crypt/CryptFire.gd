extends Node3D

# A scripted flame with its light, which flickers around the energy set in the scene (the level lighting standard's
# torch values, art bible -> Rendering). Every fire keeps its own time, taken from where it stands.

const FLICKER := 0.10

var _energy := 0.0
var _clock := 0.0

@onready var _light: OmniLight3D = $Light


func _ready() -> void:
	_energy = _light.light_energy
	_clock = global_position.dot(Vector3(3.1, 1.7, 5.3))


func _process(delta: float) -> void:
	_clock += delta
	var wave := 0.5 * sin(_clock * 9.0) + 0.3 * sin(_clock * 15.7) + 0.2 * sin(_clock * 3.3)
	_light.light_energy = _energy * (1.0 + FLICKER * wave)
