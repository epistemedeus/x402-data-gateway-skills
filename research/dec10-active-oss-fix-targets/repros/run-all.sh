#!/bin/sh
# Runs the repros and records stdout. Non-zero test exits are the findings.
set -u
cd "$(dirname "$0")"
if [ ! -d node_modules ]; then
  npm install --no-audit --no-fund
fi
mkdir -p ../results
OUT=../results/observed-failures.txt
{
  echo "observed_at $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "X402_ROOT ${X402_ROOT:-/tmp/upstream/x402}"
  echo "A2A_JS_ROOT ${A2A_JS_ROOT:-/tmp/upstream/a2a-js}"
  echo "A2A_PYTHON_SRC ${A2A_PYTHON_SRC:-/tmp/upstream/a2a-python/src}"
  echo
  echo "=== vitest ==="
  npx vitest run --reporter=verbose
  echo "vitest_exit $?"
  echo
  echo "=== pytest ==="
  python3 -m pytest -q test_a2a_python_required_fields.py
  echo "pytest_exit $?"
} > "$OUT" 2>&1
python3 - "$OUT" <<'PY'
import pathlib, sys
path = pathlib.Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
text = (
    text.replace("\u00d7", "x")
    .replace("\u2026", "...")
    .replace("\u2192", "->")
    .replace("\u23af", "-")
    .replace("\u2713", "ok")
    .replace("\u276f", ">")
)
path.write_text(text, encoding="ascii")
PY
echo "wrote $OUT"
exit 0
