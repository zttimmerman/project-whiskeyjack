extends GdUnitTestSuite

# The scripted crypt room (backlog scripted-crypt-set): one walkable room built only from the scripted set.
# - no KayKit piece anywhere in it;
# - no wall face is shown twice (a repeated niche or crack was the trial's weak point), and no two neighbouring
#   floor tiles are the same piece the same way round;
# - what you see is what you collide with, and no piece is scaled;
# - doorways are 2.2-3 m clear (design bible section 5), and every local light sits on a visible fire;
# - the navmesh reaches the raised end and the room past the doorway.
# The room is instanced without entering the tree; transforms are composed up to its root by hand.

const ROOM := "res://scenes/world/crypt/CryptRoom.tscn"
const NAVMESH := "res://scenes/world/crypt/CryptRoom_navmesh.tres"
const REGION := "NavigationRegion3D"
const SET := "res://scenes/world/crypt/"
const BOUNDS_TOLERANCE_M := 0.15
# A wall's and floor's courses reach this far into the next bay (masonry.py TEETH), where that bay's collision is.
const TOOTH_M := 0.25
const DOORWAY_M := [2.2, 3.0]
const LIGHT_SOURCE_REACH_M := 1.0
const DAIS_POINT := Vector3(0, 1, 8)
const VESTIBULE_POINT := Vector3(8, 0, 0)
const START_POINT := Vector3(0, 0, 2.5)

var _room: Node3D


func before_test() -> void:
	_room = (load(ROOM) as PackedScene).instantiate()


func after_test() -> void:
	if is_instance_valid(_room):
		_room.free()


func test_no_kaykit_piece() -> void:
	for node: Node in _room.find_children("*", "", true, false):
		assert_str(node.scene_file_path).not_contains("kaykit").not_contains("/kit/")


# Walls have two different faces. The room shows one side of each: the side towards its middle.
func test_no_wall_face_is_shown_twice() -> void:
	var seen := {}
	var walls := 0
	for piece in _pieces("Walls"):
		walls += 1
		var xform := _room_xform(piece)
		var middle := Vector3(8, 0, 0) if xform.origin.x > 6.5 else Vector3(0, 0, 2)
		var front := (middle - xform.origin).dot(xform.basis.z) > 0
		var face := "%s %s" % [piece.scene_file_path, "front" if front else "back"]
		(
			assert_bool(seen.has(face))
			. override_failure_message("%s repeats %s (%s)" % [piece.name, seen.get(face), face])
			. is_false()
		)
		seen[face] = piece.name
	assert_int(walls).is_greater_equal(12)


func test_neighbouring_floor_tiles_differ() -> void:
	var tiles := _pieces("Floors")
	assert_int(tiles.size()).is_greater_equal(12)
	for a in tiles:
		for b in tiles:
			var gap := _room_xform(a).origin.distance_to(_room_xform(b).origin)
			if a == b or gap > 5.7:
				continue
			var same := a.scene_file_path == b.scene_file_path
			same = same and _room_xform(a).basis.x.dot(_room_xform(b).basis.x) > 0.9
			assert_bool(same).override_failure_message("%s and %s are the same tile" % [a.name, b.name]).is_false()


func test_collision_matches_visible() -> void:
	var bodies := _room.get_node(REGION).find_children("*", "StaticBody3D", true, false)
	assert_int(bodies.size()).is_greater(20)
	for body: Node3D in bodies:
		assert_vector(_room_xform(body).basis.get_scale()).is_equal_approx(Vector3.ONE, Vector3.ONE * 0.001)
		var seen := _bounds(body, "MeshInstance3D")
		var solid := _bounds(body, "CollisionShape3D")
		var along := _room_xform(body).basis.x.abs().max_axis_index()
		var toothed := ["Walls", "Floors"].has(str(body.get_parent().name))
		for axis in 3:
			var off := maxf(absf(seen.position[axis] - solid.position[axis]), absf(seen.end[axis] - solid.end[axis]))
			(
				assert_float(off)
				. override_failure_message("%s: collision %s, visible %s" % [body.name, solid, seen])
				. is_less_equal(TOOTH_M if toothed and axis == along else BOUNDS_TOLERANCE_M)
			)


