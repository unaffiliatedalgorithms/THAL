"""What an agent really did and said, read from its own record."""
import contextlib
import json
import re
from pathlib import Path

from .store import read

LOOKS = ("WebSearch", "WebFetch", "Read", "Grep", "Glob", "Bash")


def bare(url):
    return re.sub(r"^https?://(www\.)?", "", url).split("#")[0].rstrip("/.,;)")


class Record:
    def __init__(self, event):
        self.said = event.get("last_assistant_message") or ""
        self.looked, self.opened, self.seen, self.readable = 0, set(), "", False
        self.usage = {}         # one entry per request; a request can fill several lines
        try:
            lines = read(Path(event["agent_transcript_path"]).expanduser()).splitlines()
        except (OSError, KeyError, TypeError):
            return
        self.readable = True
        for line in lines:
            with contextlib.suppress(ValueError, AttributeError, TypeError, KeyError):
                m = json.loads(line)["message"]
                if m.get("usage"):
                    self.usage[m.get("id")] = m["usage"]
                for c in m["content"]:
                    self._take(c)

    def _take(self, c):
        if c.get("type") == "tool_result":
            self.seen += json.dumps(c.get("content"), ensure_ascii=False)
        elif c.get("type") == "tool_use" and c.get("name") == "SubagentHandback":
            self.said = c["input"]["message"]       # the report came through a tool; the last message is only a goodbye
        elif c.get("type") == "tool_use" and c.get("name") in LOOKS:
            self.looked += 1
            i = c.get("input") or {}
            self.opened |= {bare(i[k]) if k == "url" else i[k] for k in ("url", "file_path") if i.get(k)}

    def tokens(self):
        total = lambda k: sum(u.get(k) or 0 for u in self.usage.values())
        return {"new": total("input_tokens") + total("cache_creation_input_tokens"), "reread": total("cache_read_input_tokens"), "written": total("output_tokens"), "requests": len(self.usage)}

    @property
    def idle(self):
        """Certainly looked at nothing. An unreadable record proves nothing."""
        return self.readable and not self.looked

    def links(self, source):
        """Each link an idea names: opened, only seen in a search, or never seen at all."""
        if not self.readable:
            return {}
        state = lambda u: "opened" if bare(u) in self.opened else "only seen in a search" if bare(u) in self.seen else "NEVER SEEN"
        return {u: state(u) for u in re.findall(r"https?://[^\s)>\]\"]+", source)}

    def counted(self, source):
        if not self.readable:
            return "not counted"
        return "; ".join([f"{self.looked} lookups"] + [f"{v}: {u}" for u, v in self.links(source).items()])

    def fields(self, *keys):
        """The answer's form: KEY: text, over as many lines as it needs."""
        got, cur = {}, None
        for line in self.said.splitlines():
            m = re.match(r"[#*\s]*(%s)\**\s*:\**\s*(.*)" % "|".join(map(re.escape, keys)), line)
            if m:
                cur = m[1]
                got[cur] = m[2]
            elif cur:
                got[cur] += "\n" + line
        return {k: got.get(k, "").strip() for k in keys}
