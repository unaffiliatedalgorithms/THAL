"""After the reply: count it, settle the round, and let a small separate model read what code cannot."""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from .counters import content, measure
from .draw import Weights
from .members import members
from .notebook import Notebook
from .session import Session
from .store import HOME, ROOT, alone, clip, conf, dump, flat, line, load, log, text


def after(event, s):
    """Returns a sentence if the turn may not end yet."""
    if not s.on or not s.kind:
        return None
    reply, book, r = event.get("last_assistant_message") or "", Notebook(), s.round
    if r and r.started:
        if any(t.get("type") != "shell" and t.get("status") == "running" for t in event.get("background_tasks") or []):
            return None
        r.lost()
        name, step = r.step(book)
        if name != "reply" and name not in r.nudged:
            r.nudged.append(name)
            return line("unfinished", step=step)
    weights = Weights()
    if r:
        trouble = "never started" if not r.started else f"left unfinished before: {name}" if name != "reply" else ""
        r.settle(reply, weights, trouble)
        weights.save()
        s.by = r.winner().who if r.winner() else ""
        if not r.started:
            s.heat = conf("settings")["rounds"]["heat_when_skipped"]
    if reply:
        s.stats = (s.stats + [measure(reply, len(s.words.split()), s.recent)])[-12:]
        if conf("settings")["judge"]["on"] and len(reply.split()) >= conf("settings")["judge"]["min_reply_words"]:
            ask_judge(s, r, book, reply)
        s.remember(reply)
    s.rest()
    return None


def ask_judge(s, r, book, reply):
    won = r and r.picked(book)
    want = members()[s.move].leaves if s.move else line("want_idea", idea=won["idea"]) if won and r.assay and r.assay["verdict"] != "wrong" else ""
    ideas = book.of(s.id)
    job = HOME / "judge" / f"{time.time_ns()}.json"
    dump(job, {"sid": s.id, "turn": s.turn, "name": s.move or "the chosen idea", "want": want, "they": s.words, "reply": clip(reply, 9000), "fire": bool(r),
               "ideas": ideas[-40:], "before": ideas[-12:] + [x["we"] for x in s.recent]})
    quiet = {k: subprocess.DEVNULL for k in ("stdin", "stdout", "stderr")}
    subprocess.Popen([sys.executable, str(ROOT / "scripts" / "thal.py"), "judge", str(job)], start_new_session=True,
                     env={**os.environ, "THAL_INSIDE": "1", "THAL_HOME": str(HOME)}, **quiet)


def verdict_of(j):
    """(what the small model says, or None; why not)"""
    rule, out = conf("settings")["judge"], ""
    ask = text("judge_ask", want=j["want"] or line("want_nothing"), before="\n- ".join(clip(b, 700) for b in j["before"]) or "-", they=j["they"], reply=j["reply"])
    cmd = json.loads(os.environ["THAL_JUDGE"]) if os.environ.get("THAL_JUDGE") else [
        shutil.which("claude") or "claude", "-p", "--model", rule["model"], "--tools", "", "--safe-mode", "--no-session-persistence", "--system-prompt", text("judge")]
    try:
        p = subprocess.run(cmd, input=ask, capture_output=True, text=True, encoding="utf-8", timeout=rule["timeout"], cwd=str(HOME))
        out = flat(p.stdout + " " + p.stderr)[:200]
        v = json.loads(re.search(r"\{.*\}", p.stdout, re.S)[0])
        if not isinstance(v, dict) or "done" not in v:
            raise ValueError("no verdict in the answer")
        return v, ""
    except Exception as e:
        return None, f"{type(e).__name__}: {out or e}"


def really_there(v, j):
    """It has to quote the place, and code looks whether the quote exists."""
    norm = lambda t: re.sub(r"\W+", " ", t.lower()).strip()
    quote = norm(str(v.get("quote") or ""))
    if v["done"] and j["want"] and (not quote or quote not in norm(j["reply"])):
        return False, line("no_quote")
    return bool(v["done"]), flat(v.get("missing") or "not there")[:300]


def really_new(claim, ideas):
    """It says new; if the words were all there before, it is not."""
    c = content(claim)
    old = len(c) > 3 and any(len(c & content(i)) >= conf("settings")["judge"]["same_claim_overlap"] * len(c) for i in ideas)
    return "" if old else claim


def judge(path):
    j = load(path, None)
    Path(path).unlink(missing_ok=True)
    v, why = verdict_of(j)
    with alone():
        s = Session.load(j["sid"])
        s.judge_down = v is None
        if v is None:
            log(f"{s.id[:8]} judge failed: {why}")
        elif not v.get("chore"):
            there, missing = really_there(v, j)
            if j["want"] and not there and s.turn == j["turn"]:
                s.debt = line("debt", name=j["name"], want=clip(j["want"], 400), missing=missing)
            new = really_new(flat(v.get("new_claim") or ""), j["ideas"])
            s.stale = 0 if new else s.stale + 1
            if new and not j["fire"]:
                Notebook().add(idea=new[:600], wrong_if=flat(v.get("wrong_if") or "(not said)")[:300], source="THAL, in talk", by=j["name"], round=None, session=s.id)
            log(f"{s.id[:8]} judged {j['name']}: {'there' if there else 'missing'}, {'new' if new else 'nothing new'}")
        s.save()
