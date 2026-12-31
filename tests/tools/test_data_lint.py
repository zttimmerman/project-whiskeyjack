#!/usr/bin/env python3
"""Tests for ci/data_lint.py: the QuestManager member check and the world's names (stdlib unittest).

    python3 tests/tools/test_data_lint.py

Dialogue Manager evaluates `QuestManager.<name>(...)` in a .dialogue condition or mutation only at
runtime, so a typo in the method name would otherwise ship (backlog dialogue-questmanager-lint).
The lint requires every `QuestManager.<name>` to be a func, var, const or signal of the autoload.

The names half (ci/lore_names.py) plants one mistake of each kind and expects it to be caught, and
expects today's data to pass.
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "ci"))
import data_lint  # noqa: E402
import lore_names  # noqa: E402

QUESTS = {"clear_eastern_road": {"talk_to_elder", "clear_road"}}


def lint(text):
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        path = Path(tmp) / "probe.dialogue"
        path.write_text(text)
        errors, limits = [], []
        data_lint.lint_dialogue_script(path, QUESTS, {"met_elder"}, errors, limits)
        return errors


class QuestManagerMembers(unittest.TestCase):
    def test_reads_the_autoload_script(self):
        members = data_lint.quest_manager_members()
        for name in ("start_quest", "advance_quest", "complete_quest", "get_flag", "set_flag", "quest_started"):
            self.assertIn(name, members)
        self.assertNotIn("start_quets", members)

    def test_known_method_passes(self):
        self.assertEqual(lint('~ start\ndo QuestManager.set_flag("met_elder")\n=> END\n'), [])

    def test_typo_in_mutation_fails(self):
        errors = lint('~ start\ndo QuestManager.start_quets("clear_eastern_road")\n=> END\n')
        self.assertEqual(len(errors), 1)
        self.assertIn("probe.dialogue:2", errors[0])
        self.assertIn("start_quets", errors[0])

    def test_typo_in_condition_fails(self):
        errors = lint('~ start\nif QuestManager.is_quest_actve("clear_eastern_road"):\n\tElder: Hello.\n=> END\n')
        self.assertTrue(any("is_quest_actve" in e for e in errors))

    def test_typo_inside_inline_markup_fails(self):
        errors = lint('~ start\nElder: Hi. [if QuestManager.get_flg("met_elder")]Again.[/if]\n=> END\n')
        self.assertTrue(any("get_flg" in e for e in errors))

    def test_comment_is_ignored(self):
        self.assertEqual(lint('~ start\n# QuestManager.not_a_method()\n=> END\n'), [])


CANON = {
    "ordinary": ["HP"],
    "names": [
        {"name": "Hollow Choir", "also": ["Choir"], "status": "canon"},
        {"name": "Keeper", "status": "canon"},
        {"name": "Idrenna", "status": "canon"},
        {"name": "Throne", "status": "canon"},
        {"name": "Elder", "status": "canon", "pending": "retired"},
        {"name": "Palewatch", "status": "retired", "use": "Stillreach"},
        {"name": "Greywatch", "status": "retired", "use": "Fort Dremmel"},
        {"name": "the Tread", "status": "author"},
        {"name": "the Kept", "status": "proposed"},
        {"name": "Empty Throne", "status": "banned"},
        {"name": "chosen one", "status": "banned", "any_case": True},
        {"name": "older age", "status": "canon", "any_case": True, "reveal": "act-1"},
    ],
}
WORDS = {"iron", "sword", "walk", "nobody", "the", "that's", "of", "tread"}


def names(text, title=False):
    return lore_names.check_text(text, lore_names.Canon(CANON), WORDS, title=title)


class WorldNames(unittest.TestCase):
    def test_canon_names_pass(self):
        for text in ("Walk to the Hollow Choir.", "The Choir's louder. Nobody told the Keepers.", "THE HOLLOW CHOIR"):
            self.assertEqual(names(text), [], text)

    def test_retired_name_fails_and_names_the_replacement(self):
        problems = names("Walk to Greywatch.")
        self.assertEqual(len(problems), 1)
        self.assertIn("Fort Dremmel", problems[0])

    def test_name_only_proposed_for_retirement_still_passes(self):
        self.assertEqual(names("Walk to the Elder."), [])

    def test_banned_phrase_fails_in_any_case(self):
        self.assertEqual(len(names("Nobody is the Chosen One.")), 1)
        self.assertEqual(len(names("nobody is a chosen one.")), 1)

    def test_longest_name_wins(self):
        self.assertIn("banned", names("Walk to the Empty Throne.")[0])

    def test_authors_word_fails(self):
        self.assertIn("never said aloud", names("Nobody leaves the Tread.")[0])

    def test_ordinary_use_of_an_authors_word_passes(self):
        self.assertEqual(names("Tread the iron."), [])

    def test_unapproved_name_fails(self):
        self.assertIn("not approved", names("Nobody fights the Kept.")[0])

    def test_spoiler_fails_until_the_reveal(self):
        self.assertIn("gives away", names("nobody walks to an older age.")[0])
        canon = lore_names.Canon(CANON)
        self.assertEqual(lore_names.check_text("nobody walks to an older age.", canon, WORDS, revealed=True), [])

    def test_unknown_name_in_a_sentence_fails(self):
        self.assertIn("Varneth", names("Walk to Varneth.")[0])

    def test_unknown_name_that_opens_a_sentence_fails(self):
        self.assertIn("Varneth", names("Varneth walks.")[0])

    def test_ordinary_word_capitalised_mid_sentence_fails(self):
        self.assertIn("Iron", names("Walk to the Iron.")[0])

    def test_titles_allow_ordinary_words_only(self):
        self.assertEqual(names("Iron Sword", title=True), [])
        self.assertIn("Varneth", names("Sword of Varneth", title=True)[0])

    def test_menu_label_is_checked_for_listed_names_only(self):
        self.assertEqual(names("F  Continue", title=None), [])
        self.assertEqual(len(names("To Greywatch", title=None)), 1)

    def test_i_and_listed_words_pass(self):
        self.assertEqual(names("Nobody walks, and I'm at 30 HP. That's iron."), [])


class PlayerText(unittest.TestCase):
    """Every kind of file a player reads is looked at."""

    def texts(self, name, body):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            path = Path(tmp) / name
            path.write_text(body)
            return [t for _, t, _ in lore_names.player_text(path)]

    def test_dialogue_speech_speakers_and_choices(self):
        body = (
            "~ start\n# a comment\nif QuestManager.get_flag(\"x\")\n\tIdrenna: Hello [b]there[/b].\n"
            "- Go on. => start\n- [if x] Leave.\n$> QuestManager.set_flag(\"y\")\n=> END\n"
        )
        self.assertEqual(self.texts("a.dialogue", body), ["Idrenna", "Hello there.", "Go on.", "Leave."])

    def test_quest(self):
        quest = {"title": "T", "description": "D", "stages": [{"id": "s", "description": "S"}]}
        self.assertEqual(self.texts("q.json", json.dumps(quest)), ["T", "D", "S"])

    def test_item(self):
        self.assertEqual(self.texts("i.tres", 'id = "x"\nname = "N"\ndescription = "Two\nlines"\n'), ["N", "Two\nlines"])

    def test_scene(self):
        self.assertEqual(self.texts("s.tscn", 'npc_name = "Elder"\ntext = ""\ntext = "Quit"\n'), ["Elder", "Quit"])


class CanonFile(unittest.TestCase):
    def problems(self, entry):
        return lore_names.check_canon({"ordinary": [], "names": [entry]}, glossary=None)

    def test_unknown_status_fails(self):
        self.assertTrue(self.problems({"name": "Throne", "status": "maybe", "source": "06-glossary.md"}))

    def test_canon_name_missing_from_its_source_fails(self):
        self.assertTrue(self.problems({"name": "Varneth", "status": "canon", "source": "06-glossary.md"}))
        self.assertEqual(self.problems({"name": "Tethrane", "status": "canon", "source": "06-glossary.md"}), [])

    def test_unknown_reveal_or_missing_file_fails(self):
        entry = {"name": "Tethrane", "status": "canon", "source": "06-glossary.md", "reveal": "someday"}
        self.assertTrue(self.problems(entry))
        data = {"ordinary": [], "names": [], "after_reveal": ["data/quests/no_such.json"]}
        self.assertTrue(lore_names.check_canon(data, glossary=None))

    def test_glossary_over_its_cap_fails(self):
        text = "# Glossary (cap: 1 entries)\n1. **Tethrane**: a\n2. **Oskett**: b\n"
        data = {"ordinary": [], "names": [{"name": n, "status": "canon", "source": "06-glossary.md"} for n in ("Tethrane", "Oskett")]}
        self.assertTrue(any("cap" in p for p in lore_names.check_canon(data, glossary=text)))

    def test_glossary_entry_missing_from_canon_fails(self):
        text = "# Glossary (cap: 25 entries)\n1. **Varneth**: a\n"
        self.assertTrue(any("Varneth" in p for p in lore_names.check_canon({"ordinary": [], "names": []}, glossary=text)))

    def test_glossary_may_hold_a_proposed_name(self):
        text = "# Glossary (cap: 25 entries)\n1. **Tethrane**: a\n"
        data = {"ordinary": [], "names": [{"name": "Tethrane", "status": "proposed", "source": "06-glossary.md"}]}
        self.assertEqual(lore_names.check_canon(data, glossary=text), [])

    def test_retired_name_in_the_world_docs_fails(self):
        problems = lore_names.check_docs({"a.md": "It lies.\nThe Palewatch raises them."}, lore_names.Canon(CANON))
        self.assertEqual(len(problems), 1)
        self.assertIn("a.md:2", problems[0])

    def test_replaced_names_are_refused_in_game_text(self):
        canon = lore_names.Canon(json.loads(lore_names.CANON.read_text()))
        for text in ("the Long Wake", "under Long Wake", "ask the Elder", "the Palewatch", "under Palewatch"):
            self.assertIn("retired", lore_names.check_text(text, canon, WORDS)[0], text)

    def test_stillreach_is_the_name_and_stays_out_of_the_game_until_the_twist(self):
        canon = lore_names.Canon(json.loads(lore_names.CANON.read_text()))
        self.assertIn("gives away the twist", lore_names.check_text("under Stillreach", canon, WORDS)[0])
        self.assertEqual(lore_names.check_text("under Stillreach", canon, WORDS | {"under"}, revealed=True), [])

    def test_todays_canon_and_data_pass(self):
        self.assertEqual(lore_names.lint(), [])


class WorldPages(unittest.TestCase):
    PAGES = Path(ROOT) / "docs" / "world" / "diagrams"

    def test_committed_page_matches_its_generator(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "page.html"
            subprocess.run([sys.executable, str(self.PAGES / "diagrams.py"), str(out)], check=True)
            self.assertEqual(out.read_bytes(), (self.PAGES / "the-stair-and-the-rope.html").read_bytes())

    def test_the_users_frozen_page_never_changes(self):
        page = (self.PAGES / "ages-and-reaches.html").read_bytes()
        self.assertEqual(hashlib.sha256(page).hexdigest(), "1338d66e018433085103033945d9a48d65248718409d5e51719f4b1b435c6eca")


if __name__ == "__main__":
    unittest.main()