func test_lvl_doorway_width() -> void:
	var doors := _pieces("Walls").filter(func(p: Node) -> bool: return "Doorway" in p.scene_file_path)
	assert_int(doors.size()).is_equal(1)
	var inner := [-INF, INF]
	for shape: CollisionShape3D in doors[0].find_children("*", "CollisionShape3D", true, false):
		var box := shape.shape as BoxShape3D
		if shape.position.y - box.size.y / 2 > 1.8:
			continue  # the lintel
		if shape.position.x < 0:
			inner[0] = maxf(inner[0], shape.position.x + box.size.x / 2)
		else:
			inner[1] = minf(inner[1], shape.position.x - box.size.x / 2)
	assert_float(inner[1] - inner[0]).is_between(DOORWAY_M[0], DOORWAY_M[1])


func test_every_light_has_a_visible_fire() -> void:
	var fires := _room.find_children("*", "", true, false).filter(func(n: Node) -> bool: return n.is_in_group("fire"))
	var lights := _room.find_children("*", "OmniLight3D", true, false)
	assert_int(lights.size()).is_greater_equal(4)
	for light: Node3D in lights:
		if _room.get_node("Player").is_ancestor_of(light):
			continue  # his fill light (art bible, Rendering)
		var at := _room_xform(light).origin
		var near := fires.any(
			func(f: Node3D) -> bool: return _room_xform(f).origin.distance_to(at) <= LIGHT_SOURCE_REACH_M
		)
		assert_bool(near).override_failure_message("%s lights nothing you can see" % light.name).is_true()


# BaseEnemy looks the player up in its _ready, so an enemy placed before him in the scene never fights
func test_enemies_come_after_the_player() -> void:
	var player := _room.get_node("Player")
	var enemies := _room.find_children("Enemy*", "CharacterBody3D", false, false)
	assert_int(enemies.size()).is_equal(2)
	for enemy: Node in enemies:
		assert_int(enemy.get_index()).override_failure_message(enemy.name).is_greater(player.get_index())


func test_navmesh_reaches_every_part() -> void:
	var navmesh := load(NAVMESH) as NavigationMesh
	var map := NavigationServer3D.map_create()
	NavigationServer3D.map_set_cell_size(map, navmesh.cell_size)
	NavigationServer3D.map_set_cell_height(map, navmesh.cell_height)
	NavigationServer3D.map_set_active(map, true)
	var region := NavigationServer3D.region_create()
	NavigationServer3D.region_set_map(region, map)
	NavigationServer3D.region_set_navigation_mesh(region, navmesh)
	for i in 60:  # the server builds the map on the physics step
		await get_tree().physics_frame
		if (
			NavigationServer3D.map_get_iteration_id(map) > 0
			and NavigationServer3D.map_get_closest_point_owner(map, START_POINT).is_valid()
		):
			break
	for goal: Vector3 in [DAIS_POINT, VESTIBULE_POINT]:
		var path := NavigationServer3D.map_get_path(map, START_POINT, goal, true)
		assert_int(path.size()).is_greater(1)
		if path.size() > 1:
			assert_float(path[-1].distance_to(goal)).is_less(0.6)
	NavigationServer3D.free_rid(region)
	NavigationServer3D.free_rid(map)


func _pieces(group: String) -> Array[Node3D]:
	var out: Array[Node3D] = []
	for child in _room.get_node(REGION + "/" + group).get_children():
		out.append(child as Node3D)
	return out


func _room_xform(node: Node3D) -> Transform3D:
	var out := Transform3D.IDENTITY
	var at: Node = node
	while at != _room:
		if at is Node3D:
			out = (at as Node3D).transform * out
		at = at.get_parent()
	return out


func _bounds(body: Node3D, type: String) -> AABB:
	var out := AABB()
	for node: Node3D in body.find_children("*", type, true, false):
		if _in_fire(node):
			continue
		var local := AABB()
		if node is MeshInstance3D:
			local = (node as MeshInstance3D).get_aabb()
		elif (node as CollisionShape3D).shape is BoxShape3D:
			var size := ((node as CollisionShape3D).shape as BoxShape3D).size
			local = AABB(-size / 2, size)
		else:
			var round_shape := (node as CollisionShape3D).shape as CylinderShape3D
			var size := Vector3(round_shape.radius * 2, round_shape.height, round_shape.radius * 2)
			local = AABB(-size / 2, size)
		var placed := _room_xform(node) * local
		out = placed if not out.has_volume() else out.merge(placed)
	return out


func _in_fire(node: Node) -> bool:
	while node != _room:
		if node.is_in_group("fire"):
			return true
		node = node.get_parent()
	return false
