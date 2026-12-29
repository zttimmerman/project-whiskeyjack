extends GdUnitTestSuite

# Level 1 built from the scripted crypt set (design bible §5, targets in §9; backlog level1-crypt-rebuild):
# - no KayKit piece is left;
# - what you see is what you collide with: every mesh on the level's navigation region belongs to a
#   static body whose collision spans the same bounds, and no blockout CSG is left;
# - placed pieces are never scaled, and no room shows the same wall face or neighbouring floor tile twice;
# - lvl_interior_ceiling: every walkable spot is roofed, corridors at 3.5–4.5 m and halls at 5–8 m;
# - lvl_bare_wall_run_max: no wall runs more than 8 m without a niche, pier, torch, prop or opening;
# - lvl_dressing_density: 1–3 dressing props per 10 m² in each room;
# - lvl_light_spacing: no stretch of the critical path longer than 12 m without a visible light source
#   (the user accepted denser spacing than the band's 8 m, 2026-09-30), and every local light sits on a
#   visible source (art bible → Rendering);
# - the side room off Corridor A (backlog level1-spoke-spacing, design bible §4 rhythm on a spoke): its
#   payoff, a pickup, is in plain sight from the corridor, and the player's interact ray reaches it.
# The level is instanced without entering the tree, so no gameplay script runs; transforms are composed
# up to the level root by hand.

const LEVEL := "res://scenes/world/Level1.tscn"
const CRITICAL_PATH := "res://tests/critical_paths/level1.json"
const REGION := "NavigationRegion3D"
const SET := "res://scenes/world/crypt/"
# Collision may differ from the visible bounds by this much per side (chamfers, raised blocks).
const BOUNDS_TOLERANCE_M := 0.15
# A wall's, floor's and ceiling's courses reach this far into the next piece (masonry.py TEETH), where that
# piece's collision is.
const TOOTH_M := 0.25
# Room floors (x, z, width, depth) inside the walls' faces, as laid out in Level1.tscn.
const ROOMS := {
	"start": Rect2(-6, -6, 12, 12),
	"central": Rect2(16, -8, 16, 16),
	"exit": Rect2(18, 18, 12, 12),
	"side": Rect2(0.5, -30, 16, 16),
}
# Corridor floors, the same way
const CORRIDORS := {
	"corridor A": Rect2(6, -2, 10, 4),
	"corridor B": Rect2(22, 8, 4, 10),
	"side passage": Rect2(6.5, -14, 4, 12),
}
const CORRIDOR_CEILING_M := [3.5, 4.5]
const HALL_CEILING_M := [5.0, 8.0]
# Along a hall's walls the ceiling steps down onto them, this far into the room
const CORBEL_M := 1.75
const CORBEL_FOOT_M := 3.9
const BARE_WALL_RUN_MAX_M := 8.0
# A prop this close to a wall's line stands against it; a torch or niche sits on it
const WALL_REACH_M := 1.8
const DRESSING_PER_10M2 := [1.0, 3.0]
# Wall-mounted props sit in the wall's thickness, just outside the floor rectangle.
const ROOM_MARGIN_M := 1.0
const LIGHT_SPACING_MAX_M := 12.0
# A light counts for the path when it's within this distance of it (lights hang on room walls).
const LIGHT_PATH_REACH_M := 7.0
const LIGHT_SOURCE_REACH_M := 1.0
const POTION := "res://data/items/potion_health.tres"
# Eye height on Corridor A's centreline at the side passage's mouth: where the fight there ends.
const SIDE_ROOM_SIGHT_FROM := Vector3(8.5, 1.6, 0.0)
# Player.interact() casts forward from 0.8 m above the player's origin (0.95 m on the floor).
const INTERACT_RAY_HEIGHT_M := 1.75

var _level: Node3D


func before_test() -> void:
	_level = (load(LEVEL) as PackedScene).instantiate()


func after_test() -> void:
	if is_instance_valid(_level):
		_level.free()


