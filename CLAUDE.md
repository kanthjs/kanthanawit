@AGENTS.md

# Workflow shortcuts (project skills in `.claude/skills/`)

| Command | Does |
|---|---|
| `/rtip <package>` | New R Tips post: next number, verify version/API, write, render, freeze, audit, commit |
| `/tidytuesday <date>` | New tidyTuesday EP post, same pipeline |
| `/freeze` | Render changed posts and commit `_freeze` (CI has no R) |
| `/audit-posts` | Check posts against AGENTS.md rules, optionally fix |
| `/preview` | Build and visually verify the site |

Helper scripts: `scripts/next-number.sh`, `scripts/check-freeze.py`, `scripts/audit-posts.py`, `scripts/sync-freeze.py` (after editing only the frontmatter of a frozen post: updates `_freeze` without running R), `scripts/make-og.py` (share image per post; run after adding a post or changing a title, commit `images/og/`), `scripts/shrink-figures.py` (resize plots in `_freeze`; run after every render, before committing), `scripts/check-site.py` (internal links and images in `_site`).

The deploy workflow stops if a post's `_freeze` is missing or out of date (`check-freeze.py`, `sync-freeze.py --check`) or if `check-site.py` finds a broken link or image.

Styles live in `styles/*.scss`, one file per topic; `_quarto.yml` lists them in order (`fixes.scss` last, then `dark.scss` for the dark theme).

Rules of thumb
- Never push without being asked; commit only the files for the task.
- A post with executable R chunks is not done until its `_freeze` cache is committed.
- Verify package versions/arguments before writing, not after.
