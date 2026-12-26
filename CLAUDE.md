@AGENTS.md

# Workflow shortcuts (project skills in `.claude/skills/`)

| Command | Does |
|---|---|
| `/rtip <package>` | New R Tips post: next number, verify version/API, write, render, freeze, audit, commit |
| `/tidytuesday <date>` | New tidyTuesday EP post, same pipeline |
| `/freeze` | Render changed posts and commit `_freeze` (CI has no R) |
| `/audit-posts` | Check posts against AGENTS.md rules, optionally fix |
| `/preview` | Build and visually verify the site |

Helper scripts: `scripts/next-number.sh`, `scripts/check-freeze.py`, `scripts/audit-posts.py`, `scripts/sync-freeze.py` (after editing only the frontmatter of a frozen post: updates `_freeze` without running R), `scripts/make-og.py` (share image per post; run after adding a post or changing a title, commit `images/og/`).

Rules of thumb
- Never push without being asked; commit only the files for the task.
- A post with executable R chunks is not done until its `_freeze` cache is committed.
- Verify package versions/arguments before writing, not after.