# Every mesh on the navigation region is inside a StaticBody3D whose collision shapes span the same
# box as its meshes (no walk-through walls, no invisible walls), and the CSG blockout is gone.
func test_level1_collision_matches_visible() -> void:
	var region: Node3D = _level.get_node(REGION)
	var ceilings := _level.get_node_or_null("Ceilings")
	assert_object(ceilings).override_failure_message("Level1 has no Ceilings").is_not_null()
	var csg := region.find_children("*", "CSGShape3D", true, false)
	assert_array(csg.map(func(n: Node) -> String: return str(region.get_path_to(n)))).is_empty()
	var shown := region.find_children("*", "GeometryInstance3D", true, false)
	if ceilings:
		shown += ceilings.find_children("*", "GeometryInstance3D", true, false)
	for mesh: Node in shown:
		if _in_fire(mesh):
			continue
		(
			assert_object(_static_body_of(mesh, _level))
			. override_failure_message("%s has no StaticBody3D, so it can be walked through" % _level.get_path_to(mesh))
			. is_not_null()
		)
	var bodies := region.find_children("*", "StaticBody3D", true, false)
	if ceilings:
		bodies += ceilings.find_children("*", "StaticBody3D", true, false)
	assert_int(bodies.size()).is_greater(0)
	for body: Node in bodies:
		var what := str(_level.get_path_to(body))
		var toothed := ["Walls", "Floors", "Ceilings"].has(str(body.get_parent().name))
		var along := _level_xform(body).basis.x.abs().max_axis_index()
		var seen := _visible_bounds(body)
		var solid := _collision_bounds(body)
		assert_bool(seen.has_volume()).override_failure_message("%s shows nothing (an invisible wall)" % what).is_true()
		assert_bool(solid.has_volume()).override_failure_message("%s has no box or cylinder collision" % what).is_true()
		for axis in 3:
			var d_min := absf(seen.position[axis] - solid.position[axis])
			var d_max := absf(seen.end[axis] - solid.end[axis])
			(
				assert_float(maxf(d_min, d_max))
				. override_failure_message(
					(
						"%s: collision %s vs visible %s differ by %.2f m on axis %d"
						% [what, solid, seen, maxf(d_min, d_max), axis]
					)
				)
				. is_less_equal(TOOTH_M if toothed and axis == along else BOUNDS_TOLERANCE_M)
			)


func test_level1_has_no_kaykit_piece() -> void:
	for node: Node in _level.find_children("*", "", true, false):
		assert_str(node.scene_file_path).not_contains("kaykit").not_contains("/kit/")


# Nothing beside the crypt set may predate it: every mesh in the dressing comes from a scripted piece
func test_level1_dressing_is_all_scripted() -> void:
	for mesh: Node in _level.get_node(REGION + "/Dressing").find_children("*", "MeshInstance3D", true, false):
		if _in_fire(mesh):
			continue
		var from := mesh
		while from != _level and not from.scene_file_path.begins_with("res://assets/meshes/"):
			from = from.get_parent()
		(
			assert_str(from.scene_file_path.get_file())
			. override_failure_message("%s isn't a crypt piece" % _level.get_path_to(mesh))
			. starts_with("crypt_")
		)


func test_level1_pieces_unscaled() -> void:
	var pieces := _level.find_children("*", "Node3D", true, false).filter(
		func(n: Node) -> bool: return n.scene_file_path.begins_with(SET)
	)
	assert_int(pieces.size()).is_greater(0)
	for piece: Node3D in pieces:
		var scale := _level_xform(piece).basis.get_scale()
		(
			assert_vector(scale)
			. override_failure_message("%s is scaled %s" % [_level.get_path_to(piece), scale])
			. is_equal_approx(Vector3.ONE, Vector3.ONE * 0.001)
		)


# lvl_interior_ceiling: over every half metre of floor there is a ceiling piece, and the lowest one there hangs
# at the design bible's height. A hall may step down to CORBEL_FOOT_M on its walls, over the last CORBEL_M.
func test_lvl_interior_ceiling() -> void:
	var roofs := _ceiling_bounds()
	assert_int(roofs.size()).is_greater(0)
	if roofs.is_empty():
		return
	for space: String in CORRIDORS:
		_assert_ceiling(space, _grid(CORRIDORS[space]), roofs, CORRIDOR_CEILING_M)
	for space: String in ROOMS:
		var middle: Rect2 = (ROOMS[space] as Rect2).grow(-CORBEL_M)
		var points := _grid(ROOMS[space])
		var inner := points.filter(func(at: Vector2) -> bool: return middle.has_point(at))
		_assert_ceiling(space, inner, roofs, HALL_CEILING_M)
		_assert_ceiling(space, points, roofs, [CORBEL_FOOT_M, HALL_CEILING_M[1]])


