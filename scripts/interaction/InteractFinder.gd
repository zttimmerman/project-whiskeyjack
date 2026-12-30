extends RefCounted

## Picks what the interact key acts on: the nearest thing in reach that the camera or the body roughly faces,
## with no wall between (design bible §2 Modes, §6 The hub). A thing is any physics body or area with an
## interact() method, on any layer. Two optional methods refine it:
##   can_interact() -> bool      false while interact() would do nothing: no target, so no prompt
##   interact_prompt() -> String what the key does, for the prompt ("Talk to Idrenna")

const WorldRay := preload("res://scripts/combat/WorldRay.gd")
const SIGHT_HEIGHT := 0.8  # his eyes above his origin, as lock-on's sight
const MAX_OVERLAPS := 64  # bodies one sphere query returns, floors and walls included
const DEFAULT_PROMPT := "Use"

var _shape := SphereShape3D.new()
var _query := PhysicsShapeQueryParameters3D.new()
var _sight := WorldRay.make_query()


func _init() -> void:
	_query.shape = _shape
	_query.collide_with_areas = true
	_query.collision_mask = 0xFFFFFFFF


## The thing for `body` to use, or null. `reach` runs from his origin to a thing's surface; `max_angle_deg` is
## measured flat, between the way to the thing's middle and any one of `facings`.
func find(body: CollisionObject3D, facings: Array[Vector3], reach: float, max_angle_deg: float) -> Node3D:
	var space := body.get_world_3d().direct_space_state
	_shape.radius = reach
	_query.transform = Transform3D(Basis.IDENTITY, body.global_position)
	_query.exclude = [body.get_rid()]
	var best: Node3D = null
	var best_distance := INF
	for hit in space.intersect_shape(_query, MAX_OVERLAPS):
		var thing := hit.collider as CollisionObject3D
		if thing == null or not _usable(thing):
			continue
		var middle := _middle(thing, hit.shape)
		var distance := body.global_position.distance_to(middle)
		if distance >= best_distance or not _faces(middle - body.global_position, facings, max_angle_deg):
			continue
		_sight.exclude = [body.get_rid(), thing.get_rid()]
		if WorldRay.is_clear(space, _sight, body.global_position + Vector3.UP * SIGHT_HEIGHT, middle):
			best = thing
			best_distance = distance
	return best


static func prompt_for(thing: Node) -> String:
	return String(thing.call("interact_prompt")) if thing.has_method("interact_prompt") else DEFAULT_PROMPT


static func _usable(thing: Node) -> bool:
	return thing.has_method("interact") and (not thing.has_method("can_interact") or bool(thing.call("can_interact")))


# The middle of the shape that was met: a thing's origin can lie on the crate it stands on
static func _middle(thing: CollisionObject3D, shape_index: int) -> Vector3:
	var shape := thing.shape_owner_get_owner(thing.shape_find_owner(shape_index)) as Node3D
	return shape.global_position if shape else thing.global_position


static func _faces(to_thing: Vector3, facings: Array[Vector3], max_angle_deg: float) -> bool:
	to_thing.y = 0.0
	if to_thing.length_squared() < 0.0001:
		return true
	for facing in facings:
		if Vector3(facing.x, 0.0, facing.z).angle_to(to_thing) <= deg_to_rad(max_angle_deg):
			return true
	return false
