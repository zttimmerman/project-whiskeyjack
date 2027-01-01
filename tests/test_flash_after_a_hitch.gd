extends SceneTree

# Is the hit flash (scripts/combat/HitFlash.gd) still seen when the frame of the blow is a long one? On the real clock,
# which the suites' --fixed-fps leaves out, so tests/integration/test_flash_after_a_hitch_run.gd runs this on its own:
#   godot --headless --path . -s tests/test_flash_after_a_hitch.gd
# Exit code: 0 pass, 1 fail.

const LEAST_MS := 80.0  # design bible §3
const HITCHES_MS: Array[int] = [0, 40, 110]


func _initialize() -> void:
	_run()


func _run() -> void:
	var flash: GDScript = load("res://scripts/combat/HitFlash.gd")
	var failed := false
	for hitch in HITCHES_MS:
		var target := Node3D.new()
		var mesh := MeshInstance3D.new()
		mesh.mesh = BoxMesh.new()
		target.add_child(mesh)
		root.add_child(target)
		for _i in 30:
			await physics_frame
		OS.delay_msec(hitch)
		flash.call("flash", target)
		await process_frame  # the blow's own frame: it is drawn at the end of this one
		await process_frame
		var drawn := Time.get_ticks_usec()
		while mesh.material_overlay != null:
			await process_frame
		var shown := (Time.get_ticks_usec() - drawn) / 1000.0
		prints("a frame of", hitch, "ms, then a flash of", shown, "ms")
		failed = failed or shown < LEAST_MS
		target.queue_free()
	print("FAIL test_flash_after_a_hitch" if failed else "PASS test_flash_after_a_hitch")
	quit(1 if failed else 0)
