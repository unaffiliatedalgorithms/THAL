#!/usr/bin/env python3
"""Plays Claude Code's part with recorded events. No model needed. Run after any change; `selftest.py name` runs one test."""
import collections
import itertools
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.dont_write_bytecode = True
T = Path(__file__).resolve().with_name("thal.py")
CONFIG = T.parent.parent / "config"
TMP = Path(tempfile.mkdtemp())
os.environ["THAL_HOME"] = str(TMP / "unit")
sys.path.insert(0, str(T.parent))
from hearth import counters, draw, members as M
from hearth.session import Session

shipped = lambda name: json.loads((CONFIG / f"{name}.json").read_text(encoding="utf-8"))
one = lambda *stages: {"one": {"weight": 1, "about": "x", "stages": list(stages)}}
NOJUDGE, NEVER = {"judge": {"on": False}}, {"rounds": {"chance_per_turn": 0}}
BUSY, DONE = [{"type": "subagent", "status": "running"}], "<task-notification>agent came back</task-notification>"
Q = "why do my students stop asking questions after a few weeks"
LONG = "whole " * 160 + "ENDMARK"
HOLDS = "VERDICT: holds\nEVIDENCE: looked\nFIX: none"


def idea(t, **more):
    return f"IDEA: {t}\nWRONG IF: it is not so\nFROM: my guess" + "".join(f"\n{k}: {v}" for k, v in more.items())


def record(*uses, seen="", said=""):
    """An agent's own record of what it did."""
    lines = [[{"type": "tool_use", "name": n, "input": i}] for n, i in uses] + [[{"type": "tool_result", "content": seen}]]
    if said:
        lines.append([{"type": "tool_use", "name": "SubagentHandback", "input": {"message": said}}])
    p = TMP / f"record{time.time_ns()}.jsonl"
    p.write_text("\n".join(json.dumps({"message": {"content": c}}) for c in lines), encoding="utf-8")
    return {"agent_transcript_path": str(p)}


class Talk:
    """One conversation with its own THAL_HOME."""

    def __init__(self, name, tongue=0, forms=None, **settings):
        self.home, self.id, self.n = TMP / name, "s-" + name, 0
        (self.home / "config").mkdir(parents=True)
        self.judge_says()
        self.conf("settings", {"tongue": {"chance": tongue}, **settings})
        if forms:
            self.conf("formations", {**{k: None for k in shipped("formations")}, **forms})

    def conf(self, name, x):
        (self.home / "config" / f"{name}.json").write_text(json.dumps(x), encoding="utf-8")

    def judge_says(self, code=None, **v):
        v = {"chore": False, "done": True, "quote": "the pond is deeper", "missing": "", "new_claim": "", "wrong_if": "", **v}
        (self.home / "judge.py").write_text(code or f"import json;print(json.dumps({v!r}))", encoding="utf-8")

    def run(self, *argv, stdin=""):
        env = {**os.environ, "THAL_HOME": str(self.home), "THAL_JUDGE": json.dumps([sys.executable, str(self.home / "judge.py")])}
        p = subprocess.run([sys.executable, str(T), *argv], input=stdin, capture_output=True, text=True, encoding="utf-8", env=env)
        assert p.returncode == 0 and not p.stderr, p.stderr
        return p.stdout

    def event(self, e, **kw):
        out = self.run("hook", stdin=json.dumps({"session_id": self.id, "hook_event_name": e, **kw}))
        out = json.loads(out) if out.strip() else {}
        assert "systemMessage" not in out, out
        return out.get("reason") or (out.get("hookSpecificOutput") or {}).get("additionalContext", "")

    def say(self, words):
        return self.event("UserPromptSubmit", prompt=words)

    def fire(self, about=Q):
        self.say("/thal")
        return self.say("fire: " + about)

    def go(self, kind="seeker"):
        self.n += 1
        a = f"a{self.n}"
        return a, self.event("SubagentStart", agent_type="thal:" + kind, agent_id=a)

    def end(self, kind, a, words, **kw):
        return self.event("SubagentStop", agent_type="thal:" + kind, agent_id=a, last_assistant_message=words, **kw)

    def seek(self, words, **kw):
        return self.end("seeker", self.go()[0], words, **kw)

    def choose(self, which=0):
        """Picks by position, or by a piece of the idea. Returns what the chooser was told."""
        a, brief = self.go("chooser")
        letters = re.findall(r"NOTE ([A-Z])\n(.*)", brief)
        pick = letters[which][0] if isinstance(which, int) else next(c for c, first in letters if which in first)
        assert self.end("chooser", a, f"PICK: {pick}\nWHY: it moves them") == ""
        return brief

    def tool(self, kind):
        return self.event("PostToolUse", tool_name="Agent", tool_input={"subagent_type": "thal:" + kind})

    def stop(self, words, **kw):
        return self.event("Stop", last_assistant_message=words, **kw)

    def file(self, path, default=None):
        p = self.home / path
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default

    @property
    def state(self):
        return self.file(f"sessions/{self.id}.json")

    @property
    def book(self):
        return self.file("notebook.json", [])

    @property
    def last(self):
        return json.loads(max((self.home / "rounds").glob("*.json")).read_text(encoding="utf-8"))

    def judged(self):
        """Waits for the separate checker."""
        log = self.home / "log.txt"
        for _ in range(200):
            if "judge" in log.read_text(encoding="utf-8"):
                time.sleep(0.2)
                return self.state
            time.sleep(0.05)
        raise AssertionError("the judge never came")

    def turn(self, reply="well the pond is deeper than it looks " * 5, **verdict):
        (self.home / "log.txt").write_text("")
        self.judge_says(**verdict)
        self.say(Q)
        self.stop(reply)
        return self.judged()


