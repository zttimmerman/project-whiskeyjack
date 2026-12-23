extends GdUnitTestSuite
## The capture-window helper stays off unless the quiet launcher asks for it

const QuietWindow := preload("res://scripts/debug/QuietWindow.gd")


func test_reads_the_launchers_size() -> void:
	assert_vector(QuietWindow.parse_size("1280x720")).is_equal(Vector2i(1280, 720))


func test_off_without_a_valid_size() -> void:
	for text: String in ["", "1", "axb", "0x720", "-1280x720", "1280x720x2"]:
		assert_vector(QuietWindow.parse_size(text)).is_equal(Vector2i.ZERO)
