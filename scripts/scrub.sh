#!/usr/bin/env bash
# This repository is public, and so are the model files its releases publish. No home folder in any tracked file, or
# in the files named on the command line (scripts/models_release.py passes what it's about to publish), inside .3mf
# projects too.
# Printer, account and people's names can't be listed in a public check. Put them, one a line, in a file outside the
# repository (SCRUB_WORDS, default ~/.config/workshop/scrub-words); when it's there, every file is searched for them too.
set -euo pipefail
pattern='/(Users|home)/[A-Za-z]'
words="${SCRUB_WORDS:-$HOME/.config/workshop/scrub-words}"
fail=0

# Tracked text files.
if git grep -I -n -E "$pattern"; then
  echo "scrub: a home folder in the lines above" >&2
  fail=1
fi
if [ -s "$words" ] && git grep -I -n -i -F -f "$words"; then
  echo "scrub: a private name in the lines above" >&2
  fail=1
fi

# Tracked .3mf projects and the files named here, read whole (a .3mf is a zip: read inside it).
contents() {
  case "$1" in
    *.3mf) unzip -p "$1" ;;
    *) cat "$1" ;;
  esac
}
while IFS= read -r f; do
  [ -n "$f" ] || continue
  # grep reads all of it (no -q), so unzip never meets a closed pipe under pipefail.
  if contents "$f" | grep -a -E "$pattern" >/dev/null; then
    echo "scrub: a home folder inside $f" >&2
    fail=1
  fi
  if [ -s "$words" ] && contents "$f" | grep -a -i -F -f "$words" >/dev/null; then
    echo "scrub: a private name inside $f" >&2
    fail=1
  fi
done < <(
  git ls-files '*.3mf'
  printf '%s\n' "$@"
)

[ "$fail" -eq 0 ] || exit 1
if [ -s "$words" ]; then
  echo "scrub: clean (private words checked)"
else
  echo "scrub: clean (no private words file)"
fi
