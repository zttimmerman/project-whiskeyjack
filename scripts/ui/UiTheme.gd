extends RefCounted

## The shared look of the game's UI: one Theme resource, set on each UI scene's root, whose children inherit it.
## Its named styles: Heading (speaker, title), BodyText, Hint, KeyCap, Option and OptionCurrent (a choice, and the
## marked one), Prompt (the small panel over the game).
##
## Looks B and C wait for the user's pick (docs/backlog/decide-ui-look.md): WHISKEYJACK_UI_THEME=b (or c) shows one.
## Once decided, keep one resource as SHIPPED and delete the others and OVERRIDE_ENV.

const SHIPPED := "res://scenes/ui/themes/ui_theme_a.tres"
const OVERRIDE_ENV := "WHISKEYJACK_UI_THEME"


static func current() -> Theme:
	var look := OS.get_environment(OVERRIDE_ENV)
	var path := "res://scenes/ui/themes/ui_theme_%s.tres" % look
	return load(path if not look.is_empty() and ResourceLoader.exists(path) else SHIPPED)
