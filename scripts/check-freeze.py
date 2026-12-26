#!/usr/bin/env python3
"""List blog posts that contain executable R chunks but have no _freeze cache.
CI has no R, so such posts fail or lose output when built on GitHub Actions.
Usage: check-freeze.py [--hook]   (exits 1 when a cache is missing; --hook prints
Claude Code hook JSON instead, silent when OK, and always exits 0)"""
import json, pathlib, re, sys

root = pathlib.Path(__file__).resolve().parent.parent
chunk = re.compile(r"^```\{(r|python)[ ,}]", re.M)
missing = []
for q in sorted((root / "blog").glob("*/index.qmd")):
    text = q.read_text(encoding="utf-8")
    fm = text.split("---")[1] if text.startswith("---") else ""
    if re.search(r"^draft:\s*true", fm, re.M):
        continue
    live = [m for m in chunk.finditer(text)
            if not re.match(r"#\|\s*eval:\s*false", text[m.end():].split("\n", 2)[1] if "\n" in text[m.end():] else "")]
    if not live:
        continue
    frozen = root / "_freeze" / "blog" / q.parent.name / "index" / "execute-results" / "html.json"
    if not frozen.exists():
        missing.append(q.parent.name)

if "--hook" in sys.argv:
    if missing:
        print(json.dumps({"systemMessage": "Posts with R chunks but no _freeze cache (CI has no R): " + ", ".join(missing) + ". Run /freeze."}))
else:
    print("\n".join(missing) if missing else "OK: all executable posts are frozen")
sys.exit(1 if missing and "--hook" not in sys.argv else 0)
