extends SceneTree

# Does a hit still stop time (GameManager.trigger_hit_stop) when the frame of the blow, or the one before it, is a long
# one? On the real clock, which the suites' --fixed-fps leaves out, so
# tests/integration/test_hit_stop_after_a_hitch_run.gd runs this on its own:
#   godot --headless --path . -s tests/test_hit_stop_after_a_hitch.gd
# Exit code: 0 pass, 1 fail.

const ASKED: Array[float] = [0.06, 0.12]  # design bible §3: a light blow and a heavy
const HITCHES_MS: Array[int] = [0, 40, 110]
# At a steady 60 frames a second it's on screen 10 ms less than asked, because it ends on a frame: 50 and 110 ms. A
# long frame may cost it one more, since the next is rushed to catch up. 3 ms are for the clock
const SHORT_BY_MS := 10.0 + 1000.0 / 60.0 + 3.0


func _initialize() -> void:
	Engine.max_fps = 60  # headless, nothing else holds it to a steady rate
	_run()


func _run() -> void:
	await process_frame
	var manager := root.get_node("GameManager")
	var failed := false
	for asked in ASKED:
		for before: bool in [false, true]:
			for hitch in HITCHES_MS:
				for _i in 30:
					await physics_frame
				OS.delay_msec(hitch)
				if before:
					await physics_frame  # the long frame is over, and the blow lands in the next
				manager.call("trigger_hit_stop", asked)
				await process_frame  # the blow's own frame: it is drawn at the end of this one
				await process_frame
				var drawn := Time.get_ticks_usec()
				while Engine.time_scale == 0.0:
					await process_frame
				var held := (Time.get_ticks_usec() - drawn) / 1000.0
				var place := "before" if before else "of"
				prints(
					"asked", asked * 1000, "ms, the frame", place, "the blow", hitch, "ms longer: on screen for", held
				)
				failed = failed or held < asked * 1000.0 - SHORT_BY_MS
	print("FAIL test_hit_stop_after_a_hitch" if failed else "PASS test_hit_stop_after_a_hitch")
	quit(1 if failed else 0)