# lvl_bare_wall_run_max: along each wall, the longest stretch between breaks. Breaks are its ends (a corner or an
# opening) and every niche, pier, pillar, torch and prop on or against it.
func test_lvl_bare_wall_run_max() -> void:
	var breaks: Array[Vector2] = []
	for group in [REGION + "/Pillars", REGION + "/CorridorPillars", REGION + "/Piers", REGION + "/Dressing", "Torches"]:
		for child in _level.get_node(group).get_children():
			if child is Node3D and not child is Light3D:
				var at := _level_xform(child).origin
				breaks.append(Vector2(at.x, at.z))
	for wall in _pieces("Walls"):
		if "Niche" in wall.scene_file_path or "Doorway" in wall.scene_file_path:
			var at := _level_xform(wall).origin
			breaks.append(Vector2(at.x, at.z))
	var spaces := ROOMS.duplicate()
	spaces.merge(CORRIDORS)
	for space: String in spaces:
		var r: Rect2 = spaces[space]
		var corners := [r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)]
		for i in 4:
			var from: Vector2 = corners[i]
			var to: Vector2 = corners[(i + 1) % 4]
			var marks: Array[float] = [0.0, from.distance_to(to)]
			for at in breaks:
				var q := Geometry2D.get_closest_point_to_segment(at, from, to)
				if q.distance_to(at) <= WALL_REACH_M:
					marks.append(from.distance_to(q))
			marks.sort()
			for k in range(1, marks.size()):
				(
					assert_float(marks[k] - marks[k - 1])
					. override_failure_message("%s, %s to %s: %.1f m bare" % [space, from, to, marks[k] - marks[k - 1]])
					. is_less_equal(BARE_WALL_RUN_MAX_M)
				)


# Walls have two different faces; no room shows one twice. The face is told by which side the room is on.
func test_no_room_repeats_a_wall_face() -> void:
	for room: String in ROOMS:
		var rect: Rect2 = ROOMS[room]
		var centre := Vector3(rect.get_center().x, 0, rect.get_center().y)
		var seen := {}
		for wall in _pieces("Walls"):
			var xform := _level_xform(wall)
			if not rect.grow(0.5).has_point(Vector2(xform.origin.x, xform.origin.z)):
				continue
			var front := (centre - xform.origin).dot(xform.basis.z) > 0
			var face := "%s %s" % [wall.scene_file_path.get_file(), "front" if front else "back"]
			(
				assert_bool(seen.has(face))
				. override_failure_message("%s: %s repeats %s (%s)" % [room, wall.name, seen.get(face), face])
				. is_false()
			)
			seen[face] = wall.name
		assert_int(seen.size()).override_failure_message("%s shows %d walls" % [room, seen.size()]).is_greater(8)


# No two neighbouring floor tiles, crates, barrels or pillars are the same piece the same way round
func test_neighbouring_pieces_differ() -> void:
	for group: Array in [["Floors", 4.6], ["Dressing", 2.2], ["Pillars", 7.0]]:
		var pieces := _pieces(group[0])
		for i in pieces.size():
			for j in i:
				var a := _level_xform(pieces[i])
				var b := _level_xform(pieces[j])
				if pieces[i].scene_file_path != pieces[j].scene_file_path or a.origin.distance_to(b.origin) > group[1]:
					continue
				var turned: bool = group[0] == "Floors" and a.basis.x.dot(b.basis.x) < 0.9
				(
					assert_bool(turned)
					. override_failure_message("%s and %s are the same piece" % [pieces[i].name, pieces[j].name])
					. is_true()
				)


# BaseEnemy looks the player up in its _ready, so an enemy placed before him in the scene never fights
func test_enemies_come_after_the_player() -> void:
	var player := _level.get_node("Player")
	var enemies := _level.get_children().filter(func(n: Node) -> bool: return n.scene_file_path.contains("/enemies/"))
	assert_int(enemies.size()).is_equal(7)
	for enemy: Node in enemies:
		assert_int(enemy.get_index()).override_failure_message(enemy.name).is_greater(player.get_index())


# lvl_dressing_density: 1–3 dressing props per 10 m² of floor in each room (crates, barrels, pillars,
# torches, racks: the children of the region's Dressing and Pillars groups and of Torches).
func test_lvl_dressing_density() -> void:
	var props: Array[Node3D] = []
	for group in [REGION + "/Dressing", REGION + "/Pillars", "Torches"]:
		var parent := _level.get_node_or_null(group)
		assert_object(parent).override_failure_message("Level1 has no %s" % group).is_not_null()
		if parent == null:
			return
		for child in parent.get_children():
			if child is Node3D and not child is Light3D:
				props.append(child)
	for room: String in ROOMS:
		var rect: Rect2 = ROOMS[room]
		var grown := rect.grow(ROOM_MARGIN_M)
		var count := 0
		for prop in props:
			var at := _level_xform(prop).origin
			if grown.has_point(Vector2(at.x, at.z)):
				count += 1
		var density := count / (rect.get_area() / 10.0)
		(
			assert_float(density)
			. override_failure_message(
				"%s room: %d props on %.0f m² is %.2f per 10 m²" % [room, count, rect.get_area(), density]
			)
			. is_between(DRESSING_PER_10M2[0], DRESSING_PER_10M2[1])
		)


