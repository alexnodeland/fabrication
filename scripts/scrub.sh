#!/usr/bin/env bash
# No home folder in any tracked file, inside the .3mf projects too: this repository is public.
# Printer, account and people's names can't be listed in a public check; read for those before committing.
set -euo pipefail
pattern='/(Users|home)/[A-Za-z]'
if git grep -I -n -E "$pattern"; then
  echo "scrub: a home folder in the lines above" >&2
  exit 1
fi
while IFS= read -r f; do
  # grep reads all of it (no -q), so unzip never meets a closed pipe under pipefail.
  if unzip -p "$f" | grep -a -E "$pattern" >/dev/null; then
    echo "scrub: a home folder inside $f" >&2
    exit 1
  fi
done < <(git ls-files '*.3mf')
echo "scrub: clean"
