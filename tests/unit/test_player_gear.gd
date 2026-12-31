extends GdUnitTestSuite

# What the hero wears is what his slots say (scenes/player/GearModel.gd), in the game and in the menu's picture,
# drawn as one surface whatever he wears.

const PLAYER := "res://scenes/player/Player.tscn"
const HeroView := preload("res://scenes/ui/HeroView.gd")
const TRIANGLES_MOST := 20000  # docs/art-bible.md, the dressed hero

var player: CharacterBody3D
var model: Node3D


func before_test() -> void:
	# Its own stats and pack: every Player.tscn shares the scene's, which another suite's player may have changed
	player = (ResourceLoader.load(PLAYER, "", ResourceLoader.CACHE_MODE_IGNORE) as PackedScene).instantiate()
	player.stats = player.stats.duplicate()
	player.inventory = Inventory.new()
	auto_free(player)
	add_child(player)
	model = player.get_node("PlayerModel")
	await get_tree().process_frame


func _item(id: String) -> Item:
	for item: Item in player.inventory.items:
		if item.id == id:
			return item
	return null


func _drawn(of: Node) -> Array[Node]:
	return of.find_children("*", "MeshInstance3D", true, false).filter(
		func(mesh: MeshInstance3D) -> bool: return mesh.visible and mesh.skin != null
	)


func test_he_starts_dressed() -> void:
	assert_array(model.get_worn()).contains_exactly_in_any_order(
		["gear_gambeson", "gear_trousers", "gear_greaves", "gear_belt"]
	)
	# The clothes make up what his own defence was before he could take them off
	assert_int(player.stats.defense).is_equal(5)


func test_equipping_shows_the_piece_and_unequipping_takes_it_off() -> void:
	player.inventory.equip_item(_item("tunic_wool"), player.stats)
	assert_array(model.get_worn()).contains(["gear_tunic", "gear_belt"]).not_contains(["gear_gambeson"])
	player.inventory.unequip_item("chest", player.stats)
	assert_array(model.get_worn()).contains_exactly_in_any_order(["gear_trousers", "gear_greaves"])


func test_he_is_one_surface_in_any_clothes_and_inside_his_budget() -> void:
	for chest: String in ["gambeson", "tunic_wool", ""]:
		if chest:
			player.inventory.equip_item(_item(chest), player.stats)
		else:
			player.inventory.unequip_item("chest", player.stats)
		var drawn := _drawn(model)
		assert_int(drawn.size()).is_equal(1)
		var mesh := (drawn[0] as MeshInstance3D).mesh as ArrayMesh
		assert_int(mesh.get_surface_count()).is_equal(1)
		assert_float(mesh.surface_get_array_index_len(0) / 3.0).is_between(6000.0, float(TRIANGLES_MOST))


# The gambeson's standing collar has no room for his full neck under the hood
func test_a_slimmer_neck_stands_in_inside_a_standing_collar_only() -> void:
	assert_array(model.get_shown_regions()).contains(["collar_neck"]).not_contains(["neck"])
	player.inventory.equip_item(_item("tunic_wool"), player.stats)
	assert_array(model.get_shown_regions()).contains(["neck"]).not_contains(["collar_neck"])
	player.inventory.unequip_item("chest", player.stats)
	assert_array(model.get_shown_regions()).contains(["neck"]).not_contains(["collar_neck"])


func test_the_fill_light_reaches_what_he_wears() -> void:
	assert_int((_drawn(model)[0] as MeshInstance3D).layers).is_equal(3)


# Joining the pieces relies on it
func test_every_piece_has_the_bodys_bones_in_order() -> void:
	var pieces: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/gear/pieces.json"))
	for piece: String in pieces:
		assert_bool(model.fits(piece)).override_failure_message(piece).is_true()


func test_the_menus_picture_wears_the_same() -> void:
	var view: TextureRect = auto_free(HeroView.new())
	add_child(view)
	player.inventory.equip_item(_item("tunic_wool"), player.stats)
	view.show_model(player)
	assert_object((_drawn(view)[0] as MeshInstance3D).mesh).is_same((_drawn(model)[0] as MeshInstance3D).mesh)
