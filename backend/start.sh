#!/bin/sh
# Container entry point. Runs migrations first when RUN_MIGRATIONS=true (Render's free
# plan has no pre-deploy step), then starts the API on $PORT (Render sets it).
set -e
if [ "${RUN_MIGRATIONS:-false}" = "true" ]; then
  alembic upgrade head
fi
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}" --no-server-header
