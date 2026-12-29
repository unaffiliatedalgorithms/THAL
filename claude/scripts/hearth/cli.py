"""The hooks, and what you can ask by hand."""
import collections
import contextlib
import json
import os
import sys

from . import agents
from .after import after, judge
from .counters import push
from .draw import Pool, Weights, even
from .members import in_play, members, tongues
from .notebook import Notebook, shown
from .session import Session
from .speak import before
from .store import HOME, alone, conf, line, load, log, read


def context(event, words):
    return words and {"hookSpecificOutput": {"hookEventName": event, "additionalContext": words}}


def block(why):
    return why and {"decision": "block", "reason": why}


def on_tool(d, s):
    """The skill was called by the model, or one of our agents was started or came back."""
    if d.get("tool_name") == "Skill":
        s.on = s.on or (d.get("tool_input") or {}).get("skill") in ("thal", "thal:thal")
        return None
    mine = (d.get("tool_input") or {}).get("subagent_type") in agents.ROLES
    return line("next", step=s.round.step(Notebook())[1]) if mine and s.round else None


EVENTS = {
    "UserPromptSubmit": lambda d, s: context("UserPromptSubmit", before(d, s)),
    "PostToolUse": lambda d, s: context("PostToolUse", on_tool(d, s)),
    "SubagentStart": lambda d, s: context("SubagentStart", agents.start(d, s, Notebook())),
    "SubagentStop": lambda d, s: block(agents.stop(d, s, Notebook())),
    "Stop": lambda d, s: block(after(d, s)),
}


def hook():
    if os.environ.get("THAL_INSIDE"):
        return
    d = json.load(sys.stdin)
    e = d.get("hook_event_name")
    if e not in EVENTS or e.startswith("Subagent") and d.get("agent_type") not in agents.ROLES:
        return
    with alone():
        s = Session.load(d["session_id"])
        was = s.on
        out = EVENTS[e](d, s)
        if was or s.on:
            s.save()
    if out:
        print(json.dumps(out, ensure_ascii=False))


def status():
    rounds = [load(p, {}) for p in sorted((HOME / "rounds").glob("*.json"))]
    print(f"home     {HOME}\nnotebook {len(Notebook().notes)} ideas\nrounds   {len(rounds)}, of which {sum(not r['complete'] for r in rounds)} incomplete")
    for r in rounds[-5:]:
        who = "/".join(b["who"] + (f"({b['tongue']})" if b.get("tongue") else "") for b in r["briefs"])
        print(f"  {r['id']} {r['form']:7} {who}  verdict {(r['assay'] or {}).get('verdict', '-')}" + (f"  TROUBLE: {'; '.join(r['trouble'])}" if r["trouble"] else ""))
    drawn, won, held = collections.Counter(), collections.Counter(), collections.Counter()
    for r in rounds:
        if r["pick"]:
            for b in r["briefs"]:
                if b["note"]:
                    k = b.get("tongue") or "plain"
                    drawn[k] += 1
                    if b["note"] == r["letters"].get(r["pick"]):
                        won[k] += 1
                        held[k] += (r["assay"] or {}).get("verdict") == "holds"
    paid = [x for r in rounds for x in r.get("spent", {}).values() if x["requests"]]
    if paid:
        n = sum(any(x["requests"] for x in r.get("spent", {}).values()) for r in rounds)
        print(f"tokens, counted from the agents' own records: {sum(x['new'] + x['written'] for x in paid) / n:,.0f} new per round, {sum(x['reread'] for x in paid) / n:,.0f} reread from cache")
        for role in sorted({x["role"] for x in paid}):
            xs = [x for x in paid if x["role"] == role]
            mean = lambda k: sum(x[k] for x in xs) / len(xs)
            print(f"  {role:8} x{len(xs):<4} read {mean('new'):7,.0f}  reread {mean('reread'):8,.0f}  wrote {mean('written'):6,.0f}  in {mean('requests'):.1f} requests, {mean('lookups'):.1f} lookups")
    if drawn:
        odd = [k for k in drawn if k != "plain"]
        print("do tongues help? (ideas brought, picked by a chooser who did not know, held when tested)")
        for name, ks in [("plain", ["plain"]), ("any tongue", odd)] + [(f"any {kind}", [k for k in odd if k in tongues() and tongues()[k].kind == kind]) for kind in ("language", "notation")] + [(k, [k]) for k in sorted(odd)]:
            n = sum(drawn[k] for k in ks)
            if n:
                print(f"  {name:17} {n:3}  picked {sum(won[k] for k in ks) / n:4.0%}  held {sum(held[k] for k in ks) / n:4.0%}")
    print("tongues in play: " + (", ".join(in_play()) or "none"))
    last = max((HOME / "sessions").glob("*.json"), key=lambda p: p.stat().st_mtime, default=None)
    p = None
    if last:
        s = Session.load(last.stem)
        p = push(s)
        chance = min(1, s.heat + conf("settings")["rounds"]["chance_per_turn"])
        print(f"last talk {s.id[:8]}: {s.turn} turns, nothing new for {s.stale}, chance of a round next {chance:.0%}, will {s.will}")
        for x in s.stats[-6:]:
            print("  " + " ".join(f"{k}={v}" for k, v in x.items() if k != "phrases"))
        print("  pushes: " + (", ".join(f"{k} x{v:g}" for k, v in {**p.moves, **p.will}.items()) or "none") + f"; die {p.die or 0}")
    print("chance to be called, now: " + ", ".join(f"{k} {v:.0%}" for k, v in Pool("moves", even(members()), Weights(), p and p.moves).shares()))
    if (HOME / "log.txt").exists():
        print("log:\n  " + "\n  ".join(read(HOME / "log.txt").splitlines()[-8:]))


def main(argv):
    for stream in (sys.stdin, sys.stdout):
        stream.reconfigure(encoding="utf-8")
    what, n = argv[0] if argv else "status", int(argv[1]) if len(argv) > 1 and argv[1].isdigit() else None
    if what == "hook":
        try:
            hook()
        except Exception as e:      # never cost the person their message, but never hide it either
            with contextlib.suppress(Exception):
                log(f"HOOK FAILED {type(e).__name__}: {e}")
            print(json.dumps({"systemMessage": f"THAL stumbled and sat this one out: {type(e).__name__}: {e}"}))
    elif what == "judge":
        judge(argv[1])
    elif what == "status":
        status()
    elif what == "notebook":
        print("\n\n".join(shown(x, tongue=True) for x in Notebook().notes[-(n or 12):]) or line("empty"))
    elif what == "rounds":
        for p in sorted((HOME / "rounds").glob("*.json"))[-(n or 3):]:
            print(read(p))
    else:
        sys.exit("thal.py status | notebook [n] | rounds [n]")
