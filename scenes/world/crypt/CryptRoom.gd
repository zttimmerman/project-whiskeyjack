extends Node3D

# The scripted crypt set in one room (docs/trials/scripted-crypt-set.md): a hall, a raised end lined with the standing
# dead, and a side chamber through a doorway. Not reachable from the game; run the scene to walk it.


func _ready() -> void:
	AudioManager.play_music(preload("res://assets/audio/crypt_ambience.ogg"))
