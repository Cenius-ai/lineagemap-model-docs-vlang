#!/usr/bin/env bash
# Lineagemap Model Docs — install dependencies, create the schema, seed demo data.
#
# Safe to re-run. Installs ONLY project-level Python packages (no sudo, no
# system packages), never starts the web server, and exits 0 on success.
set -euo pipefail
cd "$(dirname "$0")"

PYTHON="${PYTHON:-python3}"

echo "==> installing Python dependencies"
"$PYTHON" -m pip install --upgrade pip setuptools wheel
"$PYTHON" -m pip install -r requirements.txt

echo "==> creating the SQLite schema and seeding demo data"
"$PYTHON" -m app.seed

echo "==> verifying the app imports"
"$PYTHON" -c "import app.main; print('import ok')"

cat <<'DONE'

Setup complete.
Start the app with:
  uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"

Then sign in at http://localhost:8000/login with Demo: cenius@cenius.ai / cenius
DONE
