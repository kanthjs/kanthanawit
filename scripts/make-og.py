"""Draw the share image (1200x630) of every published blog post.

Writes images/og/<post-dir>.jpg with the post title on it. A card is redrawn
only when it is missing or its title changed, so this is safe to run any time:

    python scripts/make-og.py          # new and changed posts
    python scripts/make-og.py --all    # redraw everything (after a design change)

scripts/set-og-image.ts (post-render) points each post's og:image at its card.
Needs Pillow and Chrome or Edge, which shapes Thai correctly. Not run in CI.
"""

import html
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "images" / "og"
W, H, BATCH = 1200, 630, 20  # one screenshot holds BATCH cards, below Chrome's height limit

BROWSERS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "google-chrome",
    "chromium",
]

# Words the browser's Thai line breaker splits in the middle
KEEP = ["แพ็กเกจ", "ทวินาม", "เรนเดอร์", "องค์ประกอบ", "เครื่องดื่ม", "การณ์จร", "แปรปรวน"]

CSS = """
@font-face { font-family: Plex; font-weight: 400; src: url(FONTS/IBMPlexSansThaiLooped-Regular.ttf); }
@font-face { font-family: Plex; font-weight: 600; src: url(FONTS/IBMPlexSansThaiLooped-SemiBold.ttf); }
@font-face { font-family: Plex; font-weight: 700; src: url(FONTS/IBMPlexSansThaiLooped-Bold.ttf); }
* { box-sizing: border-box; margin: 0; }
body { width: 1200px; font-family: Plex; }
.og { width: 1200px; height: 630px; padding: 44px 50px 50px 44px; background: #F5EFE6; overflow: hidden; }
.card { height: 100%; padding: 50px 60px 44px; background: #fff; border: 4px solid #18181B;
        border-radius: 32px; box-shadow: 8px 8px 0 #18181B; display: flex; flex-direction: column; }
.kicker { align-self: flex-start; padding: 6px 26px; font-size: 30px; font-weight: 600; color: #1B4332;
          background: #C6E7D2; border: 3px solid #18181B; border-radius: 99px; }
.title { flex: 1; min-height: 0; display: flex; align-items: center; }
.title span { font-size: 76px; font-weight: 700; line-height: 1.38; color: #1B4332; text-wrap: balance; }
.title span span { white-space: nowrap; font-size: inherit; }
.by { display: flex; align-items: center; gap: 22px; font-size: 30px; color: #4A6353; }
.by img { width: 84px; height: 84px; border: 3px solid #18181B; border-radius: 20px; }
.by b { color: #18181B; font-weight: 600; }
.by i { margin-left: auto; font-style: normal; }
"""

# Shrink a long title until it fits its box
JS = """
document.fonts.ready.then(() => {
  for (const box of document.querySelectorAll('.title')) {
    const t = box.firstElementChild;
    let size = 76;
    while (size > 40 && (t.offsetHeight > box.clientHeight - 24 || t.scrollWidth > box.clientWidth))
      t.style.fontSize = (size -= 2) + 'px';
  }
});
"""


def front_matter(qmd: Path) -> dict:
    text = qmd.read_text(encoding="utf-8")
    block = re.match(r"---\r?\n(.*?)\r?\n---", text, re.S)
    head = block.group(1) if block else ""
    fields = dict(re.findall(r"^(title|draft):[ \t]*(.+?)(?:[ \t]+#.*)?[ \t]*$", head, re.M))
    title = fields.get("title", "")
    if title[:1] in "\"'" and title[:1] == title[-1:]:
        title = title[1:-1]
    return {"title": title.replace('\\"', '"').replace("`", ""), "draft": fields.get("draft") == "true"}


def split_title(title: str) -> tuple[str, str]:
    """'R Tips 01: xxx' -> ('R Tips 01', 'xxx')"""
    m = re.match(r"((?:R Tips|tidyTuesday EP\.?)\s*\d+)\s*:\s*(.+)", title)
    return (m.group(1), m.group(2)) if m else ("บทความ", title)


def card_title(path: Path) -> str | None:
    """The title a card was drawn with, kept in its JPEG comment."""
    if not path.exists():
        return None
    with Image.open(path) as im:
        return im.info.get("comment", b"").decode("utf-8", "replace")


def draw(browser: str, posts: list[tuple[str, str]]) -> None:
    avatar = (ROOT / "images" / "avatar-3d-chibi.jpg").as_uri()
    cards = ""
    for _, title in posts:
        kicker, rest = split_title(title)
        rest = re.sub("|".join(KEEP), r"<span>\g<0></span>", html.escape(rest))
        cards += (
            f'<div class="og"><div class="card"><div class="kicker">{html.escape(kicker)}</div>'
            f'<div class="title"><span lang="th">{rest}</span></div>'
            f'<div class="by"><img src="{avatar}"><b>Kanthanawit</b><i>kanthanawit.in.th</i></div></div></div>'
        )
    css = CSS.replace("FONTS", (ROOT / "fonts").as_uri())
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        page, shot = Path(tmp, "cards.html"), Path(tmp, "cards.png")
        page.write_text(
            f'<!doctype html><meta charset="utf-8"><style>{css}</style>{cards}<script>{JS}</script>',
            encoding="utf-8",
        )
        subprocess.run(
            [browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
             "--allow-file-access-from-files", "--virtual-time-budget=8000", f"--user-data-dir={tmp}/profile",
             f"--window-size={W},{H * len(posts)}", f"--screenshot={shot}", page.as_uri()],
            check=True, capture_output=True, timeout=120,
        )
        with Image.open(shot) as sheet:
            if sheet.size != (W, H * len(posts)):
                sys.exit(f"unexpected screenshot size {sheet.size}")
            for i, (name, title) in enumerate(posts):
                sheet.crop((0, H * i, W, H * (i + 1))).convert("RGB").save(
                    OUT / f"{name}.jpg", quality=85, optimize=True, comment=title.encode("utf-8"))


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    browser = next((b for b in map(shutil.which, BROWSERS) if b), None)
    if not browser:
        sys.exit("Chrome or Edge not found")
    OUT.mkdir(parents=True, exist_ok=True)
    todo = []
    for qmd in sorted(ROOT.glob("blog/*/index.qmd")):
        meta = front_matter(qmd)
        name = qmd.parent.name
        if not meta["title"]:
            print(f"no title: {name}")
        elif not meta["draft"] and ("--all" in sys.argv or card_title(OUT / f"{name}.jpg") != meta["title"]):
            todo.append((name, meta["title"]))
    for i in range(0, len(todo), BATCH):
        draw(browser, todo[i:i + BATCH])
    for name, title in todo:
        print(f"{name}: {title}")
    print(f"{len(todo)} card(s) drawn")


if __name__ == "__main__":
    main()
