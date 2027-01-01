extends SceneTree

# Builds the shared animation set from the Quaternius Universal Animation Library (retargeted onto
# SkeletonProfileHumanoid by the GLBs' import settings), then one AnimationLibrary per character
# that maps the names the code plays onto those clips. Deterministic; re-run after editing:
#   godot --headless --path . -s scripts/tools/build_animation_library.gd
#
# Each clip is resampled at SAMPLE_FPS, so speed and trim are baked into the resource instead of
# distorting playback at runtime, and only tracks for bones the characters have are kept (finger
# rotations only with the `fingers` option: the shared-body player has finger bones, the levies don't).
# Identical clip specs are saved once and shared.
# The mapping mirrors the table in .claude/skills/asset-pipeline/SKILL.md → Animation library.

const ClipPosture := preload("res://scripts/tools/clip_posture.gd")

const SAMPLE_FPS := 30.0
const SOURCES := {
	"UAL1": "res://assets/animations/quaternius/UAL1_Standard.glb",
	"UAL2": "res://assets/animations/quaternius/UAL2_Standard.glb",
}
# The characters' bones after retargeting (the mixamorig BoneMap's profile names)
const CHARACTER_BONES := [
	"Root",
	"Hips",
	"Spine",
	"Chest",
	"UpperChest",
	"Neck",
	"Head",
	"LeftShoulder",
	"LeftUpperArm",
	"LeftLowerArm",
	"LeftHand",
	"RightShoulder",
	"RightUpperArm",
	"RightLowerArm",
	"RightHand",
	"LeftUpperLeg",
	"LeftLowerLeg",
	"LeftFoot",
	"LeftToes",
	"RightUpperLeg",
	"RightLowerLeg",
	"RightFoot",
	"RightToes"
]
const FINGERS := ["Thumb", "Index", "Middle", "Ring", "Little"]

