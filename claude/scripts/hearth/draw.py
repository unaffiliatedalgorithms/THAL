"""Every die and every weighted draw. Members, faces of will, tongues and formations all go through Pool."""
import os
import random

from .store import HOME, conf, dump, load

RNG = random.Random(os.environ["THAL_SEED"]) if os.environ.get("THAL_SEED") else random.SystemRandom()


class Weights:
    """What has proved useful, and when it was last used. One file for all pools."""

    def __init__(self):
        self.data = {"turn": 0, **load(HOME / "weights.json", {})}

    def save(self):
        dump(HOME / "weights.json", self.data)

    def tick(self):
        self.data["turn"] += 1

    @property
    def turn(self):
        return self.data["turn"]

    def entry(self, pool, name):
        return self.data.setdefault(pool, {}).setdefault(name, {"kept": 0.0, "last": -99})

    def used(self, pool, name):
        self.entry(pool, name)["last"] = self.turn

    def reward(self, pool, name, what):
        e = self.entry(pool, name)
        e["kept"] = min(conf("settings")["draw"]["kept_max"], e["kept"] + conf("settings")["reward"][what])

    def fade(self, pool, name):
        self.entry(pool, name)["kept"] *= conf("settings")["draw"]["fade"]


class Pool:
    """Useful ones come more often, those just used less, and nobody ever drops out."""

    def __init__(self, name, base, weights, push=None):
        self.name, self.base, self.weights, self.push = name, base, weights, push or {}

    def chance(self, x):
        rule = conf("settings")["draw"]
        e = self.weights.entry(self.name, x)
        rested = min(1.0, max(0.1, (self.weights.turn - e["last"]) / rule["rest_turns"]))
        return max(rule["floor"], (1 + e["kept"]) * rested) * self.base[x] * self.push.get(x, 1)

    def draw(self, n=1, without=()):
        left, got = [x for x in self.base if x not in without], []
        while left and len(got) < n:
            x = RNG.choices(left, [self.chance(y) for y in left])[0]
            left.remove(x)
            got.append(x)
            self.weights.used(self.name, x)
        return got

    def shares(self):
        c = {x: self.chance(x) for x in self.base}
        return sorted(((x, v / sum(c.values())) for x, v in c.items()), key=lambda p: -p[1])


def even(d):
    return {k: 1 for k in d}


def will(held, weights, push):
    """A roll is held for some turns. Will that changes every turn is only noise."""
    if not held or held["left"] <= 0:
        face = Pool("will", even(conf("will")), weights, push).draw(without={(held or {}).get("face")})[0]
        held = {"face": face, "left": RNG.randint(*conf("settings")["will"]["holds"])}
    return {**held, "left": held["left"] - 1}


def roll(mods):
    """How far from the expected answer: a die plus what was counted. The model lists, the die picks."""
    rule = conf("settings")["roll"]
    die = RNG.randint(1, rule["sides"])
    total = die + sum(mods.values())
    return {"die": die, "mods": mods, "sum": total, "rank": next(r for top, r in rule["ranks"] if total <= top)}


def how(r):
    return f"d{conf('settings')['roll']['sides']} = {r['die']}" + "".join(f", {v:+} {k}" for k, v in r["mods"].items()) + (f", makes {r['sum']}" if r["mods"] else "")


def length(their_words):
    """Rolled around what they write themselves, so that replies do not all come out alike."""
    rule = conf("settings")["length"]
    middle = min(rule["max"], max(rule["min"], rule["base"] + rule["per_word_of_theirs"] * their_words))
    return int(round(middle * RNG.choice(rule["spread"]), -1))