# ---------- awake and asleep ----------
def test_switch():
    t = Talk("switch", **NEVER)
    assert t.say(Q) == "" and t.stop("x") == "" and not (t.home / "sessions").exists()
    assert "on in this" in t.say("/thal:thal")
    assert "MOVE" in t.say(Q) and "MOVE" not in t.say("ok thanks")
    assert "off" in t.say("thal off") and t.say(Q) == ""
    assert "MOVE" in t.say("/thal " + Q) and "off" in t.say("/thal:thal off") and t.say(Q) == ""
    assert "caught fire" in t.say("open file: x.py\n/thal:fire " + Q)
    assert "empty" in t.say("/thal:notebook")


# ---------- rounds ----------
def formation(name):
    t = Talk(name, forms={name: shipped("formations")[name]})
    (t.home / "notebook.json").write_text(json.dumps([{"n": i, "day": "d", "status": "open", "idea": f"OLD{i} students", "wrong_if": "x", "source": "y"} for i in range(1, 6)]))
    told = t.fire()
    assert "caught fire (asked)" in told and "thal:seeker" in told.split("NOW:")[1], told
    briefs, done = t.state["round"]["briefs"], 0
    assert len({b["who"] for b in briefs}) == len(briefs), "one member twice"
    for stage in sorted({b["stage"] for b in briefs}):
        n = sum(b["stage"] == stage for b in briefs)
        got = [None] * n
        threads = [threading.Thread(target=lambda i=i: got.__setitem__(i, t.go())) for i in range(n)]
        [x.start() for x in threads]
        [x.join() for x in threads]
        assert len({re.search(r"MOVE (\w+):", brief)[1] for _, brief in got}) == n, "two agents got one brief"
        for _, brief in got:
            assert Q in brief and brief.count("ENDMARK") == (done if stage else 0), "blindness or loss of an idea"
            assert not stage or "must use, break or extend" in brief
        for a, _ in got:
            assert t.end("seeker", a, idea(f"I{done} " + LONG)) == ""
            done += 1
    a, brief = t.go("chooser")
    assert brief.count("ENDMARK") == done and not any(re.search(rf"\b{b['who']}\b", brief) for b in briefs), "signed or cut"
    letters = re.findall(r"NOTE ([A-Z])", brief)
    assert "one of" in t.end("chooser", a, "PICK: I\nWHY: x")      # I is never dealt
    t.end("chooser", a, f"**PICK:** {letters[0]}\nWHY: it moves them")
    assert "thal:assayer" in t.tool("chooser") and "thal:assayer" in t.stop("early reply"), "unfinished round went through"
    a, brief = t.go("assayer")
    assert brief.count("ENDMARK") == 1
    t.end("assayer", a, HOLDS)
    assert "Tested: holds" in t.tool("assayer") and "ENDMARK" in t.tool("assayer")
    assert t.stop("the pond is deeper " * 10) == "" and t.last["complete"] and t.last["assay"]["verdict"] == "holds"
    assert sum(n["status"] == "holds" for n in t.book) == 1 and not t.judged()["debt"]


