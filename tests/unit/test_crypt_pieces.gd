extends GdUnitTestSuite

# The scripted set's lit candles (scenes/world/crypt/CryptCandles*.tscn): a flame stands on every candle, on its wick,
# not beside it. The candles' places come from scripts/scripted_props/generators/candles.py.

const CANDLES := {
	"res://scenes/world/crypt/CryptCandlesA.tscn": 5,
	"res://scenes/world/crypt/CryptCandlesB.tscn": 3,
}
const WICK_M := 0.02


func test_every_candle_burns_on_its_wick() -> void:
	for path: String in CANDLES:
		var scene: Node3D = auto_free((load(path) as PackedScene).instantiate())
		var flames := scene.get_children().filter(func(n: Node) -> bool: return str(n.name).begins_with("Flame"))
		assert_int(flames.size()).is_equal(CANDLES[path])
		var mesh: MeshInstance3D = scene.get_node("Mesh").find_children("*", "MeshInstance3D", true, false)[0]
		var points := mesh.mesh.get_faces()
		for flame: Node3D in flames:
			var top := -INF
			for p in points:
				if Vector2(p.x - flame.position.x, p.z - flame.position.z).length() < WICK_M:
					top = maxf(top, p.y)
			assert_float(flame.position.y).is_between(top - WICK_M, top + 0.002)
