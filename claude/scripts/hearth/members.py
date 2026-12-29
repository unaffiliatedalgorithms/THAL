"""Who can be called, and in which tongue. Both are files: a new member or tongue needs no code."""
import re
from dataclasses import dataclass

from .draw import RNG, Pool
from .store import HOME, ROOT, conf, read, text


@dataclass(frozen=True)
class Member:
    name: str
    move: str
    leaves: str
    fails: str
    needs: str = "person"   # person: the talk is enough; world: must go and look; old: gets the notebook
    glyph: str = ""

    @classmethod
    def load(cls, path):
        head, _, body = read(path).partition("\n---\n")
        fields = {k.strip(): v.strip() for k, v in (l.split(":", 1) for l in head.splitlines() if ":" in l)}
        return cls(name=path.stem, move=body.strip(), **{k: v for k, v in fields.items() if k in cls.__dataclass_fields__})

    def text(self):
        return text("move", name=self.name, move=self.move, leaves=self.leaves, fails=self.fails)


def members():
    """moves/*.md of the plugin; yours in THAL_HOME/moves win."""
    return {p.stem: Member.load(p) for folder in (ROOT / "moves", HOME / "moves") for p in sorted(folder.glob("*.md"))}


def callable_now(notebook):
    return {k: m for k, m in members().items() if m.needs != "old" or notebook.notes}


@dataclass(frozen=True)
class Tongue:
    name: str
    how: str
    sign: str
    at_least: int
    weight: float = 1
    kind: str = "notation"      # or language
    unless: str = ""            # a sign that it is something else after all

    def spoken(self, t):
        """Code can see whether a tongue was used. Nobody has to say so."""
        return len(re.findall(self.sign, t, re.I)) >= self.at_least and not (self.unless and re.search(self.unless, t))

    def text(self):
        return text("tongue", name=self.name, how=self.how)


def tongues():
    return {k: Tongue(k, **v) for k, v in conf("tongues").items()}


def in_play():
    """settings.json, tongue.only and tongue.never: names or kinds. An empty only means all."""
    rule = conf("settings")["tongue"]
    listed = lambda t, xs: t.name in xs or t.kind in xs
    known = {x for t in tongues().values() for x in (t.name, t.kind)}
    strange = [x for x in rule["only"] + rule["never"] if x not in known]
    if strange:
        raise ValueError(f"settings.json names a tongue that does not exist: {', '.join(strange)}")
    return {k: t for k, t in tongues().items() if t.weight > 0 and (not rule["only"] or listed(t, rule["only"])) and not listed(t, rule["never"])}


def assign_tongues(n, words, weights):
    """One entry per seeker: a tongue or None. Some always stay plain, for comparison and as a net."""
    rule, all_ = conf("settings")["tongue"], in_play()
    pool = Pool("tongues", {k: t.weight for k, t in all_.items() if not t.spoken(words)}, weights)
    odd = [RNG.random() < rule["chance"] for _ in range(n)]
    for i in RNG.sample(range(n), min(n, rule["keep_plain"])):
        odd[i] = False
    drawn = iter(pool.draw(sum(odd)))
    return [next(drawn, None) if x else None for x in odd]
