extends "res://scenes/items/ItemPickup.gd"

## An item the player dropped from his inventory. He takes it back with interact, as any pickup. It blocks nobody (its
## layer is one no body collides with), and SaveManager saves every node in GROUP, since it isn't in the scene file.

const GearModel := preload("res://scenes/player/GearModel.gd")
const NO_MODEL := preload("res://assets/meshes/crypt_case.glb")
const WorldRay := preload("res://scripts/combat/WorldRay.gd")
const SCENE := "res://scenes/items/DroppedItem.tscn"
const GROUP := &"dropped_item"
const DISTANCE := 0.8  # metres in front of him
const SPREAD_DEG: Array[float] = [0.0, 40.0, -40.0, 80.0, -80.0, 120.0, -120.0, 180.0]
const SPACING := 0.35  # between two dropped items
const TOO_THIN_TO_STAND := 0.5  # a thing this much shallower than it's tall lies on its back
const LYING_TURN := deg_to_rad(40.0)
const OFF_THE_FLOOR := 0.005
const FLOOR_BELOW := 2.0  # the floor is looked for this far under his middle: a step down, never a pit


func _ready() -> void:
	var look := _look()
	look.name = "Look"
	add_child(look)
	var mesh := look.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
	var box := (
		(look.transform.affine_inverse() * global_transform.affine_inverse() * mesh.global_transform) * mesh.get_aabb()
	)
	if box.size.z < TOO_THIN_TO_STAND * box.size.y:
		look.basis = Basis(Vector3.UP, LYING_TURN) * Basis(Vector3.RIGHT, -PI / 2) * look.basis  # on its back
	box = look.transform * box
	look.position -= Vector3(box.get_center().x, box.position.y - OFF_THE_FLOOR, box.get_center().z)


# The item's own model as it was made, or a small case for one without
func _look() -> Node3D:
	if item and item.model:
		return item.model.instantiate()
	if item and item.held:
		var held := item.held.instantiate()
		(held.get_child(0) as Node3D).transform = Transform3D.IDENTITY  # it's turned for his hand
		return held
	if item and item.gear:
		return (load(GearModel.MESHES % item.gear) as PackedScene).instantiate()
	var case: Node3D = NO_MODEL.instantiate()
	case.scale = Vector3.ONE * 0.6
	return case


## Lays `dropped_item` on the floor in front of `player`, beside what already lies there
static func drop(dropped_item: Item, player: Node3D) -> Node3D:
	return place(dropped_item, player.get_parent(), _free_spot(player))


static func place(dropped_item: Item, parent: Node, at: Vector3) -> Node3D:
	var node: Node3D = (load(SCENE) as PackedScene).instantiate()
	node.set("item", dropped_item)
	parent.add_child(node, true)
	node.global_position = at
	return node


static func _free_spot(player: Node3D) -> Vector3:
	var space := player.get_world_3d().direct_space_state
	var query := WorldRay.make_query()
	var middle := player.global_position
	var forward := (-player.global_basis.z * Vector3(1, 0, 1)).normalized()
	var fallback := Vector3.INF
	for degrees in SPREAD_DEG:
		var way := forward.rotated(Vector3.UP, deg_to_rad(degrees))
		# A little further than it lands, so it isn't half in a wall
		if not WorldRay.is_clear(space, query, middle, middle + way * (DISTANCE + 0.25)):
			continue
		var over := middle + way * DISTANCE
		var hit := WorldRay.first_hit(space, query, over, over + Vector3.DOWN * FLOOR_BELOW)
		if hit.is_empty():
			continue
		if _is_free(hit.position, player):
			return hit.position
		if fallback == Vector3.INF:
			fallback = hit.position
	if fallback != Vector3.INF:
		return fallback
	var under := WorldRay.first_hit(space, query, middle, middle + Vector3.DOWN * FLOOR_BELOW)
	return under.position if not under.is_empty() else middle


static func _is_free(spot: Vector3, player: Node3D) -> bool:
	for other: Node3D in player.get_tree().get_nodes_in_group(GROUP):
		if not other.is_queued_for_deletion() and other.global_position.distance_to(spot) < SPACING:
			return false
	return true