def test_formations():
    for name in shipped("formations"):
        formation(name)


def test_failures_are_visible():
    t = Talk("fail", forms=one(["question", "friction", "freedom"]))
    t.fire()
    x, y, z = (t.go()[0] for _ in range(3))
    assert "missing: IDEA" in t.end("seeker", x, "I can't help with that") and t.end("seeker", x, "I can't help with that") == ""
    t.end("seeker", y, "Done, goodbye.", **record(said=idea("HANDED")))
    assert "HANDED" in t.book[-1]["idea"]
    a, _ = t.go("chooser")
    t.end("chooser", a, "PICK: none\nWHY: plain is better")
    assert "still out" in t.tool("chooser") and t.stop("fine") == ""
    assert "can't help" in str(t.last["trouble"]) and "never came back" in str(t.last["trouble"]) and not t.last["complete"]
    t.fire()
    t.stop("I just answered")
    assert t.last["trouble"] == ["never started"]
    t.fire()
    t.go()
    assert t.stop("w", background_tasks=BUSY) == "" and t.state["round"], "settled while agents ran"
    assert "still out" in t.say("by the way what do you think of the weather") and t.state["round"]["briefs"][0]["agent"]


def test_agents_behind_the_talk():
    t = Talk("behind", forms=one(["question", "freedom"], ["friction"]), **NOJUDGE)
    t.say("/thal:thal")
    t.say("/thal:fire " + Q)
    x, y = t.go()[0], t.go()[0]
    assert t.stop("looking into it", background_tasks=BUSY) == ""
    t.end("seeker", x, idea("A " + LONG))
    assert "1 seeker(s) still out" in t.say(DONE)
    t.stop("", background_tasks=BUSY)
    t.end("seeker", y, idea("B " + LONG))
    assert "start 1 `thal:seeker`" in t.say(DONE)
    z, brief = t.go()
    assert brief.count("ENDMARK") == 2 and "MOVE friction" in brief
    t.end("seeker", z, idea("C " + LONG))
    assert "thal:chooser" in t.stop("forgot")
    t.choose(1)
    assert "thal:assayer" in t.say(DONE)
    t.end("assayer", t.go("assayer")[0], "VERDICT: wrong\nEVIDENCE: e\nFIX: none")
    told = t.say(DONE)
    assert "ENDMARK" in told and "Tested: wrong" in told
    assert t.stop("the reply") == "" and t.last["complete"] and t.last["reply"] == "the reply" and t.state["round"] is None
    t.fire()
    for _ in range(3):
        t.seek(idea("x"))
    t.choose()
    t.go("assayer")
    t.stop("r")
    assert t.last["assay"]["verdict"] == "unchecked" and not t.last["complete"], "an idea nobody tested passed as tested"


def test_long_talk_never_cuts_an_idea():
    t = Talk("long", forms=one(["question", "friction", "freedom"], ["teaching"]), **NOJUDGE)
    t.say("/thal")
    t.say(Q)
    for _ in range(3):
        t.stop("reply " * 900)
        t.say("talk " * 900)
    t.stop("x")
    t.fire("message " * 700)
    for i in range(3):
        t.seek(idea(f"START{i} " + "whole " * 160 + f"END{i}"))
    brief = t.go()[1]
    assert all(f"START{i}" in brief and f"END{i}" in brief for i in range(3)) and len(brief) < 9900 and "message" in brief, len(brief)


