"""Files, the lock, the log. Settings and wording: the plugin's, with yours from THAL_HOME on top."""
import contextlib
import functools
import json
import os
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HOME = Path(os.environ.get("THAL_HOME") or Path.home() / ".thal-notebook")


def read(path):
    return Path(path).read_text(encoding="utf-8")


def write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def load(path, default):
    try:
        return json.loads(read(path))
    except FileNotFoundError:
        return default


def dump(path, value):
    write(path, json.dumps(value, ensure_ascii=False, indent=1))


def log(line):
    HOME.mkdir(parents=True, exist_ok=True)
    with open(HOME / "log.txt", "a", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + line + "\n")


@contextlib.contextmanager
def alone():
    """Agents of one stage start and stop at the same moment; only one hook may touch the files."""
    HOME.mkdir(parents=True, exist_ok=True)
    lock = HOME / "lock"
    for _ in range(200):
        try:
            lock.mkdir()
            break
        except FileExistsError:
            with contextlib.suppress(OSError):
                if time.time() - lock.stat().st_mtime > 20:
                    lock.rmdir()
            time.sleep(0.05)
    else:
        raise RuntimeError("the notebook is locked")
    try:
        yield
    finally:
        with contextlib.suppress(OSError):
            lock.rmdir()


def merged(base, top):
    """Yours over the plugin's, key by key. null removes an entry."""
    out = dict(base)
    for k, v in top.items():
        if v is None:
            out.pop(k, None)
        else:
            out[k] = merged(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


@functools.lru_cache(None)
def conf(name):
    return merged(json.loads(read(ROOT / "config" / f"{name}.json")), load(HOME / "config" / f"{name}.json", {}))


def line(key, /, **values):
    """A short sentence from config/lines.json."""
    return conf("lines")[key].format(**values)


@functools.lru_cache(None)
def template(name):
    own = HOME / "texts" / f"{name}.md"
    return read(own if own.exists() else ROOT / "texts" / f"{name}.md").strip()


def text(which, /, **values):
    """A text from texts/. A paragraph whose slot is empty is left out, with its heading."""
    out = []
    for block in template(which).split("\n\n"):
        slots = re.findall(r"\{(\w+)\}", block)
        if any(values[s] in ("", None) for s in slots):
            continue
        out.append(re.sub(r"\{(\w+)\}", lambda m: str(values[m[1]]), block))
    return "\n\n".join(out)


def clip(t, n):
    return t if len(t) <= n else t[: n * 2 // 3] + " […] " + t[-n // 3 :]


def flat(t):
    return " ".join(str(t).split())
