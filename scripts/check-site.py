#!/usr/bin/env python3
"""Check the built site before it is published: internal links and #anchors that
lead nowhere, missing files, and images cut short. Links to other websites are
not checked, so a slow or closed site elsewhere never blocks a deploy.

    python scripts/check-site.py [_site]
"""

import re
import sys
from concurrent.futures import ProcessPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://" + (ROOT / "CNAME").read_text(encoding="utf-8").strip()
# The last bytes of a complete file
ENDING = {".png": b"IEND\xaeB`\x82", ".jpg": b"\xff\xd9", ".jpeg": b"\xff\xd9"}


class Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: set[str] = set()
        self.links: set[str] = set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        if tag in ("a", "link", "script", "img", "source", "iframe"):
            self.links.update(u for u in (a.get("href"), a.get("src")) if u)
        if tag == "meta" and (a.get("property") or a.get("name")) in ("og:image", "twitter:image"):
            self.links.add(a.get("content") or "")


def parse(path: Path) -> tuple[Path, set[str], set[str]]:
    page = Page()
    page.feed(path.read_text(encoding="utf-8"))
    return path, page.ids, page.links


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    out = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "_site").resolve()
    everything = [f for f in out.rglob("*") if not any(p.startswith(".") for p in f.relative_to(out).parts)]
    files = [f for f in everything if f.suffix == ".html" and "site_libs" not in f.parts]
    if not files:
        print(f"No pages in {out}; run quarto render first")
        return 1
    with ProcessPoolExecutor() as pool:
        pages = {path: (ids, links) for path, ids, links in pool.map(parse, files, chunksize=8)}

    problems: dict[str, set[str]] = {}
    for path, (_, links) in pages.items():
        name = path.relative_to(out).as_posix()
        for link in links:
            url = urlparse(urljoin(f"{SITE}/{name}", link))
            if f"{url.scheme}://{url.netloc}" != SITE:
                continue
            target = out / unquote(url.path).lstrip("/")
            if target.is_dir():
                target /= "index.html"
            anchor = unquote(url.fragment)
            if not target.is_file():
                problems.setdefault(f"missing file   {link}", set()).add(name)
            elif anchor and target in pages and anchor not in pages[target][0] and "=" not in anchor:
                problems.setdefault(f"missing anchor {link}", set()).add(name)

    for image in everything:
        ending = ENDING.get(image.suffix.lower())
        if ending and ending not in image.read_bytes()[-64:]:
            problems.setdefault(f"broken image   {image.relative_to(out).as_posix()}", set())

    for problem, where in sorted(problems.items()):
        more = f" (+{len(where) - 2} more)" if len(where) > 2 else ""
        print(problem + (f"  <- {', '.join(sorted(where)[:2])}{more}" if where else ""))
    print(f"{len(pages)} pages checked, {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
