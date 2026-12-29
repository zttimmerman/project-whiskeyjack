extends RefCounted

# A character's posture laid over a library clip when build_animation_library.gd builds it: the clip keeps its timing
# and life, and the same offsets go on every frame, so there are no hand-made keys and a rebuild is identical. It's
# worked out on the skeleton that plays it, because feet stay on the floor only at that skeleton's leg lengths.
#
# A posture (all of it optional but `rig`), in skeleton axes: she faces +Z, +X is her left, metres and degrees.
#   rig       the skeleton glb the character is built on
#   hips      moves the hips, before the legs reach for the feet
#   spine     bone -> how far it bends forward, passed on to the bones above it. A negative Head lifts the gaze again
#   arms      turns both upper arms at the shoulders, on top of what the chest does to them: negative swings them
#             forward and up. Both get the same turn, so folded arms stay folded
#   feet      a standing clip: side -> [x, z, toes turned out], where each foot is planted, flat, for the whole clip
#   step      a walking clip: [towards the middle, share of the stride kept]; a shorter stride walks slower

const SIDES := ["Left", "Right"]
const FORWARD := Vector3.RIGHT  # turning about it leans up (+Y) towards forward (+Z)


# Returns "" or what went wrong. Rewrites the keys of `clip`, whose tracks all have keys at the same times.
static func apply(clip: Animation, posture: Dictionary) -> String:
	var model := (load(posture["rig"]) as PackedScene).instantiate()
	var skeleton := model.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	var error := _apply(clip, posture, skeleton)
	model.free()
	return error


static func _apply(clip: Animation, posture: Dictionary, skeleton: Skeleton3D) -> String:
	var tracks := {}  # bone -> its rotation track
	var hips_track := -1
	for t in clip.get_track_count():
		var bone := String(clip.track_get_path(t).get_concatenated_subnames())
		if skeleton.find_bone(bone) < 0:
			return "the rig has no bone %s" % bone
		if clip.track_get_type(t) == Animation.TYPE_ROTATION_3D:
			tracks[bone] = t
		elif clip.track_get_type(t) == Animation.TYPE_POSITION_3D and bone == "Hips":
			hips_track = t
	var changed: Array = ["Hips"] + posture.get("spine", {}).keys()
	for side: String in SIDES:
		for part: String in ["UpperArm", "UpperLeg", "LowerLeg", "Foot", "Toes"]:
			changed.append(side + part)
	if hips_track < 0:
		return "the clip has no position track for Hips"
	for bone: String in changed:
		if not tracks.has(bone):
			tracks[bone] = _rest_track(clip, skeleton, bone, hips_track)
	for key in clip.track_get_key_count(hips_track):
		for bone: String in tracks:
			skeleton.set_bone_pose_rotation(skeleton.find_bone(bone), clip.track_get_key_value(tracks[bone], key))
		var hips: Vector3 = clip.track_get_key_value(hips_track, key)
		skeleton.set_bone_pose_position(skeleton.find_bone("Hips"), hips * skeleton.motion_scale)
		_pose(skeleton, posture)
		for bone: String in changed:
			var rotation := skeleton.get_bone_pose_rotation(skeleton.find_bone(bone))
			clip.track_set_key_value(tracks[bone], key, rotation)
		hips = skeleton.get_bone_pose_position(skeleton.find_bone("Hips")) / skeleton.motion_scale
		clip.track_set_key_value(hips_track, key, hips)
	return ""


# The importer leaves out a bone that stays at rest, so it gets a track here, with keys at the same times as `like`
static func _rest_track(clip: Animation, skeleton: Skeleton3D, bone: String, like: int) -> int:
	var path := NodePath("%s:%s" % [clip.track_get_path(like).get_concatenated_names(), bone])
	var track := clip.add_track(Animation.TYPE_ROTATION_3D)
	clip.track_set_path(track, path)
	var rest := skeleton.get_bone_rest(skeleton.find_bone(bone)).basis.get_rotation_quaternion()
	for key in clip.track_get_key_count(like):
		clip.rotation_track_insert_key(track, clip.track_get_key_time(like, key), rest)
	return track


