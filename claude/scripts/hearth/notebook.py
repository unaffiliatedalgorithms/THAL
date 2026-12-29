"""The ideas, shared by all conversations."""
import re
import time

from .draw import RNG
from .store import HOME, conf, dump, load


class Notebook:
    def __init__(self):
        self.notes = load(HOME / "notebook.json", [])

    def save(self):
        dump(HOME / "notebook.json", self.notes)

    def add(self, **kw):
        n = {"n": self.notes[-1]["n"] + 1 if self.notes else 1, "day": time.strftime("%Y-%m-%d"), "status": "open", **kw}
        self.notes.append(n)
        self.save()
        return n["n"]

    def get(self, number):
        return next((n for n in self.notes if n["n"] == number), None)

    def of(self, session):
        return [n["idea"] for n in self.notes if n.get("session") == session]

    def older(self, words, skip=()):
        """One that shares rare words with the moment, the rest by chance: a memory that only agrees is a rut."""
        past = [n for n in self.notes if n["n"] not in skip]
        if not past:
            return []
        bag = lambda t: set(re.findall(r"\w{5,}", t.lower()))
        sets, now = [bag(n["idea"]) for n in past], bag(words)
        score = [sum(1 / sum(w in t for t in sets) for w in s & now) for s in sets]
        best = max(range(len(past)), key=score.__getitem__)
        got = [past[best]] if score[best] else []
        rest = [n for n in past if n not in got]
        return got + RNG.sample(rest, min(conf("settings")["ideas"]["older_shown"] - len(got), len(rest)))


def shown(n, letter=None, tongue=False):
    """tongue: also the words it was first thought in. Not for the chooser, who must not know who spoke how."""
    out = [f"NOTE {letter}" if letter else f"#{n['n']} ({n['day']}, {n['status']})", n["idea"], f"Wrong if: {n['wrong_if']}", f"From: {n['source']}"]
    if n.get("counted"):
        out.append(f"Counted: {n['counted']}")
    if tongue and n.get("tongue"):
        out.append(f"First thought in {n['tongue']}: {n['original']}\nLost in translation: {n['lost']}")
    return "\n".join(out)
