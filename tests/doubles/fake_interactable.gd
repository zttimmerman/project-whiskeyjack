extends CharacterBody3D

# Test double for anything the interact key acts on: a person-sized body that counts its uses.

var uses: int = 0
var usable: bool = true
var prompt: String = "Use the thing"


func _init() -> void:
	var shape := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.4
	capsule.height = 1.8
	shape.shape = capsule
	add_child(shape)


func can_interact() -> bool:
	return usable


func interact_prompt() -> String:
	return prompt


func interact() -> void:
	uses += 1