# ---------- the checker ----------
def test_checker():
    t = Talk("judge", **NEVER)
    t.say("/thal")
    assert not t.turn(new_claim="ponds")["debt"] and t.book[-1]["idea"] == "ponds"
    assert "could not quote" in t.turn(quote="words it never said")["debt"]
    told = t.say(Q)
    assert "found it missing" in told and "-4 missed" in told
    assert "no point" in t.turn(done=False, missing="no point named")["debt"] and not t.turn(done=False, chore=True)["debt"]
    t.turn(new_claim="captains whistle whenever harbours empty")
    k = len(t.book)
    assert t.turn(new_claim="whenever harbours empty, captains whistle")["stale"] == 1 and len(t.book) == k, "old words passed as new"
    t.turn(new_claim="something else entirely about ladders")
    for _ in range(3):
        t.turn()
    assert "caught fire (nothing new for 3" in t.say(Q)


def test_checker_cannot_run():
    t = Talk("down", **NEVER)
    t.say("/thal")
    t.say(Q)
    t.judge_says(code="import sys;sys.exit('not signed in')")
    t.stop("well the pond is deeper than it looks " * 5)
    t.judged()
    assert "checker could not run" in t.say(Q) and "checker could not run" not in t.say(Q)
    assert "not signed in" in (t.home / "log.txt").read_text()


# ---------- counted, not asked ----------
def test_lookups_and_links():
    t = Talk("count", forms=one(["substrate"]), **NOJUDGE)
    t.fire()
    a, brief = t.go()
    assert re.search(r"ROLL: d20 = \d+.*Take number [2-5]", brief)
    assert "0 lookups" in t.end("seeker", a, idea("x"), **record())
    source = "IDEA: y\nWRONG IF: z\nFROM: https://www.a.org/p, https://b.org/q and https://made.up/x"
    t.end("seeker", a, source, **record(("WebFetch", {"url": "https://a.org/p/"}), ("WebSearch", {"query": "q"}), seen="see https://b.org/q here"))
    c = t.book[-1]["counted"]
    assert "2 lookups" in c and "opened: https://www.a.org/p" in c and "only seen in a search: https://b.org/q" in c and "NEVER SEEN: https://made.up/x" in c, c
    assert "NEVER SEEN" in t.choose()
    a, _ = t.go("assayer")
    assert "0 lookups" in t.end("assayer", a, HOLDS, **record())
    t.end("assayer", a, HOLDS, **record())
    t.stop("r")
    assert t.last["assay"]["verdict"] == "unsupported" and not t.last["complete"]


def talked(*pairs):
    s = Session("u")
    for they, we in pairs:
        if s.stats:
            s.stats[-1]["taken"] = counters.taken_up(they, s.recent)
        s.words = they
        s.stats.append(counters.measure(we, len(they.split()), s.recent))
        s.remember(we)
    return s, counters.push(s)


