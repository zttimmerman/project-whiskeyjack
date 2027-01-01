extends SceneTree

# Seeded bot fights against Level 1's two central levies at once, one line per way of fighting: does one way of
# attacking beat all the others? A measure for balance work, not a test: the bot plays the same however it goes.
# (Its types stay plain: HitboxComponent named here would compile before the autoloads it uses.)
#   godot --headless --fixed-fps 60 --path . -s scripts/review/fight_sim.gd -- [--fights 12] [style ...]
# A style is <blade|shield|sword|fist>_<way>: the levy blade he starts with, that and the Line Shield, the iron sword,
# or no weapon. The ways:
#   trade    light blows without a care        lights   light blows in the openings, a roll from each tell
#   taps     quick heavies in the openings     charges  only full charges, begun at any distance, dropped to roll
#   mix      a full charge as a levy walks up, light blows from there on
#   block    a block from each tell until it has landed, then light blows at once: never a roll. He has the same
#            caution as in lights: no blow while an enemy near him winds up
#   both     as block, but he rolls when two come at once or one comes from beside him
#   guard    blocks the whole time and never strikes, for SHORT seconds: what standing behind it costs

const LEVEL := "res://scenes/world/Level1.tscn"
const OTHERS := ["EnemyCorridorA", "ArcherCentral", "ArcherCorridorB", "EnemyExit1", "EnemyExit2"]
const FOES := ["EnemyCentral1", "EnemyCentral2"]
const WAYS := ["trade", "lights", "taps", "charges", "mix", "block", "both"]
const ACTIONS := ["attack_light", "attack_heavy", "dodge", "lock_on", "move_forward", "move_backward", "off_hand"]
const LONGEST := 3600  # frames
const SHORT := 20  # seconds
const NEAR := 1.7  # he strikes from here
const FULL := 1.02  # seconds held

var _player: CharacterBody3D
var _foes: Array[Node] = []
var _way := ""
var _react := 0  # frames into a tell before he sees it
var _wait := 0
var _thrown := 0
var _cut := 0


func _initialize() -> void:
	var args := Array(OS.get_cmdline_user_args())
	var fights := 12
	if args.has("--fights"):
		var at := args.find("--fights")
		fights = int(args[at + 1])
		args = args.slice(0, at) + args.slice(at + 2)
	if args.is_empty():
		for weapon: String in ["blade", "sword"]:
			for way: String in WAYS:
				args.append("%s_%s" % [weapon, way])
	_run(args, fights)


func _run(styles: Array, fights: int) -> void:
	for style: String in styles:
		var sum := {"won": 0.0, "hp": 0.0, "hits": 0.0, "blocked": 0.0, "thrown": 0.0, "cut": 0.0, "seconds": 0.0}
		for number in fights:
			var result: Dictionary = await _fight(style, number + 1)
			for key: String in sum:
				sum[key] += result[key]
		for key: String in sum:
			sum[key] /= fights
		print(
			(
				"SIM %-14s won %3d%%  hp left %3d  hits taken %.1f  blocked %.1f  cut %.1f of %.1f  %.1f s"
				% [style, 100 * sum.won, sum.hp, sum.hits, sum.blocked, sum.cut, sum.thrown, sum.seconds]
			)
		)
	quit()


func _fight(style: String, number: int) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = number
	seed(number)
	var level := (load(LEVEL) as PackedScene).instantiate()
	for other: String in OTHERS:
		var node := level.get_node(other)
		level.remove_child(node)
		node.free()
	(level.get_node(FOES[1]) as Node3D).position = Vector3(20.5, 1, 1.5)  # both come at once
	_player = level.get_node("Player")
	_foes.assign(FOES.map(func(foe: String) -> Node: return level.get_node(foe)))
	for who: Node in _foes + [_player]:
		who.stats = who.stats.duplicate()
		who.get_node("HurtboxComponent").stats = who.stats
	_player.inventory = Inventory.new()
	root.add_child(level)
	current_scene = level
	await physics_frame
	for reload in _player.died.get_connections():
		_player.died.disconnect(reload.callable)
	if style.begins_with("fist"):
		_player.inventory.unequip_item("weapon", _player.stats)
	elif style.begins_with("sword"):
		var sword := load("res://data/items/sword_iron.tres") as Item
		_player.inventory.add_item(sword)
		_player.inventory.equip_item(sword, _player.stats)
	elif style.begins_with("shield"):
		var shield := load("res://data/items/shield_wooden.tres") as Item
		_player.inventory.add_item(shield)
		_player.inventory.equip_item(shield, _player.stats)
	_player.global_position = Vector3(12 + rng.randf_range(-1, 1), 1, rng.randf_range(-0.8, 0.8))
	_player.apply_view_state({"facing": -PI / 2, "camera_yaw": -PI / 2, "camera_pitch": -0.2})
	_way = style.get_slice("_", 1)
	_react = rng.randi_range(13, 19)
	_wait = 0
	_thrown = 0
	_cut = 0
	var hits := [0]
	_player.hurtbox.hurt.connect(func(_by: Node, _amount: int) -> void: hits[0] += 1)
	var blocked := [0]
	_player.hurtbox.blocked.connect(func(_by: Node, _amount: int) -> void: blocked[0] += 1)
	var longest := SHORT * 60 if _way == "guard" else LONGEST
	var frame := 0
	while frame < longest and not _standing().is_empty() and _player.stats.current_hp > 0:
		var swinging: bool = _player._swing_timer > 0.05
		var hits_before: int = hits[0]
		_play(frame)
		await physics_frame
		frame += 1
		if swinging and _player._swing_timer <= 0.0 and hits[0] > hits_before:
			_cut += 1
	for action: String in ACTIONS:
		Input.action_release(action)
	var result := {
		"won": float(_standing().is_empty()),
		"hp": _player.stats.current_hp,
		"hits": hits[0],
		"blocked": blocked[0],
		"thrown": _thrown,
		"cut": _cut,
		"seconds": frame / 60.0
	}
	level.free()
	Engine.time_scale = 1.0
	for _i in 20:
		await physics_frame
	return result