# lvl_light_spacing: along the critical path, no stretch longer than 12 m without a visible light
# source, counting from the spawn and up to the exit.
func test_lvl_light_spacing() -> void:
	var path := _critical_path()
	var total := 0.0
	for i in range(1, path.size()):
		total += path[i - 1].distance_to(path[i])
	var marks: Array[float] = [0.0, total]
	for light in _level_lights():
		var at := _level_xform(light).origin
		var hit := _project(path, Vector2(at.x, at.z))
		if hit.y <= LIGHT_PATH_REACH_M:
			marks.append(hit.x)
	marks.sort()
	for i in range(1, marks.size()):
		(
			assert_float(marks[i] - marks[i - 1])
			. override_failure_message(
				(
					"%.1f m without a light between %.1f and %.1f m along the path"
					% [marks[i] - marks[i - 1], marks[i - 1], marks[i]]
				)
			)
			. is_less_equal(LIGHT_SPACING_MAX_M)
		)


# Art bible → Rendering: local lights only on visible sources. Every OmniLight3D in the level sits within 1 m of a
# visible fire.
func test_level1_lights_on_visible_sources() -> void:
	var fires := _level.find_children("*", "Node3D", true, false).filter(
		func(n: Node) -> bool: return n.is_in_group("fire")
	)
	for light in _level_lights():
		var at := _level_xform(light).origin
		var nearest := INF
		for fire: Node3D in fires:
			nearest = minf(nearest, at.distance_to(_level_xform(fire).origin))
		(
			assert_float(nearest)
			. override_failure_message("%s is %.2f m from the nearest fire" % [_level.get_path_to(light), nearest])
			. is_less_equal(LIGHT_SOURCE_REACH_M)
		)


# The side room's payoff is a pickup holding a potion, inside the side room, in plain sight from
# Corridor A (no wall, pillar or prop on the line from the corridor to it), and the player's interact
# ray, cast at chest height, reaches its collision.
func test_level1_side_room_payoff_in_sight() -> void:
	var pickups := _level.find_children("*", "", true, false).filter(
		func(n: Node) -> bool: return n.is_in_group("pickup")
	)
	assert_int(pickups.size()).override_failure_message("Level1 has %d pickups" % pickups.size()).is_equal(1)
	if pickups.size() != 1:
		return
	var pickup: Node3D = pickups[0]
	assert_str((pickup.get("item") as Item).resource_path if pickup.get("item") else "").is_equal(POTION)
	var at := _level_xform(pickup).origin
	assert_bool(ROOMS.side.has_point(Vector2(at.x, at.z))).override_failure_message("pickup at %s" % at).is_true()
	var target := at + Vector3.UP * 0.15
	var region: Node3D = _level.get_node(REGION)
	for body: Node in region.find_children("*", "StaticBody3D", true, false):
		var solid := _collision_bounds(body)
		(
			assert_bool(solid.intersects_segment(SIDE_ROOM_SIGHT_FROM, target) != null)
			. override_failure_message("%s blocks the view of the pickup" % region.get_path_to(body))
			. is_false()
		)
	var reach := _collision_bounds(pickup)
	(
		assert_bool(reach.position.y <= INTERACT_RAY_HEIGHT_M and reach.end.y >= INTERACT_RAY_HEIGHT_M)
		. override_failure_message(
			"pickup collision %s misses the interact ray at %.2f m" % [reach, INTERACT_RAY_HEIGHT_M]
		)
		. is_true()
	)


# The occluders hide what the walls hide and no more: none reaches past the wall it stands in, into a room, a corridor
# or an opening, where it would make visible things vanish
func test_level1_occluders_stay_inside_the_walls() -> void:
	var walls := _pieces("Walls").map(_visible_bounds)
	walls.append_array(_pieces("Piers").map(_visible_bounds))
	walls.append_array(_level.get_node("Ceilings").get_children().map(_visible_bounds))
	var occluders := _level.get_node("Occluders").get_children()
	assert_int(occluders.size()).is_greater(20)
	for occluder: OccluderInstance3D in occluders:
		var size := (occluder.occluder as BoxOccluder3D).size
		var along := Vector3.RIGHT if size.x > size.z else Vector3.BACK
		for i in range(-10, 11):
			for y: float in [-0.4, 0.0, 0.4]:
				var at := occluder.position + along * size.dot(along) * 0.049 * i + Vector3.UP * size.y * y
				var covered := walls.any(func(box: AABB) -> bool: return box.grow(0.05).has_point(at))
				assert_bool(covered).override_failure_message("%s: nothing solid at %s" % [occluder.name, at]).is_true()


