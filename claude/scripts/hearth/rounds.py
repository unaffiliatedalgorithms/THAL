"""One round: its briefs, its letters, its next step, its end. One place decides what comes next,
whether the agents run in front of the conversation or behind it."""
import time
from dataclasses import asdict, dataclass, field

from .draw import RNG
from .notebook import shown
from .store import HOME, conf, dump, line, log, text


@dataclass
class Brief:
    who: str
    stage: int
    roll: dict
    tongue: str = None
    agent: str = None
    note: int = None
    failed: str = ""
    sent_back: bool = False

    @property
    def out(self):
        return bool(self.agent and not self.note and not self.failed)


@dataclass
class Round:
    form: str
    why: str
    will: str
    words: str
    talk: str
    briefs: list
    id: str = field(default_factory=lambda: time.strftime("%Y%m%d-%H%M%S-") + f"{time.time_ns() // 1000 % 10**6:06d}")
    began: float = field(default_factory=time.time)
    letters: dict = field(default_factory=dict)
    chooser: str = None
    pick: str = None
    reason: str = ""
    assayer: str = None
    assay: dict = None
    sent_back: list = field(default_factory=list)
    nudged: list = field(default_factory=list)
    spent: dict = field(default_factory=dict)       # per agent, counted from its own record
    trouble: list = field(default_factory=list)

    @classmethod
    def of(cls, raw):
        return raw and cls(**{**raw, "briefs": [Brief(**b) for b in raw["briefs"]]})

    # who is who
    @property
    def started(self):
        return any(b.agent for b in self.briefs)

    @property
    def busy(self):
        return self.started and time.time() - self.began < 60 * conf("settings")["rounds"]["busy_minutes"]

    def ideas(self, book, before_stage=99):
        """Unsigned and shuffled, so that nobody is chosen for being first or for a name."""
        for b in self.briefs:
            if b.note and b.note not in self.letters.values():
                self.letters[RNG.choice([c for c in "ABCDEFGHJKLMNP" if c not in self.letters])] = b.note
        early = {b.note for b in self.briefs if b.stage < before_stage}
        return [(c, book.get(n)) for c, n in sorted(self.letters.items()) if n in early and book.get(n)]

    def picked(self, book):
        return book.get(self.letters.get(self.pick))

    def winner(self):
        return next((b for b in self.briefs if b.note and b.note == self.letters.get(self.pick)), None)

    # where it stands
    def step(self, book):
        """(name, instruction)"""
        for stage in sorted({b.stage for b in self.briefs}):
            mine = [b for b in self.briefs if b.stage == stage]
            new, out = sum(not b.agent for b in mine), sum(b.out for b in mine)
            if new:
                return f"seek{stage}", line("seek", n=new, s=line("seek_many") if new > 1 else "")
            if out:
                return "wait", line("wait_seek", n=out)
        if not self.pick and not self.ideas(book):
            self.pick = "none"          # nothing to choose from: no chooser is paid for
        if not self.pick:
            return ("wait", line("wait_choose")) if self.chooser else ("choose", line("choose"))
        idea, a = self.picked(book), self.assay
        if not idea:
            return "reply", line("nothing_picked")
        if not a:
            return ("wait", line("wait_assay")) if self.assayer else ("assay", line("assay"))
        return "reply", text("reply", idea=shown(idea, self.pick, tongue=True), reason=self.reason or "-", verdict=a["verdict"], evidence=a["evidence"] or "-", fix=a["fix"] or "none")

    # how it ends
    def lost(self):
        """Agents that are not running any more and never answered."""
        for b in self.briefs:
            if b.out:
                b.failed = "never came back"
                self.trouble.append(f"{b.who} never came back")
        if self.chooser and not self.pick:
            self.pick = "none"
            self.trouble.append("the chooser never came back")
        if self.assayer and self.pick in self.letters and not self.assay:
            self.assay = {"verdict": "unchecked", "evidence": line("assayer_gone"), "fix": line("assayer_gone_fix")}
            self.trouble.append("the assayer never came back")

    def settle(self, reply, weights, trouble=""):
        if trouble:
            self.trouble.append(trouble)
        verdict = (self.assay or {}).get("verdict")
        win = self.winner()
        for b in self.briefs:       # only what was chosen, and survived, makes a member or a tongue more likely
            for pool, name in (("moves", b.who), ("tongues", b.tongue)):
                if name:
                    weights.fade(pool, name)
                    if b is win:
                        weights.reward(pool, name, verdict or "unchecked")
        dump(HOME / "rounds" / f"{self.id}.json", {**asdict(self), "reply": reply, "complete": not self.trouble})
        log(f"round {self.id} pick={self.pick} verdict={verdict} trouble={self.trouble or 'none'}")
