extends RefCounted

## The shared look of the game's UI: one Theme resource, set on each UI scene's root, whose children inherit it.
## Its named styles: Heading (speaker, title), BodyText, Hint, KeyCap, Option and OptionCurrent (a choice, and the
## marked one), Prompt (the small panel over the game).
##
## The user's rule (docs/backlog/decide-ui-look.md): iron and leather for every screen, parchment only for things that
## are paper in the world: the quest log, letters, maps, notes.

const IRON := "res://scenes/ui/themes/ui_theme_iron.tres"
const PAPER := "res://scenes/ui/themes/ui_theme_paper.tres"


static func current() -> Theme:
	return load(IRON)


static func paper() -> Theme:
	return load(PAPER)
