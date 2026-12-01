#!/usr/bin/env bash
# Definition of Done: runs every workspace package's `verify` script, plus a
# structure check so packages stay movable into ryuiki-opendata's pkgs/.
# Simpler than ryuiki-opendata's verify.sh (no diff-based selection yet);
# replace it with theirs at merge time.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

fail=0
for dir in pkgs/*/; do
  name=$(basename "$dir")
  for f in package.json AGENTS.md CLAUDE.md; do
    [ -f "$dir$f" ] || { echo "FAIL structure: pkgs/$name/$f is missing"; fail=1; }
  done
  if [ -f "${dir}CLAUDE.md" ] && [ "$(cat "${dir}CLAUDE.md")" != "@AGENTS.md" ]; then
    echo "FAIL structure: pkgs/$name/CLAUDE.md must contain only @AGENTS.md"; fail=1
  fi
  grep -q "pkgs/$name/AGENTS.md" AGENTS.md || { echo "FAIL structure: pkgs/$name is not listed in AGENTS.md"; fail=1; }
  grep -q "\"$name\":" package.json || { echo "FAIL structure: no root alias for pkgs/$name in package.json"; fail=1; }
done
[ "$fail" -eq 0 ] && echo "PASS structure"
[ "$fail" -eq 0 ] || exit 1

pnpm -r --if-present run verify
echo "PASS verify"
