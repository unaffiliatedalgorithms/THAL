"""Build the offline page from the canonical prompt and HTML template."""
from html import escape
from pathlib import Path
from sys import argv

root = Path(__file__).resolve().parents[1]
prompt = (root / "docs/THAL-770.txt").read_text(encoding="utf8")
template = (root / "site/page.html").read_text(encoding="utf8")
assert template.count("{{PROMPT}}") == 1
page = template.replace("{{PROMPT}}", escape(prompt, quote=False))
target = root / "docs/index.html"
if "--check" in argv:
    if target.read_text(encoding="utf8") != page:
        raise SystemExit("Run python3 site/build.py to refresh docs/index.html")
else:
    target.write_text(page, encoding="utf8")