def test_gauges():
    p = talked((Q, "Exactly, the harbour empties when captains stop whistling."), (Q, "You're right, something about ladders and grammar."))[1]
    assert p.moves["friction"] == 3 and "2 of your last 2" in p.lines[0]
    assert "agreeing" not in talked((Q, "Yesterday it rained."), (Q, "Greater ladders exist."))[1].die, "agreement seen inside another word"
    same = "the harbour empties whenever every captain stops whistling across the frozen northern water because sailors forget their songs entirely before the winter arrives"
    p = talked((Q, same), (Q, same))[1]
    assert "100%" in p.lines[0] and "harbour" in p.lines[0] and p.die == {"repeating": 3}
    s, _ = talked((Q, same), ("so the harbour empties because of whistling captains", "Fine."))
    assert s.stats[0]["taken"] and not talked((Q, same), ("I had soup today and it rained", "Fine."))[0].stats[0]["taken"]
    assert set(r["when"][0] for r in shipped("gauges").values()) <= set(counters.numbers(s)), "a gauge asks for a number nobody counts"
    p = talked(*[(Q, f"Word{i} then what would change?") for i in range(4)])[1]
    assert p.moves["question"] < 1 and any("End this one with a statement" in x for x in p.lines)
    p = talked((Q * 3, "a"), (Q * 3, "b"), (Q * 3, "c"), ("no", "d"))[1]
    assert any("getting shorter" in x for x in p.lines) and "not taken up" in p.die
    p = talked(("x", "Perhaps it might be so, maybe."))[1]
    assert p.will["commit"] == 3 and len(p.lines) <= 2
    assert talked((Q, "A plain true sentence about ponds."))[1].lines == [] and counters.push(Session("u")).lines == []


def test_die_goes_further_out_when_stuck():
    def share(stale):
        s, _ = talked((Q, "A plain true sentence about ponds."))
        s.stale = stale
        c = collections.Counter(draw.roll(counters.push(s).die)["rank"] for _ in range(4000))
        return {k: round(c[k] / 4000, 2) for k in (2, 3, 4, 5)}
    a, b = share(0), share(2)
    assert b[5] > a[5] + 0.1
    print("  answer taken, 1 = most expected. Normally", a, "after two replies with nothing new", b)


def test_tokens_are_counted():
    t = Talk("tokens", forms=one(["question"]), **NOJUDGE)
    t.fire()
    use = lambda i, **u: json.dumps({"message": {"id": i, "usage": u, "content": []}})
    p = TMP / "usage.jsonl"
    p.write_text("\n".join([use("m1", input_tokens=5, cache_creation_input_tokens=1000, output_tokens=1), use("m1", input_tokens=5, cache_creation_input_tokens=1000, output_tokens=40), use("m2", cache_read_input_tokens=1000, output_tokens=60)]))
    t.end("seeker", t.go()[0], idea("x"), agent_transcript_path=str(p))
    t.end("chooser", t.go("chooser")[0], "PICK: none\nWHY: w")
    t.stop("r")
    assert t.last["spent"]["a1"] == {"role": "seeker", "lookups": 0, "new": 1005, "reread": 1000, "written": 100, "requests": 2}, t.last["spent"]
    assert "1,105 new per round, 1,000 reread" in t.run("status")


def test_nothing_is_paid_for_twice():
    t = Talk("thrift", forms=one(["question"]), **NEVER)
    t.fire()
    a, _ = t.go()
    t.end("seeker", a, "I can't")
    t.end("seeker", a, "I can't")
    assert "nothing was picked" in t.tool("seeker") and t.stop("r") == "", "a chooser was asked to choose from nothing"
    assert [("How to say it" in t.say(Q)) for _ in range(8)].count(True) == 2 and t.say("ok thanks") == ""


# ---------- tongues ----------
SAY = {
    "Hebrew": "הרעיון הוא שהשאלות עולות להם ביוקר", "Arabic": "الفكرة هي أن السؤال يكلفهم الكثير", "Japanese": "質問することは、かれらにとってとてもたかくつく",
    "Chinese": "提问对他们来说代价太高所以他们沉默", "Korean": "질문하는 것은 그들에게 너무 비싸다", "Hindi": "सवाल पूछना उनके लिए बहुत महंगा है",
    "Greek": "η ερώτηση τους κοστίζει πολύ ακριβά", "Russian": "вопрос обходится им слишком дорого",
    "Finnish": "kysymys on kallis ja se maksaa liikaa, mutta kukaan ei sano", "Turkish": "soru sormak çok pahalı ve bu bir bedel",
    "loops": "asking → exposure (+) → shame (+) -> asking (-)", "code": "while term:\n    if asked:\n        cost = cost + 1\n    return silence",
    "proof": "P1. asking is free\nP2. they are curious\n3) they stop, contradiction", "ledger": "| who | pays | gets |\n| asker | face | nothing |",
    "Classical Chinese": "問者失其面而默者無咎，故學者不問也", "emoji": "🙋🙋🙋👀😳 → 🙋👀😳 → 🤐🤐🤐", "music": "V:1 students, V:2 the class\nM:4/4\nL:1/4\nK:Dm\nV:1\nd f a z | d f z z | d z z z |\nV:2\nz z z ^c | z z ^c ^c |",
    "chess": "White asks, Black is the class.\n1. e4 e5 2. Nf3 Nc6 3. Bb5 a6? 4. Bxc6!", "lean": "axiom Student : Type\naxiom asks : Student → Prop\naxiom loses_face : ∀ s, asks s → Cost s\ntheorem keeps_asking (s : Student) : asks s := by\n  sorry",
    "voices": "Mira: I asked once.\nTom: So did I.\nMira: Never again.",
}


