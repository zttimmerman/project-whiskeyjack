extends GdUnitTestSuite

# What a motion review was made from (scripts/review/review_sources.gd): the SHA-256 of the model, the
# library and every clip the library references, which scripts/judge.py holds against the files on disk.
# A model whose import is older than its GLB is refused, because the review would draw the old mesh.

const ReviewSources := preload("res://scripts/review/review_sources.gd")
const MODEL := "res://assets/meshes/player.glb"
const LIBRARY := "res://data/animations/player_library.tres"


func test_the_model_library_and_its_clips_are_hashed() -> void:
	var files := ReviewSources.files(MODEL, LIBRARY, [])
	var by_role := {}
	for f: Dictionary in files:
		by_role.get_or_add(f["role"], []).append(f)
		assert_str(f["sha256"]).is_equal(FileAccess.get_sha256("res://" + f["path"]))
		assert_int(String(f["sha256"]).length()).is_equal(64)
	assert_str(by_role["model"][0]["path"]).is_equal("assets/meshes/player.glb")
	assert_str(by_role["library"][0]["path"]).is_equal("data/animations/player_library.tres")
	assert_array(by_role["clip"]).has_size(ResourceLoader.get_dependencies(LIBRARY).size())
	assert_str(by_role["clip"][0]["path"]).starts_with("data/animations/clips/")


func test_a_raw_pack_counts_as_the_library() -> void:
	var pack := "res://assets/animations/quaternius/UAL1_Standard.glb"
	var packs := ReviewSources.packs("UAL1:Death01=death_raw,UAL1:Idle=idle_raw", {"UAL1": pack, "UAL2": "unused"})
	assert_array(packs).is_equal([pack])
	assert_array(ReviewSources.packs("", {})).is_empty()
	var files := ReviewSources.files(MODEL, "", packs)
	assert_array(files.map(func(f): return f["role"])).is_equal(["model", "library"])


func test_an_import_older_than_its_glb_is_stale() -> void:
	assert_bool(ReviewSources.import_is_current(MODEL)).is_true()
	assert_bool(ReviewSources.import_is_current(MODEL, "0123456789abcdef0123456789abcdef")).is_false()
	assert_bool(ReviewSources.import_is_current("res://assets/meshes/no_such_mesh.glb")).is_false()
