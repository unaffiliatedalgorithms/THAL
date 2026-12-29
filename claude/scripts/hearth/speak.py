"""Before the reply: is THAL awake, and is this turn one head or a round?"""
import re

from . import draw
from .counters import push, taken_up
from .draw import RNG, Pool, Weights, even
from .members import assign_tongues, callable_now
from .notebook import Notebook, shown
from .rounds import Brief, Round
from .store import clip, conf, line, log, text

CALL = re.compile(r"(?:^|\n)\s*/(?:thal:(thal|fire|notebook)|(thal))(?![\w:-])[ \t]*(.*)", re.S)    # an editor may put its open file before the command
FIRE = re.compile(r"\s*fire\s*[:,]\s*(.+)", re.I | re.S)
OFF = r"(off|stop|sleep)\W*$"
BACK = re.compile(r"\s*<(task-notification|agent-message|system-reminder|local-command|command-)")


def voice(s):
    """The skill has said it once and every reminder stays in the talk for good, so it comes back only now and then."""
    return text("voice") if s.turn % conf("settings")["voice"]["every"] == 1 % conf("settings")["voice"]["every"] else ""


def spark(s, book, weights, p):
    can = callable_now(book)
    m = can[Pool("moves", even(can), weights, p.moves).draw()[0]]
    s.kind, s.move, s.by = "spark", m.name, m.name
    r = draw.roll(p.die)
    return text("spark", debt=s.debt, counted=p.text(), move=m.text(), old="\n\n".join(map(shown, book.older(s.words))) if m.needs == "old" else "",
                roll=text("roll", how=draw.how(r), rank=r["rank"]), will=conf("will")[s.will["face"]], length=draw.length(len(s.words.split())), voice=voice(s))


def fire(s, book, weights, p, why):
    can = callable_now(book)
    forms = {k: f for k, f in conf("formations").items() if all(x == "*" or x in can for stage in f["stages"] for x in stage)}
    name = Pool("formations", {k: f["weight"] for k, f in forms.items()}, weights).draw()[0]
    seats = [(i, x) for i, stage in enumerate(forms[name]["stages"]) for x in stage]
    named = {x for _, x in seats if x != "*"}
    for x in named:
        weights.used("moves", x)
    free = iter(Pool("moves", even(can), weights, p.moves).draw(sum(x == "*" for _, x in seats), without=named))
    seats = [(i, who) for i, x in seats for who in [next(free, None) if x == "*" else x] if who]
    briefs = []
    for (stage, who), tongue in zip(seats, assign_tongues(len(seats), s.words, weights)):
        r = draw.roll(p.die)
        briefs.append(Brief(who, stage, {"how": draw.how(r), "rank": r["rank"]}, tongue))
    s.kind, s.move = "fire", ""
    s.round = Round(name, why, s.will["face"], s.words, s.talk(), briefs)
    return text("fire", why=why, form=name, about=forms[name]["about"], debt=s.debt, counted=p.text(), stages=len(forms[name]["stages"]), now=s.round.step(book)[1],
                will=conf("will")[s.will["face"]], length=draw.length(len(s.words.split())), voice=text("voice"))


def command(s, words):
    """(what to say now, or None; the message without the command; whether a round was asked for)"""
    call = CALL.search(words)
    if call:
        what, rest = call[1] or call[2], call[3].strip()
        if what == "notebook":
            notes = "\n\n".join(shown(n, tongue=True) for n in Notebook().notes[-12:])
            return line("notebook", notes=clip(notes, 8500) or line("empty")), "", False
        if not re.match(OFF, rest, re.I):
            s.on = True
            if not rest:
                s.rest()
                return line("on_fire" if what == "fire" else "on"), "", False
            words = rest
            if what == "fire":
                return None, words, True
        else:
            words = "thal off"
    if re.match(r"\s*thal[ ,]+" + OFF, words, re.I) and s.on or call and words == "thal off":
        s.on = False
        s.rest()
        return line("off"), "", False
    m = FIRE.match(words)
    return None, m[1] if m else words, bool(m)


def before(event, s):
    words, book, rule = event.get("prompt") or "", Notebook(), conf("settings")["rounds"]
    if BACK.match(words):       # an agent came back, not the person
        return line("next", step=s.round.step(book)[1]) if s.on and s.round else None
    if not CALL.search(words) and (not s.on or re.match(r"\s*/[\w:-]+(\s|$)", words)):
        return None
    say, words, asked = command(s, words)
    if say:
        return say
    if s.round and s.round.busy and not asked:
        return line("still_out", words=clip(s.round.words, 200)) + "\n\n" + text("voice")
    weights = Weights()
    if s.round:
        s.round.settle("", weights, "cut short by the next message")
    s.rest()
    s.words = clip(words, 5000)
    if len(words.split()) < rule["min_words"] and not asked:
        weights.save()
        return None
    weights.tick()
    s.turn += 1
    if s.stats and s.recent:
        s.stats[-1]["taken"] = taken_up(words, s.recent)
        if s.by and s.stats[-1]["taken"]:
            weights.reward("moves", s.by, "taken")
    p = push(s)
    s.will = draw.will(s.will, weights, p.will)
    s.heat = min(1.0, s.heat + rule["chance_per_turn"])
    why = "asked" if asked else line("why_stuck", n=s.stale) if s.stale >= rule["stuck_after"] else "chance" if s.turn > 1 and RNG.random() < s.heat else ""
    if why:
        out = fire(s, book, weights, p, why)
        s.heat, s.stale = 0.0, 0
    else:
        out = spark(s, book, weights, p)
    if s.judge_down and not s.told:
        s.told = True
        out += "\n\n" + line("judge_down")
    s.debt, s.wrong = "", False
    weights.save()
    who = "/".join(b.who + (f"({b.tongue})" if b.tongue else "") for b in s.round.briefs) if why else s.move
    log(f"{s.id[:8]} {s.kind} {s.round.form if why else ''} {who} will={s.will['face']} {why}")
    return out
