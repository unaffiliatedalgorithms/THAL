"""Seeker, chooser, assayer: what each is told, and what each may hand back. Each is sent back at most once."""
import re

from .members import members, tongues
from .notebook import shown
from .record import Record
from .store import clip, conf, flat, line, text

LIMIT = 9500        # the host cuts a hook's text at 10,000 characters


def fitted(which, r, /, **parts):
    """Ideas are never cut. If a brief is too long, the old talk gives way first, then the message."""
    build = lambda talk, words: text(which, moment=text("moment", talk=talk, words=words), **parts)
    room = LIMIT - len(build("-", "-"))
    words = clip(r.words, max(400, room * 2 // 3))
    return build(clip(r.talk, max(200, room - len(words) - 40)), words)


class Agent:
    kind = ""

    def __init__(self, session, book, agent_id):
        self.s, self.r, self.book, self.id = session, session.round, book, agent_id

    def brief(self):
        """The text it starts with."""
        raise NotImplementedError

    def take(self, rec):
        """Its answer. Returns a sentence if it has to answer once more."""
        raise NotImplementedError


class Seeker(Agent):
    kind = "seeker"

    def brief(self):
        r = self.r
        b = next((b for b in r.briefs if not b.agent), None)
        if not b:
            return line("no_brief")
        b.agent, m = self.id, members()[b.who]
        late = [x.who for x in r.briefs if x.stage < b.stage and not x.note]
        if late:
            r.trouble.append(f"{b.who} started without {', '.join(late)}")
        seen = r.ideas(self.book, before_stage=b.stage)
        old = self.book.older(r.words, skip=set(r.letters.values())) if m.needs == "old" else []
        return fitted("seeker", r, move=m.text(), will=conf("will")[r.will], roll=text("roll", **b.roll),
                      tongue=tongues()[b.tongue].text() if b.tongue else "", world=text("world", lookups=conf("settings")["ideas"]["lookups"]) if m.needs == "world" else "",
                      old="\n\n".join(map(shown, old)), seen="\n\n".join(shown(n, c) for c, n in seen))

    def faults(self, b, f, rec):
        most, words = conf("settings")["ideas"], len(f["IDEA"].split())
        need = ["IDEA", "WRONG IF", "FROM"] + (["ORIGINAL"] if b.tongue else [])
        gone = [k for k in need if not f[k]]
        if gone:
            yield line("seeker_missing", what=", ".join(gone))
        if words > most["max_words"] + most["grace"]:
            yield line("seeker_long", n=words, max=most["max_words"])
        if rec.idle and members()[b.who].needs == "world":
            yield line("seeker_blind")
        if "NEVER SEEN" in rec.links(f["FROM"]).values():
            yield line("seeker_link")
        if b.tongue and f["ORIGINAL"] and not tongues()[b.tongue].spoken(f["ORIGINAL"]):
            yield line("seeker_tongue", tongue=b.tongue)

    def take(self, rec):
        r = self.r
        b = next((b for b in r.briefs if b.agent == self.id), None)
        if not b or b.note:
            return None
        f = rec.fields("IDEA", "WRONG IF", "FROM", "ORIGINAL", "LOST")
        what = list(self.faults(b, f, rec))
        if what and not b.sent_back and "NO BRIEF" not in rec.said:
            b.sent_back = True
            return line("seeker_back", what="; ".join(what))
        if not f["IDEA"]:
            b.failed = flat(rec.said)[:200] or "no answer"
            r.trouble.append(f"{b.who} brought nothing: {b.failed}")
            return None
        extra = {}
        if b.tongue and tongues()[b.tongue].spoken(f["ORIGINAL"]):
            extra = {"tongue": b.tongue, "original": f["ORIGINAL"], "lost": f["LOST"] or "nothing"}
        elif b.tongue:
            r.trouble.append(f"{b.who} did not use {b.tongue}")
            b.tongue = None         # counts as plain, or the comparison would lie
        b.note = self.book.add(idea=f["IDEA"], wrong_if=f["WRONG IF"] or "(not said)", source=f["FROM"] or "(not said)", by=b.who,
                               round=r.id, session=self.s.id, counted=rec.counted(f["FROM"]), **extra)
        return None


class Chooser(Agent):
    kind = "chooser"

    def brief(self):
        self.r.chooser = self.id
        return fitted("chooser", self.r, ideas="\n\n".join(shown(n, c) for c, n in self.r.ideas(self.book)) or line("no_ideas"))

    def take(self, rec):
        r = self.r
        if r.chooser != self.id:
            return None
        f = rec.fields("PICK", "WHY", "OPENS WITH")
        m = re.match(r"\W*(none|[A-Z])\b", f["PICK"], re.I)
        pick = "none" if m and m[1].lower() == "none" else m[1].upper() if m else ""
        if pick != "none" and pick not in r.letters:
            if self.kind not in r.sent_back:
                r.sent_back.append(self.kind)
                return line("chooser_back", letters=", ".join(sorted(r.letters)))
            r.trouble.append("the chooser named no idea")
            pick = "none"
        r.pick, r.reason = pick, f["WHY"]
        return None


class Assayer(Agent):
    kind = "assayer"

    def brief(self):
        self.r.assayer = self.id
        n = self.r.picked(self.book)
        return fitted("assayer", self.r, idea=shown(n, self.r.pick, tongue=True)) if n else line("no_pick")

    def take(self, rec):
        r, n = self.r, self.r.picked(self.book)
        if r.assayer != self.id or not n:
            return None
        f = rec.fields("VERDICT", "EVIDENCE", "FIX")
        m = re.search(r"\b(holds|unsupported|wrong)\b", f["VERDICT"].lower())
        verdict = m[1] if m else "unchecked"
        if verdict in ("holds", "wrong") and rec.idle:
            if self.kind not in r.sent_back:
                r.sent_back.append(self.kind)
                return line("assayer_back", verdict=verdict)
            verdict = "unsupported"
            r.trouble.append("the assayer judged without looking")
        if verdict == "unchecked":
            r.trouble.append("the assayer gave no verdict")
        r.assay = {"verdict": verdict, "evidence": f["EVIDENCE"], "fix": f["FIX"], "lookups": rec.looked if rec.readable else None}
        self.s.wrong = verdict == "wrong"
        n.update(status="open" if verdict == "unchecked" else verdict, evidence=f["EVIDENCE"][:900])
        self.book.save()
        return None


ROLES = {f"thal:{c.kind}": c for c in (Seeker, Chooser, Assayer)}


def start(event, session, book):
    return ROLES[event["agent_type"]](session, book, event["agent_id"]).brief() if session.round else line("no_round")


def stop(event, session, book):
    if not session.round:
        return None
    rec = Record(event)
    session.round.spent[event["agent_id"]] = {"role": event["agent_type"].removeprefix("thal:"), "lookups": rec.looked, **rec.tokens()}
    return ROLES[event["agent_type"]](session, book, event["agent_id"]).take(rec)
