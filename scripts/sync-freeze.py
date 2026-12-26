#!/usr/bin/env python3
"""Copy edited frontmatter (title, description, categories, ...) into _freeze.

Quarto builds a frozen post from the copy stored in _freeze, so a title or tag
edited in index.qmd does not reach the site until that copy is updated. This
does it without running R again, and only when it is safe: a post whose text,
code or execution options changed is reported and must be rendered (/freeze).

    python scripts/sync-freeze.py
    python scripts/sync-freeze.py --check   # write nothing, fail if anything is out of date
"""

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FM = re.compile(r"---\n.*?\n---\n", re.S)
# Frontmatter that can change what the code prints
EXEC = re.compile(r"^(?:execute|knitr|params|engine|jupyter|format):.*(?:\n[ \t]+.*)*", re.M)


def md5(text: str) -> str:
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    check = "--check" in sys.argv
    synced, stale = [], []
    for path in sorted(ROOT.glob("_freeze/blog/*/index/execute-results/html.json")):
        name = path.parents[2].name
        qmd = ROOT / "blog" / name / "index.qmd"
        if not qmd.exists():
            continue
        source = qmd.read_text(encoding="utf-8")  # newlines become \n, as in Quarto's hash
        data = json.loads(path.read_text(encoding="utf-8"))
        frozen = data["result"]["markdown"]
        new, old = FM.match(source), FM.match(frozen)
        if not new or not old:
            stale.append(name)
            continue
        if new[0] == old[0] and data["hash"] == md5(source):
            continue
        # Same body as when R ran: the stored hash matches with either frontmatter
        body = source[new.end():]
        if data["hash"] not in (md5(old[0] + body), md5(source)) or EXEC.findall(new[0]) != EXEC.findall(old[0]):
            stale.append(name)
            continue
        synced.append(name)
        if check:
            continue
        data["result"]["markdown"] = new[0] + frozen[old.end():]
        data["hash"] = md5(source)
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")
    print(f"{len(synced)} {'need sync-freeze.py' if check else 'synced'}" + "".join(f"\n  {n}" for n in synced))
    if stale:
        print(f"{len(stale)} need a render, the text or code changed:" + "".join(f"\n  {n}" for n in stale))
    return 1 if stale or (check and synced) else 0


if __name__ == "__main__":
    sys.exit(main())