# The level's local lights: all but the player's fill light
func _level_lights() -> Array[Node3D]:
	var lights: Array[Node3D] = []
	for light in _level.find_children("*", "OmniLight3D", true, false):
		if not _level.get_node("Player").is_ancestor_of(light):
			lights.append(light)
	return lights


func _pieces(group: String) -> Array[Node3D]:
	var out: Array[Node3D] = []
	for child in _level.get_node(REGION + "/" + group).get_children():
		out.append(child as Node3D)
	return out


func _ceiling_bounds() -> Array[AABB]:
	var out: Array[AABB] = []
	var parent := _level.get_node_or_null("Ceilings")
	if parent:
		for piece in parent.get_children():
			out.append(_collision_bounds(piece))
	return out


# Points every 0.5 m over a floor rectangle, 0.25 m in from its edges
func _grid(rect: Rect2) -> Array[Vector2]:
	var out: Array[Vector2] = []
	for i in int(rect.size.x * 2):
		for j in int(rect.size.y * 2):
			out.append(rect.position + Vector2(i + 0.5, j + 0.5) * 0.5)
	return out


# The lowest ceiling over each point is within the band; reports the first point that isn't
func _assert_ceiling(space: String, points: Array[Vector2], roofs: Array[AABB], band: Array) -> void:
	for at in points:
		var low := INF
		for roof in roofs:
			if roof.position.x <= at.x and at.x <= roof.end.x and roof.position.z <= at.y and at.y <= roof.end.z:
				low = minf(low, roof.position.y)
		(
			assert_float(low)
			. override_failure_message("%s at %s: ceiling at %.2f m, not %s" % [space, at, low, band])
			. is_between(band[0], band[1])
		)
		if low < band[0] or low > band[1]:
			return


func _in_fire(node: Node) -> bool:
	while node != null and node != _level:
		if node.is_in_group("fire"):
			return true
		node = node.get_parent()
	return false


func _critical_path() -> Array[Vector2]:
	var spec: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(CRITICAL_PATH))
	var points: Array[Vector2] = []
	for waypoint: Dictionary in spec.waypoints:
		points.append(Vector2(waypoint.position[0], waypoint.position[2]))
	return points


# (distance along the path, distance from it) of the path point nearest to `p`
func _project(path: Array[Vector2], p: Vector2) -> Vector2:
	var best := Vector2(0.0, INF)
	var along := 0.0
	for i in range(1, path.size()):
		var a := path[i - 1]
		var b := path[i]
		var q := Geometry2D.get_closest_point_to_segment(p, a, b)
		var d := p.distance_to(q)
		if d < best.y:
			best = Vector2(along + a.distance_to(q), d)
		along += a.distance_to(b)
	return best


func _static_body_of(node: Node, stop: Node) -> StaticBody3D:
	var at := node.get_parent()
	while at != null and at != stop:
		if at is StaticBody3D:
			return at
		at = at.get_parent()
	return null


func _level_xform(node: Node) -> Transform3D:
	var xform := Transform3D.IDENTITY
	var at := node
	while at != null and at != _level:
		if at is Node3D:
			xform = (at as Node3D).transform * xform
		at = at.get_parent()
	return xform


func _visible_bounds(body: Node) -> AABB:
	var bounds := AABB()
	for mesh in body.find_children("*", "MeshInstance3D", true, false):
		if _in_fire(mesh):
			continue
		bounds = _merge(bounds, _level_xform(mesh) * (mesh as MeshInstance3D).get_aabb())
	return bounds


func _collision_bounds(body: Node) -> AABB:
	var bounds := AABB()
	for node in body.find_children("*", "CollisionShape3D", true, false):
		var shape := (node as CollisionShape3D).shape
		var local := AABB()
		if shape is BoxShape3D:
			var size: Vector3 = (shape as BoxShape3D).size
			local = AABB(-size / 2.0, size)
		elif shape is CylinderShape3D:
			var r: float = (shape as CylinderShape3D).radius
			var h: float = (shape as CylinderShape3D).height
			local = AABB(Vector3(-r, -h / 2.0, -r), Vector3(2.0 * r, h, 2.0 * r))
		else:
			continue
		bounds = _merge(bounds, _level_xform(node) * local)
	return bounds


func _merge(a: AABB, b: AABB) -> AABB:
	return b if not a.has_volume() else a.merge(b)
