#!/usr/bin/env bash
# Usage: scripts/next-number.sh rtip|tidytuesday
# Prints the next running number for a post series (from titles in blog/*/index.qmd).
cd "$(dirname "$0")/.." || exit 1
case "$1" in
  rtip)        pat='^title: *"R Tips ([0-9]+)' ;;
  tidytuesday) pat='^title: *"tidyTuesday EP\.([0-9]+)' ;;
  *) echo "usage: $0 rtip|tidytuesday" >&2; exit 2 ;;
esac
max=$(grep -hoE "$pat" blog/*/index.qmd 2>/dev/null | grep -oE '[0-9]+$' | sort -n | tail -1)
next=$(( 10#${max:-0} + 1 ))
if [ "$1" = rtip ]; then printf '%02d\n' "$next"; else echo "$next"; fi
