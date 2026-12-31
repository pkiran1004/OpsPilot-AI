#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ ! -f .env ]]; then
  (umask 077; python3 -c 'import secrets; from pathlib import Path; print(Path(".env.example").read_text().replace("OPSPILOT_JWT_SECRET=", "OPSPILOT_JWT_SECRET="+secrets.token_urlsafe(48)), end="")' > .env)
fi
grep -Eq '^OPSPILOT_JWT_SECRET=.{32,}$' .env || { echo "Configure a secure JWT secret in .env"; exit 1; }
if [[ "${1:-}" == "--native" ]]; then
  python3 -m venv .venv
  .venv/bin/python -m pip install -r requirements-dev.txt
  (cd frontend/react-app; npm ci; npm run build)
  echo 'Create admin: .venv/bin/python -m backend.create_admin'
  echo 'Start: .venv/bin/python -m uvicorn backend.api:app --host 127.0.0.1 --port 8005'
else
  docker compose build --pull
  docker compose up -d --wait
  echo 'Create admin once: docker compose exec api python -m backend.create_admin'
  printf 'Dashboard: http://%s/ui/\n' "$(docker compose port api 8000)"
fi