# code name -> [pack, clip, options]. Options: loop (bool), speed (playback multiplier baked in),
# trim ([start, end] seconds of the source), in_place (bool: hold Hips/Root horizontal position at
# the first frame, so a clip with travel baked in (Death01 falls backward) plays on the spot),
# then (a clip of the same pack to play on into, from its first frame; a trim counts on into it),
# fingers (bool: keep the finger rotations, for characters with finger bones),
# posture (a name from POSTURES: a body carried differently from the pack's, the same on every frame).
const LIBRARIES := {
	"player":
	{
		"idle": ["UAL1", "Idle_Loop", {"loop": true, "fingers": true}],  # upright, the sword low
		"idle_guard": ["UAL1", "Sword_Idle", {"loop": true, "fingers": true}],  # a crouched guard, only while locked on
		# his feet plant at 5.0 m/s, the player's speed (he's taller than the pack's mannequin, so slower than native)
		"run": ["UAL1", "Jog_Fwd_Loop", {"loop": true, "speed": 0.82, "fingers": true}],
		# roll core fitted into the 0.5 s dodge
		"dodge_roll": ["UAL1", "Roll", {"trim": [0.12, 1.02], "speed": 1.8, "fingers": true}],
		# The pack's whole swings. Nothing plays them: his body and clothes are built and measured in them (the briefs)
		"attack_light": ["UAL2", "Sword_Regular_A", {"fingers": true}],
		"attack_heavy": ["UAL2", "Sword_Regular_C", {"fingers": true}],
		# What he plays, cut from those: the light combo's three blows, each landing under 0.2 s after the press, and the
		# heavy. C holds two swings: the second is the third light blow. The heavy is the overhead blow that ends the pack's
		# heavy combo, from the moment he starts to raise his arm
		"attack_cut_1":
		[
			"UAL2",
			"Sword_Regular_A",
			{"trim": [2.0 / 30.0, 15.0 / 30.0], "then": "Sword_Regular_A_Rec", "fingers": true}
		],
		"attack_cut_2": ["UAL2", "Sword_Regular_B", {"trim": [2.0 / 30.0, 15.0 / 30.0], "fingers": true}],
		"attack_cut_3": ["UAL2", "Sword_Regular_C", {"trim": [15.0 / 30.0, 30.0 / 30.0], "fingers": true}],
		"attack_cleave": ["UAL2", "Sword_Heavy_Combo", {"trim": [2.1, 3.3], "fingers": true}],
		# With nothing in his hand. Trimmed so a blow lands 0.17 s after the press, and to end back in his guard
		"attack_jab": ["UAL1", "Punch_Jab", {"trim": [0.0, 0.8], "fingers": true}],
		"attack_cross": ["UAL1", "Punch_Cross", {"trim": [0.07, 0.8], "fingers": true}],
		# the pack ends it in the lunge; its second half brings him back up
		"attack_hook":
		["UAL2", "Melee_Hook", {"then": "Melee_Hook_Rec", "in_place": true, "speed": 0.8, "fingers": true}],
		# Blocking: his legs stand or walk, and GuardPose lays the upper body of one of these over them
		"walk": ["UAL1", "Walk_Loop", {"loop": true, "speed": 1.5, "fingers": true}],
		"guard_shield": ["UAL2", "Idle_Shield_Loop", {"loop": true, "fingers": true}],
		"guard_blade": ["UAL2", "Sword_Block", {"trim": [0.2, 0.6], "fingers": true}],
		"guard_fists": ["UAL1", "Punch_Jab", {"trim": [0.0, 0.1], "fingers": true}],
		"death": ["UAL1", "Death01", {"in_place": true, "fingers": true}],
	},
	# Standing poses to choose from (scenes/world/trials/PlayerCompare.tscn, N key); no character plays these
	"player_idle_candidates":
	{
		"torch_arm": ["UAL1", "Idle_Torch_Loop", {"loop": true, "fingers": true}],
		"shield_arm": ["UAL2", "Idle_Shield_Loop", {"loop": true, "fingers": true}],
	},
	# Keeper Idrenna. The walk isn't played yet: her clothes are measured in it, and spike-garment-two-ways needs it
	"keeper":
	{
		# guarded, and unlike the player
		"idle": ["UAL2", "Idle_FoldArms_Loop", {"loop": true, "fingers": true, "posture": "old_idle"}],
		"walk": ["UAL1", "Walk_Loop", {"loop": true, "fingers": true, "posture": "old_walk"}],
	},
	# Anyone in the village who isn't old: shared-body characters pick the one for their skeleton
	"villager_man":
	{
		"idle": ["UAL1", "Idle_Loop", {"loop": true, "fingers": true, "posture": "easy_man"}],
		"walk": ["UAL1", "Walk_Loop", {"loop": true, "fingers": true}],
	},
	"villager_woman":
	{
		"idle": ["UAL1", "Idle_Loop", {"loop": true, "fingers": true, "posture": "easy_woman"}],
		"walk": ["UAL1", "Walk_Loop", {"loop": true, "fingers": true}],
	},
	"levy_frontfile":
	{
		"idle": ["UAL1", "Sword_Idle", {"loop": true}],
		"run": ["UAL1", "Jog_Fwd_Loop", {"loop": true, "speed": 0.75}],  # levy feet at 4.6 m/s: BaseEnemy speed
		# the longest readable lead-in in the Standard packs: the blade rises overhead for 0.32 s
		"attack": ["UAL1", "Sword_Attack", {}],
		"stagger": ["UAL1", "Hit_Chest", {}],
		"death": ["UAL1", "Death01", {"in_place": true}],
	},
	"levy_backfile":
	{
		"idle": ["UAL1", "Idle_Loop", {"loop": true}],
		# levy feet at 1.5 m/s: ArcherEnemy speed matches (Walk_Formal clasps the hands behind the back)
		"run": ["UAL1", "Walk_Loop", {"loop": true, "speed": 1.44}],
		# STAND-IN: no bow-draw clip in either Standard pack; this raises the bow arm to aim
		"attack": ["UAL1", "Spell_Simple_Enter", {}],
		"stagger": ["UAL1", "Hit_Chest", {}],
		"death": ["UAL1", "Death01", {"in_place": true}],
	},
}

# Postures (the keys are explained in clip_posture.gd). Every standing idle in both packs has the same wide fighting
# stance and straight back, except Zombie_Idle and Idle_Rail, which bend from the hips.
const WOMAN_RIG := "res://assets/shared_body/female_skeleton.glb"
const MAN_RIG := "res://assets/shared_body/male_skeleton.glb"
const POSTURES := {
	"old_idle":
	{
		"rig": WOMAN_RIG,
		"hips": Vector3(0.0, 0.012, 0.02),
		"spine": {"Spine": 1.0, "Chest": 8.0, "UpperChest": 12.0, "Neck": 8.0, "Head": -28.0},
		"arms": -6.0,
		"feet": {"Left": [0.1, 0.0, 10.0], "Right": [-0.1, -0.1, 18.0]},
	},
	"old_walk":
	{
		"rig": WOMAN_RIG,
		"hips": Vector3(0.0, 0.012, 0.0),
		"spine": {"Spine": 0.0, "Chest": 8.0, "UpperChest": 11.0, "Neck": 6.0, "Head": -29.0},
		"arms": -16.0,
		"step": [0.02, 0.8],
	},
	# Nobody's fighter: feet together, shoulders let go
	"easy_man":
	{
		"rig": MAN_RIG,
		"hips": Vector3(0.0, 0.03, 0.0),
		"spine": {"Chest": 3.0, "UpperChest": 5.0, "Neck": 2.0, "Head": -16.0},
		"feet": {"Left": [0.11, 0.0, 16.0], "Right": [-0.11, -0.05, 20.0]},
	},
	"easy_woman":
	{
		"rig": WOMAN_RIG,
		"hips": Vector3(0.0, 0.03, 0.0),
		"spine": {"UpperChest": 3.0, "Neck": 2.0, "Head": -13.0},
		"feet": {"Left": [0.075, 0.03, 8.0], "Right": [-0.08, -0.03, 16.0]},
	},
}

