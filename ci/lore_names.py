"""Checks every name a player can read against docs/world/canon.json (stdlib only; run by data_lint.py).

    python3 ci/lore_names.py "A line not saved anywhere yet." ["Another."]

canon.json is the only list of the world's names and their status:
  canon     may be used in the game
  proposed  waiting for the user; the game can't use it yet
  author    true, but nobody in the world says it, so it never appears in player-facing text
  retired   replaced ("use" says by what)
  banned    another setting's name, or a phrase docs/world/00-tone.md rules out
"pending" is the status a name takes once the user approves the draft. It isn't enforced.
"reveal": "act-1" marks a name or phrase that gives away the twist near the end of Act I. It fails in every
file except those listed in "after_reveal", which the player can only reach once the twist is out.
"check": false marks ordinary words (Touch, Walk) that are listed for writers but can't be checked.

Player-facing text: data/dialogues (speakers, lines, choices), data/quests (titles, descriptions,
objectives), data/items (names, descriptions) and the text set in scenes/**/*.tscn.

Not judged: whether a name is used truthfully, a spoiler put in other words, text that scripts put together, a new name made only of
ordinary words that opens a sentence or sits in a title ("Reeve says..."), a new name on a menu or sign
in a scene, and tone. Read the lore skill.

Retired names are also refused in docs/world/*.md and docs/art-bible.md.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORLD = ROOT / "docs" / "world"
CANON = WORLD / "canon.json"
GLOSSARY = "06-glossary.md"
STATUSES = ("canon", "proposed", "author", "retired", "banned")
KEYS = {"name", "also", "status", "pending", "kind", "source", "use", "note", "any_case", "check", "reveal"}

TOKEN = re.compile(r"[^\W\d_][\w'’-]*")
OPENS = re.compile(r"(^|[.!?…:]|\n)[\s\"'“‘”’()\[\]—–-]*$")
QUOTED = r'"((?:[^"\\]|\\.)*)"'
MARKUP = re.compile(r"\[[^\]]*\]|\{\{.*?\}\}")
DM_SKIP = re.compile(r"^(?:#|~ |=>|\$>|do!? |set |(?:if|elif|else|while|match|when|using|import)\b)")


class Canon:
    def __init__(self, data):
        self.ordinary = {w.lower() for w in data.get("ordinary", [])}
        self.entries = {}
        patterns = []
        for entry in data.get("names", []):
            if entry.get("check") is False:
                continue
            for name in [entry["name"], *entry.get("also", [])]:
                self.entries[name.lower()] = entry
                body = re.escape(name)
                if name.startswith("the "):
                    body = "[Tt]he" + body[3:]
                forms = f"{body}|{re.escape(name.upper())}"
                patterns.append((len(name), f"(?i:{body})" if entry.get("any_case") else f"(?:{forms})"))
        # The longest name wins, so "Empty Throne" isn't read as "Throne"
        patterns.sort(reverse=True)
        joined = "|".join(p for _, p in patterns) or r"(?!)"
        self.pattern = re.compile(rf"(?<![\w-])({joined})(?:['’]?[sS]['’]?)?(?![\w-])")

    def find(self, text):
        for match in self.pattern.finditer(text):
            yield match, self.entries[match.group(1).lower()]


def check_text(text, canon, words, title=False, revealed=False):
    """Problems with the names in one piece of text. `words` are ordinary words; `title` capitalises them.
    A title of None is a menu label: only the names in canon.json are looked for."""
    problems = []
    masked = text
    for match, entry in canon.find(text):
        name, status = entry["name"], entry["status"]
        masked = masked[: match.start()] + "0" * len(match.group(0)) + masked[match.end() :]
        if entry.get("reveal") and status != "banned" and not revealed:
            problems.append(f"'{match.group(0)}' gives away the twist at the end of Act I")
        elif status == "retired":
            problems.append(f"'{name}' is retired" + (f"; use {entry['use']}" if entry.get("use") else ""))
        elif status == "banned":
            problems.append(f"'{name}' is banned" + (f": {entry['note']}" if entry.get("note") else ""))
        elif status == "author":
            problems.append(f"'{name}' is the author's word, never said aloud in the game")
        elif status == "proposed":
            problems.append(f"'{name}' is not approved by the user yet")
    for match in TOKEN.finditer(masked) if title is not None else ():
        word = match.group(0).rstrip("'’-")
        if not word[0].isupper() or re.match(r"[A-Z](?:$|(?<=I)['’])", word):  # "I", "I'm" and key names such as F
            continue
        low = word.lower().replace("’", "'")
        if low in canon.ordinary:
            continue
        shouted = len(word) > 1 and word.isupper()
        if title or shouted or OPENS.search(masked[: match.start()]):
            parts = {low, re.sub(r"'\w+$", "", low)} | ({p for p in low.split("-")} if "-" in low else set())
            if parts & words:
                continue
        problems.append(
            f"'{word}' isn't in docs/world/canon.json: use an existing name, propose this one there, "
            "or write it in lower case (an ordinary word goes in its \"ordinary\" list)"
        )
    return problems


def player_text(path):
    """(where, text, title) for everything in one file that a player reads; `title` as in check_text."""
    raw = path.read_text()
    if path.suffix == ".dialogue":
        yield from _dialogue_text(raw)
    elif path.suffix == ".json":
        yield from _json_text(json.loads(raw))
    else:
        keys = "name|description" if path.suffix == ".tres" else "text|title|tooltip_text|npc_name"
        for match in re.finditer(rf"^({keys}) = {QUOTED}", raw, re.M):
            text = match.group(2).replace("\\n", "\n").replace('\\"', '"')
            if text.strip():
                title = {"name": True, "npc_name": True, "description": False}.get(match.group(1))
                yield f"line {raw[: match.start()].count(chr(10)) + 1}", text, title


def _dialogue_text(raw):
    for n, line in enumerate(raw.splitlines(), 1):
        line = line.strip()
        if not line or DM_SKIP.match(line):
            continue
        choice = line.startswith("- ")
        line = re.sub(r"=><?\s*[\w/!]+\s*$", "", line[2:] if choice else re.sub(r"^(%[\d.]*\s*|\|\s*)", "", line))
        speaker, sep, said = line.partition(": ")
        if choice or not sep or "[" in speaker or "{" in speaker:
            speaker, said = "", line
        if speaker:
            yield f"line {n}", speaker, True
        said = MARKUP.sub("", said).strip()
        if said:
            yield f"line {n}", said, False


def _json_text(data):
    if isinstance(data, dict):  # a quest
        yield "title", data.get("title", ""), True
        yield "description", data.get("description", ""), False
        for stage in data.get("stages", []):
            yield f"stage '{stage.get('id')}'", stage.get("description", ""), False
        return
    for node in data:  # a legacy JSON dialogue
        yield f"node '{node.get('id')}'", node.get("speaker", ""), True
        yield f"node '{node.get('id')}'", node.get("text", ""), False
        for choice in node.get("choices") or []:
            yield f"node '{node.get('id')}'", choice.get("text", ""), False


def ordinary_words():
    """Every word written in lower case anywhere in docs/: our dictionary, so none has to be shipped."""
    words = set()
    for doc in (ROOT / "docs").rglob("*.md"):
        words.update(w.replace("’", "'") for w in TOKEN.findall(doc.read_text()) if w[0].islower())
    return words


def check_canon(data, glossary):
    """Problems with canon.json itself, and with the glossary (its text, or None to skip it)."""
    problems, seen = [], set()
    for entry in data.get("names", []):
        name = entry.get("name", "?")
        for key in sorted(set(entry) - KEYS):
            problems.append(f"'{name}': unknown key '{key}'")
        for status in (entry.get("status"), entry.get("pending", "canon")):
            if status not in STATUSES:
                problems.append(f"'{name}': status {status!r} isn't one of {', '.join(STATUSES)}")
        if entry.get("reveal", "act-1") != "act-1":
            problems.append(f"'{name}': reveal {entry['reveal']!r} isn't 'act-1'")
        for form in [name, *entry.get("also", [])]:
            if form.lower() in seen:
                problems.append(f"'{form}' is listed twice")
            seen.add(form.lower())
        if entry.get("status") in ("canon", "proposed", "author"):
            source = WORLD / entry.get("source", "")
            if not source.is_file():
                problems.append(f"'{name}': no source file docs/world/{entry.get('source', '')}")
            elif name.removeprefix("the ") not in source.read_text():
                problems.append(f"'{name}' isn't in its source, docs/world/{entry['source']}")
    for path in data.get("after_reveal", []):
        if not (ROOT / path).is_file():
            problems.append(f"after_reveal: no file {path}")
    if glossary is not None:
        cap = re.search(r"cap: (\d+) entries", glossary)
        terms = re.findall(r"^\d+\. \*\*(.+?)\*\*", glossary, re.M)
        if not cap:
            problems.append(f"{GLOSSARY}: no '(cap: N entries)' in its heading")
        elif len(terms) > int(cap.group(1)):
            problems.append(f"{GLOSSARY}: {len(terms)} entries is over its cap of {cap.group(1)}: fold one in or drop it")
        live = {
            e.get("name", "").removeprefix("the ")
            for e in data.get("names", [])
            if e.get("status") in ("canon", "proposed")
        }
        for term in terms:
            if term.removeprefix("the ") not in live:
                problems.append(f"{GLOSSARY}: '{term}' isn't canon or proposed in canon.json")
    return problems


def check_docs(docs, canon):
    """Retired names left in the world docs. `docs` maps a file name to its text."""
    return [
        f"{name}:{n}: '{match.group(0)}' is retired; use {entry.get('use', 'something else')}"
        for name, text in docs.items()
        for n, line in enumerate(text.splitlines(), 1)
        for match, entry in canon.find(line)
        if entry["status"] == "retired"
    ]


def lint():
    """Every problem in the canon file and in today's player-facing text."""
    where = CANON.relative_to(ROOT)
    try:
        data = json.loads(CANON.read_text())
    except (OSError, json.JSONDecodeError) as error:
        return [f"{where}: {error}"]
    problems = [f"{where}: {p}" for p in check_canon(data, (WORLD / GLOSSARY).read_text())]
    if any("name" not in entry for entry in data.get("names", [])):
        return problems
    canon, words = Canon(data), ordinary_words()
    docs = [*sorted(WORLD.glob("*.md")), ROOT / "docs" / "art-bible.md"]
    problems += check_docs({str(d.relative_to(ROOT)): d.read_text() for d in docs}, canon)
    files = [
        *(ROOT / "data" / "dialogues").glob("*.dialogue"),
        *(ROOT / "data" / "dialogues").glob("*.json"),
        *(ROOT / "data" / "quests").glob("*.json"),
        *(ROOT / "data" / "items").rglob("*.tres"),
        *(ROOT / "scenes").rglob("*.tscn"),
    ]
    for path in sorted(files):
        try:
            texts = list(player_text(path))
        except (json.JSONDecodeError, UnicodeDecodeError, AttributeError, TypeError):
            continue  # data_lint's structure checks report a broken file
        name = str(path.relative_to(ROOT))
        revealed = name in data.get("after_reveal", [])
        for at, text, title in texts:
            problems += [f"{name}, {at}: {p}" for p in check_text(text, canon, words, title, revealed)]
    return problems


def main(texts):
    canon, words = Canon(json.loads(CANON.read_text())), ordinary_words()
    problems = [f"{text!r}: {p}" for text in texts for p in check_text(text, canon, words)]
    print("\n".join(problems) or f"lore_names: {len(texts)} text(s), no problems with names")
    return 1 if problems or not texts else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
