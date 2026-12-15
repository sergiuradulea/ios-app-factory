#!/bin/bash
# Every test a product must pass before a merge: check.sh FOLDER
# Agents never edit this file. The commands are spelled out here so a product can't weaken them.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
export LANG=en_US.UTF-8 CI=1
cd "$1"
found=0
report=$(mktemp -d)
trap 'rm -rf "$report"' EXIT
if [ -d server ]; then
  found=1
  ( cd server
    uv sync --locked --quiet
    uv run ruff check .
    uv run ruff format --check .
    # addopts= drops options set in the product, which could leave tests out
    uv run pytest -q -o addopts= --junitxml="$report/server.xml"
    python3 -I -c '
import sys, xml.etree.ElementTree as e
n = sum(int(s.get("skipped", 0)) for s in e.parse(sys.argv[1]).iter("testsuite"))
sys.exit(f"{n} tests were skipped" if n else 0)' "$report/server.xml" 2>&1 )
fi
if [ -d app ]; then
  found=1
  ( cd app
    npm ci --silent --no-audit --no-fund
    npx --no-install eslint . --max-warnings 0
    npx --no-install tsc --noEmit
    npx --no-install jest --ci --json --outputFile="$report/app.json"
    node -e '
const r = require(process.argv[1]), n = r.numPendingTests + r.numTodoTests
if (n) { console.log(`${n} tests were skipped`); process.exit(1) }' "$report/app.json"
    npx --no-install expo export --platform ios --output-dir "$report/bundle" )
  # Takes about two minutes when something native changed, seconds otherwise.
  "$here/sim.sh" build "$PWD"
fi
[ "$found" = 1 ] || { echo "nothing to test: no app/ or server/ folder"; exit 1; }
