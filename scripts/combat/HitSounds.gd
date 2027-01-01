extends RefCounted

## Which sound a blow makes, by what strikes and what it strikes. Each is a set of takes (data/audio/, built by
## scripts/audio/build_sounds.py) that never plays the same one twice running.

const FIST_SWING := preload("res://data/audio/fist_swing.tres")
const BLADE_SWING := preload("res://data/audio/blade_swing.tres")
const BONE_COLLAPSE := preload("res://data/audio/bone_collapse.tres")

# An arrow counts as a blade: it cuts
const IMPACTS := {
	HitboxComponent.Kind.BLADE:
	{
		HurtboxComponent.Body.FLESH: preload("res://data/audio/blade_flesh.tres"),
		HurtboxComponent.Body.BONE: preload("res://data/audio/blade_bone.tres"),
	},
	HitboxComponent.Kind.FIST:
	{
		HurtboxComponent.Body.FLESH: preload("res://data/audio/fist_flesh.tres"),
		HurtboxComponent.Body.BONE: preload("res://data/audio/fist_bone.tres"),
	},
}


static func impact(kind: HitboxComponent.Kind, body: HurtboxComponent.Body) -> AudioStream:
	return IMPACTS[kind][body]


static func swing(kind: HitboxComponent.Kind) -> AudioStream:
	return FIST_SWING if kind == HitboxComponent.Kind.FIST else BLADE_SWING