func _standing() -> Array:
	return _foes.filter(func(foe: Variant) -> bool: return is_instance_valid(foe) and not foe.is_dead())


func _distance(foe: Node3D) -> float:
	var apart := foe.global_position - _player.global_position
	return Vector2(apart.x, apart.z).length()


func _hold(action: String, on: bool) -> void:
	if on != Input.is_action_pressed(action):
		if on:
			Input.action_press(action)
		else:
			Input.action_release(action)


# One frame of keys
func _play(frame: int) -> void:
	for action: String in ["attack_light", "dodge", "lock_on"]:
		_hold(action, false)
	var target := _player.get_lock_on_target() as Node3D
	if target == null:
		for action: String in ["attack_heavy", "move_forward", "move_backward", "off_hand"]:
			_hold(action, false)
		_hold("lock_on", frame % 6 == 0)
		return
	if _way in ["block", "both", "guard"] and _play_guarded(target):
		return
	var brewing := false
	var danger := false
	for foe: Node in _standing():
		if foe.state == foe.State.ATTACK and _distance(foe) < 2.6:
			brewing = true
			danger = danger or (foe._winding_up and foe._windup_elapsed * 60.0 >= _react)
	_wait = maxi(_wait - 1, 0)
	var away := _distance(target)
	if _player.is_charging():
		_hold("move_forward", false)
		if danger and _way != "taps":
			_roll()
		else:
			var full: bool = _player._attack_elapsed >= FULL and away < NEAR + 0.2
			_hold("attack_heavy", _way != "taps" and not full)
		return
	if _wait > 1:
		return  # the game reads a press on the next frame: letting go now would make every charge a tap
	_hold("attack_heavy", false)
	if _player._attack_timer > 0.0 or _player._is_dodging or _player._recovery_timer > 0.0:
		return
	if danger and _way != "trade":
		_roll()
		return
	_hold("move_backward", false)
	_hold("move_forward", away > 1.4 and (_way == "trade" or not brewing))
	if _wait > 0 or _player.is_flinching() or (brewing and _way != "trade"):
		return
	var charges := _way == "charges" or (_way == "mix" and away > 2.5)
	if charges and away < 4.0:
		_strike("attack_heavy")
	elif not charges and away < NEAR:
		_strike("attack_heavy" if _way == "taps" else "attack_light")


# Blocks from each tell he sees until its blow has landed. Says whether that's all he does this frame
func _play_guarded(target: Node3D) -> bool:
	var coming := 0
	var beside := false
	var brewing := false
	for foe: Node in _standing():
		var seen: bool = foe._winding_up and foe._windup_elapsed * 60.0 >= _react
		var striking: bool = foe.get_node("HitboxComponent").is_active()
		brewing = brewing or (_distance(foe) < 2.6 and (foe._winding_up or striking))
		if _distance(foe) < 2.6 and (seen or striking):
			coming += 1
			var way: Vector3 = foe.global_position - _player.global_position
			beside = beside or rad_to_deg((-_player.global_basis.z).angle_to(Vector3(way.x, 0, way.z))) > 55.0
	_wait = maxi(_wait - 1, 0)
	if _way == "both" and (coming > 1 or beside) and _player._attack_timer <= 0.0 and not _player._is_dodging:
		_hold("off_hand", false)
		_roll()
		return true
	_hold("off_hand", coming > 0 or _way == "guard")
	if coming > 0 or _way == "guard":
		_hold("move_forward", false)
		return true
	_hold("move_backward", false)
	_hold("move_forward", _distance(target) > 1.4 and not brewing)
	var ready: bool = _wait == 0 and not brewing and _player._attack_timer <= 0.0 and not _player.is_flinching()
	if ready and not _player._is_dodging and _distance(target) < NEAR:
		_strike("attack_light")
	return true


func _strike(action: String) -> void:
	_hold("move_forward", false)
	_hold(action, true)
	_thrown += 1
	_wait = 3


func _roll() -> void:
	_hold("attack_heavy", false)
	_hold("move_forward", false)
	_hold("move_backward", true)
	_hold("dodge", true)
	_wait = 3
