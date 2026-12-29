"""What is counted about the talk, and what follows from it. The rules themselves are in config/gauges.json."""
import functools
import operator
import re
from dataclasses import dataclass, field

from .store import conf, text

OPS = {">": operator.gt, ">=": operator.ge, "<": operator.lt, "<=": operator.le, "==": operator.eq}


@functools.lru_cache(None)
def patterns():
    w = conf("words")
    alt = lambda xs: "|".join(map(re.escape, sorted(xs, key=len, reverse=True)))
    return re.compile(rf"\b({alt(w['hedges'])})\b", re.I), re.compile(rf"\W*({alt(w['agreeing'])})\b", re.I), frozenset(w["common"].split())


def content(t):
    """The words that carry something."""
    return {w for w in re.findall(r"\w{5,}", t.lower()) if w not in patterns()[2]}


def grams(t):
    w = re.findall(r"\w+", t.lower())
    return [tuple(w[i : i + 3]) for i in range(len(w) - 2)]


def repeated(new, old):
    """Neighbouring repeats joined into the passages they came from, longest first."""
    runs, run = [], []
    for g in new + [None]:
        if g in old:
            run = run + [g[2]] if run else list(g)
        elif run:
            runs.append(run)
            run = []
    return [" ".join(r[:9]) for r in sorted(runs, key=len, reverse=True) if content(" ".join(r))][:3]


def measure(reply, their_words, recent):
    """One line of numbers per reply."""
    hedge, agree, _ = patterns()
    old = {g for x in recent[-conf("settings")["gauges"]["echo_from_replies"] :] for g in grams(x["we"])}
    new = grams(reply)
    n = max(1, len(reply.split()))
    return {
        "words": n, "theirs": their_words, "taken": None,
        "asks": int(reply.rstrip(" *_`\"')»”").endswith("?")),
        "agrees": int(bool(agree.match(reply))),
        "hedges": round(100 * len(hedge.findall(reply)) / n, 1),
        "echo": round(sum(g in old for g in new) / len(new), 2) if len(new) > 20 else 0.0,
        "phrases": repeated(new, old),
        "links": len(re.findall(r"https?://", reply)),
    }


def taken_up(words, recent):
    """Did they use words that only THAL had brought? A rough sign, and the only one that comes from the person."""
    *before, last = recent
    fresh = content(last["we"]) - content(" ".join(x["they"] for x in recent)) - content(" ".join(x["we"] for x in before))
    return int(len(fresh & content(words)) >= conf("settings")["gauges"]["taken_from_words"])


def numbers(s):
    """Every name that a rule in gauges.json can use."""
    S = s.stats
    if not S:
        return {}
    last, theirs = S[-1], [x["theirs"] for x in S[-4:]]
    taken = [x["taken"] for x in S if x["taken"] is not None]
    trailing = lambda xs, hit: next((i for i, x in enumerate(reversed(xs)) if not hit(x)), len(xs))
    return {
        "echo": last["echo"], "phrases": "; ".join(last["phrases"]) or "scattered", "hedges": last["hedges"],
        "agreed_of_3": sum(x["agrees"] for x in S[-3:]), "last_3": len(S[-3:]),
        "asked_of_4": sum(x["asks"] for x in S[-4:]), "last_4": len(S[-4:]),
        "without_links": trailing(S, lambda x: not x["links"]),
        "ignored_in_a_row": trailing(taken, lambda x: not x), "taken": taken[-1] if taken else 0,
        "their_words": ", ".join(map(str, theirs)), "their_shrink": theirs[-1] / max(1, sum(theirs[:-1]) / 3) if len(theirs) == 4 else 1,
        "stale": s.stale, "missed": int(bool(s.debt)), "wrong": int(s.wrong),
    }


@dataclass
class Push:
    """What the numbers do: likelier moves and faces, a modifier for the die, a few lines for the model."""
    moves: dict = field(default_factory=dict)
    will: dict = field(default_factory=dict)
    die: dict = field(default_factory=dict)
    lines: list = field(default_factory=list)

    def text(self):
        return text("counted", lines="\n".join(f"- {x}" for x in self.lines))


def push(s):
    n, p, said = numbers(s), Push(), []
    for name, rule in conf("gauges").items() if n else ():
        key, op, limit = rule["when"]
        if not OPS[op](n[key], limit):
            continue
        for into, more in ((p.moves, rule.get("moves", {})), (p.will, rule.get("will", {}))):
            for k, v in more.items():
                into[k] = into.get(k, 1) * v
        if rule.get("die"):
            p.die[name] = rule["die"] * (n[rule["die_times"]] if "die_times" in rule else 1)
        if rule.get("say"):
            said.append((rule["first"], rule["say"].format(**n)))
    p.lines = [x for _, x in sorted(said, key=lambda x: -x[0])[: conf("settings")["gauges"]["max_lines"]]]
    return p