def test_tongue_signs():
    all_ = M.tongues()
    assert set(SAY) == set(all_), "every tongue needs a sample here"
    assert not [k for k in SAY if not all_[k].spoken(SAY[k])]
    plain = ["Asking a question costs the student standing in front of the others, so the price rises each week until nobody pays it: that is the whole idea.",
             "Eine Frage kostet den Schüler etwas vor den anderen, also steigt der Preis jede Woche, bis ihn niemand mehr zahlt."]
    assert not [k for k in SAY for p in plain if all_[k].spoken(p)], "plain talk taken for a tongue"
    assert not all_["Classical Chinese"].spoken(SAY["Chinese"]) and not all_["Classical Chinese"].spoken("其实这是学生之间的而且他们以为的"), "modern Chinese taken for classical"


def test_which_tongues_play():
    def drawn(name, **tongue):
        t = Talk(name, forms=one(["question", "friction", "freedom"]), **NOJUDGE)
        t.conf("settings", {**NOJUDGE, "tongue": {"chance": 1, **tongue}})
        got = set()
        for _ in range(12):
            t.fire()
            got |= {b["tongue"] for b in t.state["round"]["briefs"]}
        return got - {None}, t.run("status")
    got, out = drawn("only", only=["chess", "lean"])
    assert got == {"chess", "lean"} and "in play: chess, lean" in out, got
    got, _ = drawn("kinds", only=["notation"], never=["emoji"])
    assert got and all(M.tongues()[k].kind == "notation" for k in got) and "emoji" not in got
    assert drawn("none", never=["language", "notation"])[0] == set()
    t = Talk("typo", **NOJUDGE)
    t.conf("settings", {"tongue": {"only": ["ches"]}})
    t.say("/thal")
    out = t.run("hook", stdin=json.dumps({"session_id": t.id, "hook_event_name": "UserPromptSubmit", "prompt": "fire: " + Q}))
    assert "does not exist: ches" in out, "a typo in the settings went unnoticed"


def test_tongues_in_a_round():
    t = Talk("tongue", tongue=1, forms=one(["question", "friction", "freedom"]), **NOJUDGE)
    t.fire()
    briefs = t.state["round"]["briefs"]
    assert sum(b["tongue"] is None for b in briefs) == 1, briefs
    lied = spoke = None
    for b in briefs:
        a, brief = t.go()
        assert ("TONGUE" in brief) == bool(b["tongue"])
        if not b["tongue"]:
            assert t.end("seeker", a, idea("plain one")) == ""
            continue
        assert "ORIGINAL" in t.end("seeker", a, idea("no original"))
        if not lied:
            lied = b["tongue"]
            t.end("seeker", a, idea("only claimed", ORIGINAL="just plain words here"))
        else:
            spoke = b["tongue"]
            t.end("seeker", a, idea("thought elsewhere", ORIGINAL=SAY[spoke], LOST="a shade"))
    n = next(n for n in t.book if n["idea"] == "thought elsewhere")
    assert (n["tongue"], n["original"], n["lost"]) == (spoke, SAY[spoke], "a shade")
    brief = t.choose("thought elsewhere")
    assert SAY[spoke] not in brief and "First thought" not in brief, "the chooser learned who spoke how"
    a, brief = t.go("assayer")
    assert SAY[spoke] in brief
    t.end("assayer", a, HOLDS)
    assert SAY[spoke] in t.tool("assayer")
    t.stop("r")
    assert any("did not use " + lied in x for x in t.last["trouble"]) and sum(b["tongue"] is None for b in t.last["briefs"]) == 2
    assert t.file("weights.json")["tongues"][spoke]["kept"] == 0.6
    out = t.run("status")
    assert re.search(r"any tongue +1 +picked 100% +held 100%", out) and re.search(r"plain +2 +picked +0%", out), out
    print("\n".join("  " + x for x in out.splitlines() if "picked" in x))