static func _pose(skeleton: Skeleton3D, posture: Dictionary) -> void:
	var feet := {}
	for side: String in SIDES:
		feet[side] = _global(skeleton, side + "Foot")
	var hips := skeleton.find_bone("Hips")
	var moved: Vector3 = skeleton.get_bone_pose_position(hips) + posture.get("hips", Vector3.ZERO)
	skeleton.set_bone_pose_position(hips, moved)
	var spine: Dictionary = posture.get("spine", {})
	for bone: String in spine:
		_turn(skeleton, bone, Quaternion(FORWARD, deg_to_rad(spine[bone])))
	for side: String in SIDES:
		_turn(skeleton, side + "UpperArm", Quaternion(FORWARD, deg_to_rad(posture.get("arms", 0.0))))
		var foot: Transform3D = feet[side]
		var out := 0.0
		var outward := 1.0 if side == "Left" else -1.0
		if posture.has("feet"):
			var planted: Array = posture["feet"][side]
			var rest := skeleton.get_bone_global_rest(skeleton.find_bone(side + "Foot"))
			foot = Transform3D(Basis(Vector3.UP, outward * deg_to_rad(planted[2])) * rest.basis, rest.origin)
			foot.origin.x = planted[0]
			foot.origin.z = planted[1]
			out = outward * deg_to_rad(planted[2]) - _heading(skeleton, side, feet[side].basis)
			var toes := skeleton.find_bone(side + "Toes")
			skeleton.set_bone_pose_rotation(toes, skeleton.get_bone_rest(toes).basis.get_rotation_quaternion())
		elif posture.has("step"):
			foot.origin.x -= outward * posture["step"][0]
			foot.origin.z = moved.z + (foot.origin.z - moved.z) * posture["step"][1]
		_reach(skeleton, side, foot, out)


# The leg bends at the knee until it's the right length, swings to the foot's place, then turns with the foot, so the
# knee keeps pointing where the toes do
static func _reach(skeleton: Skeleton3D, side: String, foot: Transform3D, turn: float) -> void:
	var hip := _global(skeleton, side + "UpperLeg").origin
	var knee := _global(skeleton, side + "LowerLeg").origin
	var ankle := _global(skeleton, side + "Foot").origin
	var thigh := hip.distance_to(knee)
	var shin := knee.distance_to(ankle)
	var reach := clampf(hip.distance_to(foot.origin), absf(thigh - shin) + 0.001, (thigh + shin) * 0.999)
	var axis := (hip - knee).cross(ankle - knee).normalized()
	var angle := acos((thigh * thigh + shin * shin - reach * reach) / (2.0 * thigh * shin))
	_turn(skeleton, side + "LowerLeg", Quaternion(axis, angle - (hip - knee).angle_to(ankle - knee)))
	ankle = _global(skeleton, side + "Foot").origin
	var down := (foot.origin - hip).normalized()
	_turn(skeleton, side + "UpperLeg", Quaternion((ankle - hip).normalized(), down))
	_turn(skeleton, side + "UpperLeg", Quaternion(-down, turn))
	var shin_basis := _global(skeleton, side + "LowerLeg").basis
	var local := (shin_basis.inverse() * foot.basis).get_rotation_quaternion()
	skeleton.set_bone_pose_rotation(skeleton.find_bone(side + "Foot"), local)


# Where a foot's toes point, turned about the vertical from straight ahead
static func _heading(skeleton: Skeleton3D, side: String, foot: Basis) -> float:
	var rest := skeleton.get_bone_global_rest(skeleton.find_bone(side + "Foot")).basis
	var toes := foot * rest.inverse() * Vector3.BACK
	return atan2(toes.x, toes.z)


# Turns a bone, and everything it carries, by a rotation in skeleton space
static func _turn(skeleton: Skeleton3D, bone: String, by: Quaternion) -> void:
	var i := skeleton.find_bone(bone)
	var parent := _global(skeleton, skeleton.get_bone_name(skeleton.get_bone_parent(i))).basis
	var local := (parent.inverse() * Basis(by) * parent).get_rotation_quaternion()
	skeleton.set_bone_pose_rotation(i, (local * skeleton.get_bone_pose_rotation(i)).normalized())


# Multiplied up the chain: get_bone_global_pose() keeps answering with the rest pose on a skeleton outside the tree
static func _global(skeleton: Skeleton3D, bone: String) -> Transform3D:
	var i := skeleton.find_bone(bone)
	var out := skeleton.get_bone_pose(i)
	while skeleton.get_bone_parent(i) >= 0:
		i = skeleton.get_bone_parent(i)
		out = skeleton.get_bone_pose(i) * out
	return out
