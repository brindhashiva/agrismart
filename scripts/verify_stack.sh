#!/usr/bin/env bash
# AgriSmart stack verification helper.
#
# Runs the checks that were executed during Phase 2 acceptance:
#   1. backend unit tests (no infrastructure needed)
#   2. frontend type-check and production build
#   3. MQTT publish/subscribe smoke check (temporary local broker)
#   4. live HTTP checks against a running backend (optional, --api URL)
#
# Database/migration integration tests run separately once PostgreSQL is reachable
# (docker compose up -d), with:
#   cd backend && AGRISMART_DB_TESTS=1 .venv/bin/pytest tests/integration
#
# Usage:
#   scripts/verify_stack.sh [--api http://127.0.0.1:8100]

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
API_URL=""

while [ "$#" -gt 0 ]; do
  case "$1" in
    --api) API_URL="$2"; shift 2 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done

echo "== backend unit tests =="
(cd "$ROOT/backend" && .venv/bin/pytest -q)

echo "== frontend type-check and build =="
(cd "$ROOT/frontend" && npm run build)

echo "== MQTT broker smoke check =="
"$ROOT/backend/.venv/bin/python" "$ROOT/scripts/dev_mqtt_smoke.py" 18830

if [ -n "$API_URL" ]; then
  echo "== live API checks ($API_URL) =="
  curl -fsS "$API_URL/api/v1/health/live"
  echo
  curl -fsS "$API_URL/api/v1" || { echo "api index check failed" >&2; exit 1; }
  echo
fi

echo "STACK_VERIFICATION_OK"