def test_nobody_is_sent_to_the_persons_own_tongue():
    t = Talk("russian", tongue=1, forms=one(["*", "*", "*"]), **NOJUDGE)
    t.fire("почему мои ученики перестают задавать вопросы через несколько недель")
    assert all(b["tongue"] != "Russian" for b in t.state["round"]["briefs"])


# ---------- yours on top ----------
def test_overrides():
    t = Talk("own", forms=one(["poet"]))
    for path, words in (("moves/poet.md", "needs: person\nleaves: a line\nfails: rhymes\n---\nSay it in one line."), ("texts/voice.md", "MY VOICE")):
        (t.home / path).parent.mkdir()
        (t.home / path).write_text(words)
    t.conf("will", {k: None for k in shipped("will") if k != "try"})
    told = t.fire()
    assert "MY VOICE" in told and "Make it testable" in told and "Say it in one line" in t.go()[1]


def test_texts_and_lines_are_all_used():
    code = "\n".join(p.read_text(encoding="utf-8") for p in (T.parent / "hearth").glob("*.py"))
    unused = [k for k in shipped("lines") if f'"{k}"' not in code] + [p.stem for p in (T.parent.parent / "texts").glob("*.md") if f'"{p.stem}"' not in code]
    assert not unused, unused


def test_it_can_be_installed():
    home = T.parent.parent / ".claude-plugin"
    plugin, market = (json.loads((home / f"{x}.json").read_text(encoding="utf-8")) for x in ("plugin", "marketplace"))
    assert market["name"] == "thal-home" and [(p["name"], p["source"]) for p in market["plugins"]] == [(plugin["name"], "./")]


# ---------- the dice over a long talk ----------
def test_dice():
    t = Talk("dice", tongue=0.5, **NOJUDGE)
    t.say("/thal")
    who, tongues, faces, fires = collections.Counter(), collections.Counter(), [], 0
    for i in range(150):
        t.say(Q)
        s = t.state
        briefs = (s["round"] or {"briefs": []})["briefs"]
        fires += bool(briefs)
        faces.append(s["will"]["face"])
        who.update([s["move"]] if s["move"] else [b["who"] for b in briefs])
        tongues.update(b["tongue"] or "plain" for b in briefs)
        t.stop("x")
        if i == 30:
            (t.home / "notebook.json").write_text(json.dumps([{"n": 1, "day": "d", "status": "wrong", "idea": "OLD", "wrong_if": "x", "source": "y"}]))
    held = [len(list(g)) for _, g in itertools.groupby(faces)][:-1]
    assert set(who) == set(M.members()) and min(who.values()) >= 5, who
    assert 25 < fires < 75 and set(faces) == set(shipped("will")) and set(held) <= {2, 3, 4} and len(tongues) > 10, (fires, held, tongues)
    print(f"  {fires} rounds in 150 messages; plain {tongues['plain']}, in a tongue {sum(tongues.values()) - tongues['plain']}, tongues used {len(tongues) - 1}")


if __name__ == "__main__":
    want = sys.argv[1:]
    for name, test in [(k[5:], v) for k, v in list(globals().items()) if k.startswith("test_")]:
        if not want or name in want:
            test()
            print("ok  ", name)
