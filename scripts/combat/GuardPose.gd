extends SkeletonModifier3D

## His guard, laid over whatever his legs are doing (design bible §3, blocking): the upper body of a library clip, so he
## can stand or walk with it up. It keeps the clip's own facing: his hips turn with each step, and the shield mustn't.

## From here up is the guard's; the hips and legs belong to the clip that's playing
const LEGS: Array[String] = ["Root", "Hips", "UpperLeg", "LowerLeg", "Foot", "Toes"]
## The lowest bone of the upper body the clips turn (they have no Spine track)
const WAIST := "Chest"
## A clip's mark for the moment to hold. One without it is a loop, and plays
const HOLD_MARK := "guard"

## 0 is down, 1 is up
var weight: float = 0.0
var clip: Animation = null:
	set(value):
		if value != clip:
			clip = value
			_time = 0.0
			_list_tracks()

var _time: float = 0.0
var _tracks := {}  # bone name -> rotation track


func _list_tracks() -> void:
	_tracks.clear()
	for track in clip.get_track_count() if clip else 0:
		var bone := String(clip.track_get_path(track).get_concatenated_subnames())
		var is_leg := LEGS.any(func(part: String) -> bool: return bone.ends_with(part))
		if clip.track_get_type(track) == Animation.TYPE_ROTATION_3D and not is_leg:
			_tracks[bone] = track


func _process_modification_with_delta(delta: float) -> void:
	var skeleton := get_skeleton()
	if skeleton == null or clip == null or weight <= 0.0:
		return
	if clip.has_marker(HOLD_MARK):
		_time = clip.get_marker_time(HOLD_MARK)
	else:
		_time = fmod(_time + delta, clip.length)
	for bone_name: String in _tracks:
		var bone := skeleton.find_bone(bone_name)
		if bone < 0:
			continue
		var turn := clip.rotation_track_interpolate(_tracks[bone_name], _time)
		if bone_name == WAIST:
			var below := skeleton.get_bone_parent(bone)
			var now := skeleton.get_bone_global_pose(below).basis.get_rotation_quaternion()
			turn = now.inverse() * _turn_in_clip(skeleton, below) * turn
		skeleton.set_bone_pose_rotation(bone, skeleton.get_bone_pose_rotation(bone).slerp(turn, weight))


# How that bone's parent is turned in the clip, in the skeleton's space; a bone without a track rests
func _turn_in_clip(skeleton: Skeleton3D, bone: int) -> Quaternion:
	var turn := Quaternion.IDENTITY
	while bone >= 0:
		var track := clip.find_track(
			NodePath("%GeneralSkeleton:" + skeleton.get_bone_name(bone)), Animation.TYPE_ROTATION_3D
		)
		var own := clip.rotation_track_interpolate(track, _time) if track >= 0 else _resting(skeleton, bone)
		turn = own * turn
		bone = skeleton.get_bone_parent(bone)
	return turn


func _resting(skeleton: Skeleton3D, bone: int) -> Quaternion:
	return skeleton.get_bone_rest(bone).basis.get_rotation_quaternion()