# Timing marks on a source clip, in source seconds, added to every clip built from it as Animation
# markers (shifted by its trim, scaled by its speed). "tell" is the anticipation pose an enemy holds
# through its windup (BaseEnemy), "contact" the strike or the release. Measured on the Barrow-levy
# from RightHand speed: the wind-back ends where the hand starts to accelerate, contact is the peak.
# The hero's blades are measured at the tip instead: contact is its furthest reach within 0.35 m of his centre line.
# A list holds one mark per swing in the clip; a trimmed clip gets the first that's left in it.
# A clip swap re-measures them here; the windup lengths are gameplay constants and don't move with it.
const MARKERS := {
	"Sword_Regular_A": {"tell": 0.17, "contact": 0.25},
	"Sword_Regular_B": {"contact": 0.25},
	"Sword_Regular_C": {"contact": [0.2, 0.683]},
	# "charge" is the raised pose the hero holds while a heavy charges: the arm all but still, as far back as it goes
	"Sword_Heavy_Combo": {"charge": 2.5, "contact": 2.617},
	# The hero's punches: the arm is all but straight. The hook's fist covers 1 m in 0.03 s, so its mark is just after
	"Punch_Jab": {"contact": 0.17, "guard": 0.0},
	"Sword_Block": {"guard": 0.4},  # "guard" is the pose held while he blocks
	"Punch_Cross": {"contact": 0.23},
	"Melee_Hook": {"charge": 0.176, "contact": 0.28},
	"Sword_Attack": {"tell": 0.32, "contact": 0.38},  # blade overhead, then the downward cut
	"Spell_Simple_Enter": {"tell": 0.47, "contact": 0.53},  # STAND-IN draw: bow arm raised and aimed
}

var _sources := {}
var _built := {}
var _failed := false
var _scenes: Array[Node] = []


func _init() -> void:
	for pack in SOURCES:
		var scene: Node = (load(SOURCES[pack]) as PackedScene).instantiate()
		_scenes.append(scene)
		_sources[pack] = scene.find_children("*", "AnimationPlayer", true, false)[0]
	DirAccess.make_dir_recursive_absolute("res://data/animations/clips")
	for lib_name in LIBRARIES:
		var lib := AnimationLibrary.new()
		for code_name in LIBRARIES[lib_name]:
			var spec: Array = LIBRARIES[lib_name][code_name]
			lib.add_animation(code_name, _clip(spec[0], spec[1], spec[2]))
		var path := "res://data/animations/%s_library.tres" % lib_name
		var err := ResourceSaver.save(lib, path)
		print("LIBRARY ", path, " ", lib.get_animation_list(), " err ", err)
		if err != OK:
			_fail("build_animation_library: couldn't save %s (%s)" % [path, error_string(err)])
		else:
			_check_saved(lib, path)
	for scene: Node in _scenes:
		scene.free()  # the source packs, so nothing leaks at exit
	quit(1 if _failed else 0)


func _fail(message: String) -> void:
	push_error(message)
	_failed = true


# The saved library, read back from disk, must hold the clips that were built: same names, lengths,
# loop modes, track paths and markers (a silently dropped clip or track would otherwise ship).
func _check_saved(lib: AnimationLibrary, path: String) -> void:
	var back := ResourceLoader.load(path, "", ResourceLoader.CACHE_MODE_IGNORE_DEEP) as AnimationLibrary
	if back == null:
		_fail("build_animation_library: %s doesn't load back" % path)
		return
	if back.get_animation_list() != lib.get_animation_list():
		_fail(
			(
				"build_animation_library: %s holds %s, built %s"
				% [path, back.get_animation_list(), lib.get_animation_list()]
			)
		)
		return
	for clip_name in lib.get_animation_list():
		if _clip_signature(back.get_animation(clip_name)) != _clip_signature(lib.get_animation(clip_name)):
			_fail("build_animation_library: %s: clip %s differs after saving" % [path, clip_name])


static func _clip_signature(clip: Animation) -> String:
	var tracks := []
	for t in clip.get_track_count():
		tracks.append("%s:%d:%d" % [clip.track_get_path(t), clip.track_get_type(t), clip.track_get_key_count(t)])
	return "%.4f|%d|%s|%s" % [clip.length, clip.loop_mode, ",".join(tracks), ",".join(clip.get_marker_names())]


