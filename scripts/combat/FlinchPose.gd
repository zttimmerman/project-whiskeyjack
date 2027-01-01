extends SkeletonModifier3D

## A jolt laid over whatever clip is playing (design bible §3, the player's flinch): how far a stagger clip has moved
## each bone from its own first frame, added to the pose. The swing, the run or the idle under it plays on, and nothing
## has to blend in and out of a full-body clip in 0.2 s.

## The levies' stagger, from the shared library
const CLIP := preload("res://data/animations/clips/Hit_Chest.res")
## His feet stay with the clip that is playing
const BONES: Array[String] = [
	"Chest", "UpperChest", "Neck", "Head", "LeftUpperArm", "LeftLowerArm", "RightUpperArm", "RightLowerArm"
]
## The clip is a soldier's small start; at the gameplay camera it needs more
const STRENGTH := 2.2
const FADE_FROM := 0.5  # the share of the flinch after which it lets go

## 0 to 1 through the flinch
var progress: float = 0.0
var strength: float = STRENGTH


func _init() -> void:
	active = false


func _process_modification_with_delta(_delta: float) -> void:
	var skeleton := get_skeleton()
	if skeleton == null:
		return
	var weight := strength * (1.0 - smoothstep(FADE_FROM, 1.0, progress))
	for bone_name in BONES:
		var bone := skeleton.find_bone(bone_name)
		var track := CLIP.find_track(NodePath("%GeneralSkeleton:" + bone_name), Animation.TYPE_ROTATION_3D)
		if bone < 0 or track < 0:
			continue
		var moved := (
			CLIP.rotation_track_interpolate(track, 0.0).inverse()
			* CLIP.rotation_track_interpolate(track, progress * CLIP.length)
		)
		var turn := Vector3(moved.x, moved.y, moved.z) * signf(moved.w)  # the short way round
		if turn.length() > 0.001:
			var jolt := Quaternion(turn.normalized(), 2.0 * asin(minf(turn.length(), 1.0)) * weight)
			skeleton.set_bone_pose_rotation(bone, skeleton.get_bone_pose_rotation(bone) * jolt)
