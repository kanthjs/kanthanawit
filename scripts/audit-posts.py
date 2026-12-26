#!/usr/bin/env python3
"""Audit blog posts against AGENTS.md rules. Read-only; prints a Markdown table.
Usage: audit-posts.py [dir ...]   (default: every blog/*/index.qmd)"""
import pathlib, re, sys

root = pathlib.Path(__file__).resolve().parent.parent
CLICHE = re.compile(r"^(ในยุค|ในยุคที่|แม้ว่า AI|เวลาเราสั่งให้ AI|หากคุณถาม AI)")
TITLE_RTIP = re.compile(r"^R Tips \d{2}: \S")
TITLE_TT = re.compile(r"^tidyTuesday EP\.\d+: \S")

def frontmatter(text):
    m = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    if not m:
        return {}, text
    fm = {}
    for line in m.group(1).splitlines():
        k, _, v = line.partition(":")
        if _:
            fm[k.strip()] = v.strip().strip('"')
    return fm, m.group(2)

# Allowed categories; described in AGENTS.md section 4
TAGS = set("""
r-tip tidytuesday statistics hypothesis-testing experimental-design regression
mixed-models count-data time-series agriculture data-wrangling data-quality
visualization map reporting ai shiny performance reproducibility r-programming
""".split())

def sentences(s):
    return [x for x in re.split(r"(?<=[.!?])\s+|\s{2,}", s) if x.strip()]

targets = [root / a / "index.qmd" for a in sys.argv[1:]] or sorted((root / "blog").glob("*/index.qmd"))
rows = []
for q in targets:
    if not q.exists():
        continue
    fm, body = frontmatter(q.read_text(encoding="utf-8"))
    issues = []
    title, desc, cats = fm.get("title", ""), fm.get("description", ""), fm.get("categories", "")
    if not title: issues.append("no title")
    if "r-tip" in cats and not TITLE_RTIP.match(title): issues.append("title≠'R Tips NN: …'")
    if "tidytuesday" in cats and not TITLE_TT.match(title): issues.append("title≠'tidyTuesday EP.n: …'")
    if not desc: issues.append("no description")
    elif len(sentences(desc)) > 3: issues.append(f"description {len(sentences(desc))} sentences (>3)")
    tags = [t.strip() for t in cats.split("]")[0].strip("[ ").split(",") if t.strip()]
    if not tags: issues.append("no categories")
    if unknown := [t for t in tags if t not in TAGS]: issues.append("unknown tag: " + ", ".join(unknown))
    if "date" not in fm: issues.append("no date")
    first = next((l for l in body.splitlines() if l.strip() and not l.startswith(("#", "```", ":::"))), "")
    if CLICHE.match(first.lstrip("*")): issues.append("cliché opening")
    plots = len(re.findall(r"ggplot\(", body))
    if plots and "fig-alt" not in body: issues.append("plots without fig-alt")
    if re.search(r"font(family|_family)?\s*=\s*['\"](?!IBM Plex Sans Thai Looped|Fira Code)", body):
        issues.append("non-standard font in code")
    has_r = re.search(r"^```\{r", body, re.M)
    frozen = root / "_freeze" / "blog" / q.parent.name / "index" / "execute-results" / "html.json"
    if has_r and not frozen.exists() and fm.get("draft") != "true": issues.append("no _freeze")
    if issues:
        rows.append((q.parent.name, "; ".join(issues)))

print(f"Audited {len(targets)} post(s); {len(rows)} with issues\n")
if rows:
    print("| Post | Issues |\n|---|---|")
    for n, i in rows: print(f"| {n} | {i} |")
