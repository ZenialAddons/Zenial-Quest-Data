"""Quest objectives of AllTheThings (MIT), the second source: it only fills what QuestieDB and vmangos leave open.

The Lua files are untrusted data. They are never executed: a small scanner follows the brackets, skips strings and
comments, and reads only the entries `q(<id>, {...})` and the `objective(<n>, {...})` inside them.
"""
import re

# "[[" only opens a long string where a value can stand; a[b[c]] does not occur in these files.
MAX_BAD_FILES = 3               # a file somebody is just editing is left out, more of them mean a new format
MIN_QUESTS = 1500
_TOKEN = re.compile(r"""--\[(=*)\[.*?\]\1\]|--(?P<note>[^\n]*)|\[(=*)\[.*?\]\3\]|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'"""
                    r"""|(?P<call>\b(?:q|objective)\(\s*(?P<id>\d+)\s*(?=[,)]))|(?P<open>[({\[])|(?P<close>[)}\]])""", re.S)
_COMMENT = re.compile(r"--[^\n]*")
_COUNT = re.compile(r"^\s*\d+\s*/\s*(\d+)\s+(.+?)\s*$")
_PROVIDER = re.compile(r"\{\s*[\"']([nio])[\"']\s*,\s*(\d+)\s*,?\s*\}")
_CREATURES = re.compile(r"\bcrs?\s*=\s*(?:\{([\d\s,]*)\}|(\d+))")
_COORD = re.compile(r"\{\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)\s*,\s*(?:MAP\.)?([A-Za-z0-9_]+)\s*,?\s*\}")


def _objective(number, note, body):
    text = _COMMENT.sub("", body)
    o = {"i": number, "n": [], "o": [], "items": [], "coords": []}
    for kind, ident in _PROVIDER.findall(text):
        key = "items" if kind == "i" else kind
        if int(ident) not in o[key]:
            o[key].append(int(ident))
    for many, one in _CREATURES.findall(text):
        for ident in re.findall(r"\d+", many or one):
            if int(ident) not in o["n"]:
                o["n"].append(int(ident))
    o["coords"] = [(float(x), float(y), where) for x, y, where in _COORD.findall(text)]
    m = _COUNT.match(note or "")
    if m:
        o["count"], o["text"] = int(m.group(1)), m.group(2)
    return o


def parse(text):
    """{quest id: [objective, ...]} of one file, in the order of the objective numbers. An objective is {"i": number,
    "n": creatures, "o": objects, "items": items, "coords": [(x, y, map name)], "count", "text"}; the last two come from the
    comment behind it ("0/10 Wolf slain") and are missing when there is none."""
    out, stack = {}, []                      # open brackets: None or [kind, id, start of the body, comment]
    note_for = None
    for m in _TOKEN.finditer(text):
        if m.group("call"):
            kind = "q" if m.group("call").startswith("q") else "objective"
            stack.append([kind, int(m.group("id")), m.end(), None])
            note_for = stack[-1] if kind == "objective" else None
        elif m.group("open"):
            stack.append(None)
        elif m.group("close"):
            if not stack:
                raise ValueError("brackets do not match at %d" % m.start())
            entry = stack.pop()
            if entry and entry[0] == "objective":
                quest = next((e for e in reversed(stack) if e and e[0] == "q"), None)
                if quest:
                    out.setdefault(quest[1], []).append((entry, text[entry[2]:m.start()]))
        elif m.group("note") is not None and note_for is not None:
            if "\n" not in text[note_for[2]:m.start()]:      # the comment on the line of the objective
                note_for[3] = m.group("note")
            note_for = None
    if stack:
        raise ValueError("brackets do not match at the end")
    return {qid: sorted((_objective(e[1], e[3], body) for e, body in found), key=lambda o: o["i"])
            for qid, found in out.items()}


def load(texts):
    """{quest id: [objective, ...]} of all files ({name: text})."""
    out, bad = {}, []
    for name, text in sorted(texts.items()):
        try:
            found = parse(text)
        except ValueError as exc:
            bad.append(name)
            print("AllTheThings: %s left out: %s" % (name, exc))
            continue
        for qid, objectives in found.items():
            out.setdefault(qid, objectives)
    if len(bad) > MAX_BAD_FILES or len(out) < MIN_QUESTS:
        raise ValueError("AllTheThings: %d files not readable, %d quests with objectives" % (len(bad), len(out)))
    return out
