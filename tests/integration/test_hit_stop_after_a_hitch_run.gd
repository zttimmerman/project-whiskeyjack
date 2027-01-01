extends GdUnitTestSuite

# Runs tests/test_hit_stop_after_a_hitch.gd in a headless Godot of its own, on the real clock. The suites run at a fixed
# frame rate (tests/run.sh), where no frame is ever long.

const SCRIPT := "res://tests/test_hit_stop_after_a_hitch.gd"


func test_a_long_frame_doesnt_eat_the_hit_stop() -> void:
	var limit := [
		ProjectSettings.globalize_path("res://scripts/tools/godot_timeout.sh"), "GODOT_TIMEOUT_RUN", "60", SCRIPT
	]
	var godot := [
		OS.get_executable_path(), "--headless", "--path", ProjectSettings.globalize_path("res://"), "-s", SCRIPT
	]
	var output := []
	var code := OS.execute("bash", limit + godot, output, true)
	var text: String = "".join(output)
	assert_int(code).override_failure_message("%s exited %d:\n%s" % [SCRIPT, code, text]).is_equal(0)
	assert_str(text).contains("PASS test_hit_stop_after_a_hitch")