func _clip(pack: String, clip: String, opts: Dictionary) -> Animation:
	var speed: float = opts.get("speed", 1.0)
	var trim: Array = opts.get("trim", [])
	var key := (
		"%s%s%s%s"
		% [
			clip,
			("_x%.2f" % speed) if speed != 1.0 else "",
			("_%.2f-%.2f" % [trim[0], trim[1]]) if trim else "",
			"_loop" if opts.get("loop", false) else ""
		]
	)
	if opts.has("then"):
		key += "_then_" + opts["then"]
	if opts.get("in_place", false):
		key += "_inplace"
	if opts.get("fingers", false):
		key += "_fingers"
	if opts.has("posture"):
		key += "_" + opts["posture"]
	if _built.has(key):
		return _built[key]
	# Godot's glTF importer strips a "_Loop" suffix from clip names (and marks the clip looping)
	var player: AnimationPlayer = _sources[pack]
	var src_name := clip if player.has_animation(clip) else clip.trim_suffix("_Loop")
	if not player.has_animation(src_name):
		push_error("no clip %s in %s" % [clip, pack])
		quit(1)
		return null
	var src: Animation = player.get_animation(src_name)
	var next: Animation = player.get_animation(opts["then"]) if opts.has("then") else null
	var t0: float = trim[0] if trim else 0.0
	var t1: float = trim[1] if trim else src.length + (next.length if next else 0.0)
	var out := Animation.new()
	out.length = (t1 - t0) / speed
	out.loop_mode = Animation.LOOP_LINEAR if opts.get("loop", false) else Animation.LOOP_NONE
	var frames := int(ceil(out.length * SAMPLE_FPS))
	for i in src.get_track_count():
		var type := src.track_get_type(i)
		var path := src.track_get_path(i)
		var bone := String(path.get_concatenated_subnames())
		var finger: bool = opts.get("fingers", false) and type == Animation.TYPE_ROTATION_3D and _is_finger(bone)
		if not (bone in CHARACTER_BONES or finger):
			continue
		if type not in [Animation.TYPE_POSITION_3D, Animation.TYPE_ROTATION_3D, Animation.TYPE_SCALE_3D]:
			continue
		var t := out.add_track(type)
		out.track_set_path(t, path)
		var hold_xz: bool = (
			opts.get("in_place", false)
			and type == Animation.TYPE_POSITION_3D
			and String(path.get_concatenated_subnames()) in ["Hips", "Root"]
		)
		var first := Vector3.ZERO
		var travel := 0.0
		for f in frames + 1:
			var u: float = minf(f / SAMPLE_FPS, out.length)
			var s: float = t0 + u * speed
			var from := src
			var track := i
			if next and s > src.length:
				from = next
				track = next.find_track(path, type)
				s -= src.length
			match type:
				Animation.TYPE_POSITION_3D:
					var pos := from.position_track_interpolate(track, s)
					if hold_xz:
						if f == 0:
							first = pos
						travel = maxf(travel, Vector2(pos.x - first.x, pos.z - first.z).length())
						pos = Vector3(first.x, pos.y, first.z)
					out.position_track_insert_key(t, u, pos)
				Animation.TYPE_ROTATION_3D:
					out.rotation_track_insert_key(t, u, from.rotation_track_interpolate(track, s))
				Animation.TYPE_SCALE_3D:
					out.scale_track_insert_key(t, u, from.scale_track_interpolate(track, s))
		if hold_xz:
			print(
				(
					"IN_PLACE %s %s: removed up to %.2f (track units) of horizontal travel"
					% [clip, path.get_concatenated_subnames(), travel]
				)
			)
	if opts.has("posture"):
		var error := ClipPosture.apply(out, POSTURES[opts["posture"]])
		if error:
			_fail("build_animation_library: %s, posture %s: %s" % [clip, opts["posture"], error])
	var marks: Dictionary = MARKERS.get(clip, {})
	for mark: String in marks:
		for source_s: float in marks[mark] if marks[mark] is Array else [marks[mark]]:
			var at := (source_s - t0) / speed
			if at >= 0.0 and at <= out.length:
				out.add_marker(mark, at)
				break
	var file := "res://data/animations/clips/%s.res" % key
	var err := ResourceSaver.save(out, file)
	print("CLIP ", file, " length %.2f s, %d tracks, err %d" % [out.length, out.get_track_count(), err])
	if err != OK:
		_fail("build_animation_library: couldn't save %s (%s)" % [file, error_string(err)])
	out.take_over_path(file)
	_built[key] = out
	return out


func _is_finger(bone: String) -> bool:
	return FINGERS.any(func(part: String) -> bool: return bone.contains(part))
