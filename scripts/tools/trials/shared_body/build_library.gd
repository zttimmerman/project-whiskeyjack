extends SceneTree

# Shared-body trial: the player's six real clips (data/animations/player_library.tres) plus the source
# packs' finger tracks, which the shipped library drops because today's characters have no finger bones.
#   godot --headless --path . -s scripts/tools/trials/shared_body/build_library.gd
# Body tracks are copied unchanged; each finger track is sampled at the same speed and trim.

const SAMPLE_FPS := 30.0
const BUILDER := preload("res://scripts/tools/build_animation_library.gd")
const PLAYER_LIBRARY := "res://data/animations/player_library.tres"
const OUT := "res://assets/trials/shared_body/player_with_fingers.res"
const FINGERS := ["Thumb", "Index", "Middle", "Ring", "Little"]


func _initialize() -> void:
	var sources := {}
	for pack: String in BUILDER.SOURCES:
		var scene: Node = (load(BUILDER.SOURCES[pack]) as PackedScene).instantiate()
		root.add_child(scene)
		sources[pack] = scene.find_children("*", "AnimationPlayer", true, false)[0]
	var shipped := load(PLAYER_LIBRARY) as AnimationLibrary
	var out := AnimationLibrary.new()
	for clip_name: String in BUILDER.LIBRARIES["player"]:
		var spec: Array = BUILDER.LIBRARIES["player"][clip_name]
		var player := sources[spec[0]] as AnimationPlayer
		var source_name: String = spec[1]
		if not player.has_animation(source_name):
			source_name = source_name.trim_suffix("_Loop")
		var clip := shipped.get_animation(clip_name).duplicate(true) as Animation
		var added := _add_fingers(clip, player.get_animation(source_name), spec[2])
		out.add_animation(clip_name, clip)
		print(
			"TRIAL CLIP %s: %d shipped tracks + %d finger tracks" % [clip_name, clip.get_track_count() - added, added]
		)
	var err := ResourceSaver.save(out, OUT, ResourceSaver.FLAG_COMPRESS)
	print("TRIAL LIBRARY ", OUT, " err ", err)
	quit(0 if err == OK else 1)


func _add_fingers(clip: Animation, src: Animation, opts: Dictionary) -> int:
	var speed: float = opts.get("speed", 1.0)
	var start: float = opts["trim"][0] if opts.has("trim") else 0.0
	var added := 0
	for i in src.get_track_count():
		var path := src.track_get_path(i)
		var bone := String(path.get_concatenated_subnames())
		if src.track_get_type(i) != Animation.TYPE_ROTATION_3D or not _is_finger(bone):
			continue
		var t := clip.add_track(Animation.TYPE_ROTATION_3D)
		clip.track_set_path(t, path)
		added += 1
		for f in int(ceil(clip.length * SAMPLE_FPS)) + 1:
			var u := minf(f / SAMPLE_FPS, clip.length)
			clip.rotation_track_insert_key(t, u, src.rotation_track_interpolate(i, start + u * speed))
	return added


func _is_finger(bone: String) -> bool:
	return FINGERS.any(func(part: String) -> bool: return bone.contains(part))
