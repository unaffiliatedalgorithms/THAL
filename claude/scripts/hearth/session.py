"""One conversation."""
import re
import time
from dataclasses import asdict, dataclass, field, fields

from .rounds import Round
from .store import HOME, clip, dump, line, load


@dataclass
class Session:
    id: str
    on: bool = False
    turn: int = 0
    words: str = ""             # what they said last
    kind: str = ""              # what this turn is: spark, fire or nothing
    move: str = ""              # the move of a spark
    by: str = ""                # who brought the last idea
    round: Round = None
    will: dict = None
    heat: float = 0.0           # rises until a round comes
    stale: int = 0              # replies in a row with nothing new
    debt: str = ""              # what the checker found missing
    wrong: bool = False         # the last tested idea was wrong
    judge_down: bool = False
    told: bool = False
    recent: list = field(default_factory=list)
    stats: list = field(default_factory=list)

    @staticmethod
    def path(sid):
        return HOME / "sessions" / (re.sub(r"[^\w-]", "", sid)[:80] + ".json")

    @classmethod
    def load(cls, sid):
        raw = {k: v for k, v in load(cls.path(sid), {}).items() if k in {f.name for f in fields(cls)}}
        try:
            raw["round"] = Round.of(raw.get("round"))
        except (TypeError, KeyError):       # a round left over from another version
            raw["round"] = None
        return cls(**{**raw, "id": sid})

    def save(self):
        dump(self.path(self.id), asdict(self))
        for p in (HOME / "sessions").glob("*.json"):
            if time.time() - p.stat().st_mtime > 30 * 86400:
                p.unlink()

    def rest(self):
        self.kind, self.move, self.round = "", "", None

    def talk(self):
        return "\n\n".join(f"They: {x['they']}\nTHAL: {x['we']}" for x in self.recent[-3:]) or line("beginning")

    def remember(self, reply):
        self.recent = (self.recent + [{"they": clip(self.words, 1500), "we": clip(reply, 2000)}])[-4:]
