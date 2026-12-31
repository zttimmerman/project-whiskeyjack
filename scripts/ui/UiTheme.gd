extends RefCounted

## The shared look of the game's UI: one Theme resource, set on each UI scene's root, whose children inherit it.
## Its named styles: Heading (speaker, title), BodyText, Hint, KeyCap, Option and OptionCurrent (a choice, and the
## marked one), Prompt (the small panel over the game).
## For lists and tables: Section (a small heading), Fact and FactCurrent (a name or number), SmallText, Better and
## Worse (a change), Row and RowCurrent (a clickable row), KeyButton (scripts/ui/KeyButton.gd), Well (a sunken panel).
## For full-screen menus: MenuPanel (the outer panel with narrower margins), HeadingQuiet (the title of the part he
## isn't in), Chip and ChipCurrent (one of a row of filters), Plate (raised leather, for what tells about the marked
## thing), and on it PlateTitle, Inset (a dark field), BetterBig and WorseBig, SmallFact; SlotCell, SlotCurrent and
## SlotTarget (a square gear slot: plain, the one he's on, the one the marked item goes in); WellLit (a well something
## dragged may go in), KeyCapButton (a key cap to click).
## In play, iron only: EnemyHealth (the thin bar over an enemy).
##
## How a menu works, after DialogueUI and InventoryUI: it marks the current row itself (FOCUS_NONE, or Enter acts
## twice), polls its keys, and with the mouse marks on a click, not on hover, when its buttons stand outside the list:
## the way to the button crosses other rows. After the mark moves by itself, acting waits a moment.
##
## The user's rule (docs/backlog/decide-ui-look.md): iron and leather for every screen, parchment only for things that
## are paper in the world: the quest log, letters, maps, notes.

const IRON := "res://scenes/ui/themes/ui_theme_iron.tres"
const PAPER := "res://scenes/ui/themes/ui_theme_paper.tres"


static func current() -> Theme:
	return load(IRON)


static func paper() -> Theme:
	return load(PAPER)
